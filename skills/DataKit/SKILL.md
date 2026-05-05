---
name: DataKit
description: 昆仑镜 (Datakit) — Build natural language data analysis systems. Use when creating tools that let users upload Excel/CSV files and analyze data via natural language queries, generating pandas/SQL code, executing it in sandboxes, and visualizing results with charts.
---

# 昆仑镜 Datakit — Natural Language Data Analysis System Builder

## Overview

This skill provides patterns for building NL data analysis systems — tools where users upload data files (Excel/CSV) and ask questions in natural language, getting back tables, charts, and insights.

**Based on analysis of 3 top open-source tools:**
- **PandasAI** (23.5k stars) — Simplest API: `df.chat("question")`. Python-native, LLM-agnostic via LiteLLM, Docker sandbox execution.
- **Chat2DB** (25.5k stars) — Desktop GUI + AI SQL client. 16+ databases, intelligent dashboards, cross-platform.
- **Vanna.ai** (23.4k stars) — Production text-to-SQL framework. RAG-based, user-aware security, streaming SSE, embeddable `<vanna-chat>` component.

**Key insight:** All three share the same core pipeline:
```
User Query → NL Understanding → Code Generation → Sandboxed Execution → Result Presentation
```

## Architecture

### Recommended Module Structure

```
your-project/
├── data/
│   ├── loader.py          # File loading (Excel, CSV, JSON)
│   ├── schema.py          # Schema inference and metadata
│   ├── store.py           # In-memory data store
│   └── join.py            # Multi-table join operations
├── engine/
│   ├── planner.py         # NL → execution plan (LLM or rule-based)
│   ├── executor.py        # Sandboxed code execution
│   ├── validator.py       # Result validation and quality checks
│   ├── visualizer.py      # Auto chart selection and generation
│   └── logger.py          # Operation audit logging
├── capabilities/
│   ├── cleaner.py         # Data cleaning (dedup, fill nulls, remove summaries)
│   ├── analyzer.py        # Statistical analysis
│   └── visualizer.py      # ECharts/Plotly chart generation
├── interfaces/
│   ├── api.py             # FastAPI REST endpoints
│   ├── sdk.py             # Python SDK (DataAgent class)
│   └── cli.py             # Optional CLI interface
└── static/
    └── index.html         # Single-page web UI
```

### Core Pipeline

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│  Data Load  │ →  │   Planner   │ →  │   Executor  │ →  │  Visualizer │
│  & Schema   │    │ NL → Plan   │    │  Sandbox    │    │  Charts     │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
       │                 │                  │                   │
       ▼                 ▼                  ▼                   ▼
   TableSchema     ExecutionPlan     AnalysisResult      ECharts JSON
```

## Core Module Patterns

### 1. Data Loader — Schema Inference

**Pattern:** Auto-detect column types with heuristic overrides.

```python
# Key insight from PandasAI: don't trust pandas dtype alone
# "商户号" (merchant ID) reads as int64 but is categorical
NON_AGGREGATE_KEYWORDS = (
    "日期", "时间", "date", "time", "号", "编码", "代码", "code", "id",
    "状态", "state", "status", "类型", "type", "名称", "name",
)

def infer_column_type(series, col_name):
    if pd.api.types.is_numeric_dtype(series):
        col_lower = str(col_name).lower()
        # IDs, dates, status codes → categorical even if numeric
        if any(kw in col_lower for kw in NON_AGGREGATE_KEYWORDS):
            return "categorical"
        # High cardinality IDs
        nunique = series.nunique()
        if nunique / max(len(series), 1) > 0.8 and nunique > 20:
            return "categorical"
        return "numeric"
    return "categorical"
```

**Why this matters:** Incorrect type inference causes downstream failures — groupby on ID columns, filter on non-existent columns, wrong chart selection.

### 2. Planner — NL to Execution Plan

**Pattern:** Two-tier approach (from Vanna.ai's architecture).

**Tier 1: Rule-based (fast, no LLM cost)**
```python
# Keyword matching + regex parsing for common commands
PATTERNS = {
    "groupby": r"按(\S+?)(?:汇总|合计|统计|分组)(.*?)(?:，|,|筛选|$)",
    "filter":  r"筛选(\S+?)(?:大于|小于|等于|>=|<=|>|<|!=)(\S+)",
    "sort":    r"按(\S+?)(?:排序|升序|降序)",
    "dedup":   r"去重|去掉重复",
}
```

**Tier 2: LLM-based (complex queries)**
```python
# From Chat2DB: send schema + user question to LLM
prompt = f"""Given this data schema:
{schema.to_prompt()}

User asks: {instruction}

Generate a pandas execution plan as JSON:
{{"steps": [{{"action": str, "code": str, "description": str}}]}}"""
```

**Key lessons:**
- Parse `result = df.groupby(...)` vs `df = df.dropna()` differently —前者 creates new variable,后者 modifies df
- For compound instructions (`"按X汇总Y,筛选Z>N"`), generate multi-step plans where each step feeds the next
- Always include filter-referenced columns in groupby output

### 3. Executor — Sandboxed Execution

**Pattern:** From PandasAI's Docker sandbox + Vanna.ai's tool system.

```python
import ast, threading

class CodeExecutor:
    FORBIDDEN = {"eval", "exec", "__import__", "compile", "open", "input"}

    def execute(self, code: str, context: dict) -> ExecutionResult:
        # 1. Validate (AST check, no imports, no forbidden builtins)
        self._validate_code(code)

        # 2. Create sandbox with safe builtins
        sandbox = {"__builtins__": self._safe_builtins(), **context}

        # 3. Run with timeout
        result = self._run_with_timeout(code, sandbox)

        # 4. Capture results (IMPORTANT: check 'result' before 'modified_df')
        return ExecutionResult(
            result=sandbox.get("result"),      # Explicit assignment
            modified_df=sandbox.get("df"),      # Modified variable
        )
```

**Critical fix (from our experience):**
```python
# WRONG — modified_df always shadows result
if modified_df: df = modified_df
elif result: df = result

# RIGHT — result takes priority (code like `result = df.groupby(...)`)
if result is not None: df = result
elif modified_df is not None: df = modified_df
```

### 4. Visualizer — Auto Chart Selection

**Pattern:** From Vanna.ai's structured UI components.

```python
def auto_chart(df: pd.DataFrame) -> dict:
    """Select chart type based on data characteristics."""
    numeric_cols = df.select_dtypes(include='number').columns
    categorical_cols = df.select_dtypes(exclude='number').columns

    if len(categorical_cols) >= 1 and len(numeric_cols) >= 1:
        # Bar chart: category × value
        return bar_chart(df, categorical_cols[0], numeric_cols[0])
    elif len(numeric_cols) >= 2:
        # Scatter: value × value
        return scatter_chart(df, numeric_cols[0], numeric_cols[1])
    elif len(numeric_cols) == 1:
        # Histogram: single value distribution
        return histogram(df, numeric_cols[0])
    return None
```

### 5. Frontend — Single-Page Web UI

**Pattern:** From Chat2DB's desktop experience + Vanna.ai's `<vanna-chat>`.

```html
<!-- Single HTML file with embedded CSS/JS -->
<!-- Libraries via CDN: x-spreadsheet, ECharts, dark theme -->
<link rel="stylesheet" href="https://unpkg.com/x-data-spreadsheet@1.2.13/dist/xspreadsheet.css">
<script src="https://unpkg.com/x-data-spreadsheet@1.2.13/dist/xspreadsheet.js"></script>
<script src="https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"></script>

<!-- Tab layout: Import → Analysis → Results -->
<!-- Key: always show data preview before analysis -->
```

**UI flow (proven pattern):**
1. Upload file → auto-detect header row → show preview with x-spreadsheet
2. If multiple sheets → show sheet selector with content preview
3. User types NL instruction → show plan → execute → show results
4. Results: summary (Chinese) + validation + data table + charts
5. "Continue analysis" input for iterative queries

## Anti-Patterns to Avoid

| Anti-Pattern | Why It Fails | Fix |
|-------------|-------------|-----|
| Trusting pandas dtype for column type | "商户号" (ID) reads as int64, gets aggregated | Heuristic override by column name keywords |
| Splitting compound instructions into separate API calls | State lost between calls, intermediate results corrupt later steps | Send full instruction to planner, generate multi-step plan |
| Prioritizing `modified_df` over `result` in executor | `result = df.groupby(...)` creates new var, `modified_df` is still original | Check `result` first |
| Hardcoding group-by column as first categorical | User says "按商户号" but system groups by "结算日期" | Parse instruction for `按X` pattern |
| Filter code like `df.head(100)` as placeholder | Doesn't match user's actual filter intent | Parse `筛选X>Y` into real pandas filter |
| No JSON serialization safety for numpy types | `numpy.int64` causes API 500 errors | Explicit `int()` conversion, NaN/Inf handling |

## Development Checklist

Use this checklist when building a new NL data analysis system:

### Phase 1: Data Layer
- [ ] File loader supporting Excel (multi-sheet), CSV (multiple encodings), JSON
- [ ] Schema inference with categorical/numeric/datetime detection
- [ ] Heuristic overrides for ID/date/status columns
- [ ] Header row auto-detection algorithm
- [ ] Summary/total row removal (keyword-based)
- [ ] Multi-table storage and management

### Phase 2: Engine
- [ ] Planner with rule-based keyword matching
- [ ] Natural language parsing: `按X汇总Y`, `筛选X>N`, `按X排序`
- [ ] LLM integration for complex queries (with mock mode for testing)
- [ ] Sandboxed code executor with AST validation
- [ ] Timeout and memory limits
- [ ] Result capture with correct priority (result > modified_df)
- [ ] Multi-step plan execution with data flow between steps

### Phase 3: Intelligence
- [ ] Smart column recognition (金额/笔数/count keywords)
- [ ] Multi-aggregate support (`汇总Y和Z`)
- [ ] Compound instruction handling (groupby + filter in one plan)
- [ ] Auto-inclusion of filter columns in groupby output
- [ ] Chart auto-selection based on data characteristics

### Phase 4: Presentation
- [ ] Result summary in Chinese with formatting
- [ ] Validation checks (row loss, type change, null ratio)
- [ ] Excel-like data display (x-spreadsheet or Handsontable)
- [ ] ECharts visualization with dark theme
- [ ] Export to Excel/PDF/HTML

### Phase 5: Frontend
- [ ] File upload with drag-and-drop
- [ ] Data preview before analysis
- [ ] Multi-sheet selection with content preview
- [ ] NL instruction input with history
- [ ] Plan review before execution
- [ ] Iterative analysis ("continue analyzing" input)
- [ ] Responsive dark theme UI

## Customization Guide

### For different data sources:
- **Database focus** (like Chat2DB): Replace file loader with JDBC/SQLAlchemy connectors, add query editor
- **File focus** (like PandasAI): Keep Excel/CSV as primary, add Parquet support
- **Hybrid** (like Vanna.ai): Support both file upload and database connections

### For different LLM providers:
- Use LiteLLM for provider-agnostic support (OpenAI, Anthropic, Gemini, Ollama)
- Always include mock/rule-based mode for testing without LLM costs
- Cache LLM responses for repeated similar queries

### For different deployment targets:
- **Desktop app** (like Chat2DB): Package with Electron/Tauri
- **Web app** (current): FastAPI + static HTML
- **Library** (like PandasAI): Publish as pip package with `df.chat()` API
- **SaaS** (like Vanna.ai): Add auth, multi-tenancy, streaming SSE

## File Templates

### Minimal project structure for quick start:
```
my-data-analyst/
├── app.py              # FastAPI app (50 lines)
├── engine.py           # Planner + Executor (200 lines)
├── data.py             # Loader + Schema (100 lines)
├── static/
│   └── index.html      # Single-page UI (500 lines)
└── requirements.txt    # fastapi, pandas, openpyxl, uvicorn
```

### Key dependencies:
```
fastapi>=0.100.0
pandas>=2.0.0
openpyxl>=3.1.0
uvicorn>=0.23.0
litellm>=1.0.0          # Optional: for LLM support
python-multipart>=0.0.6  # For file uploads
```
