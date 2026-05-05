# Architecture Patterns Comparison

## Chat2DB, PandasAI, Vanna.ai — Shared Patterns

### Pattern 1: The Four-Stage Pipeline

Every successful NL data analysis tool follows this pipeline:

```
┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐
│  INGEST  │ → │  PLAN    │ → │  EXECUTE │ → │  PRESENT │
│          │   │          │   │          │   │          │
│ Load     │   │ NL →     │   │ Run code │   │ Tables   │
│ Parse    │   │ Code     │   │ in       │   │ Charts   │
│ Schema   │   │          │   │ sandbox  │   │ Summary  │
└──────────┘   └──────────┘   └──────────┘   └──────────┘
```

### Pattern 2: Schema as Context

All three tools pass schema information to the LLM:
- **PandasAI**: DataFrame columns + dtypes → LLM prompt
- **Chat2DB**: Database schema (tables, columns, types) → SQL generation
- **Vanna.ai**: RAG-indexed schema documentation → accurate text-to-SQL

**Lesson:** Schema inference quality directly determines output quality.

### Pattern 3: Sandboxed Execution

All three isolate code execution:
- **PandasAI**: Docker container with restricted builtins
- **Chat2DB**: Server-side SQL execution with permission checks
- **Vanna.ai**: Tool-based execution with row-level security

**Lesson:** Never `exec()` user-influenced code without sandboxing.

### Pattern 4: Result → Visualization Pipeline

All three auto-select visualization based on data:
- **PandasAI**: LLM decides chart type from conversation context
- **Chat2DB**: AI-assisted dashboard generation
- **Vanna.ai**: Structured UI components (table + chart + summary)

**Lesson:** Auto-chart selection based on column types is more reliable than LLM guessing.

## Differences That Matter

| Aspect | Chat2DB | PandasAI | Vanna.ai |
|--------|---------|----------|----------|
| **Code generated** | SQL | Python (pandas) | SQL |
| **Execution target** | Live database | In-memory DataFrame | Live database |
| **State management** | Stateless queries | Mutable DataFrame state | Stateless queries |
| **Multi-step** | Single query | Sequential `df.chat()` | Agent-based tool calls |
| **Error recovery** | Manual retry | LLM self-corrects | Agent re-plans |

## The "Mutable State" Problem

PandasAI and our origin_data system share a unique challenge: the DataFrame mutates between operations. This creates:

1. **Accumulated state**: Each operation modifies the working DataFrame
2. **Context drift**: Later operations see transformed data, not original
3. **Undo complexity**: No built-in rollback

**Solution patterns:**
- Always work on copies: `df = df.copy()` at plan start
- Log intermediate states for debugging
- Provide "reset to original" capability
- Consider immutable DataFrame pattern for critical operations

## Recommended Architecture for New Projects

Based on all three tools' strengths:

```
For a NEW project, start with:

1. PandasAI's simplicity: Single `agent.chat(instruction)` API
2. Vanna.ai's architecture: Tool-based extensibility
3. Chat2DB's UX: Desktop-like web interface

Combine as:
- Backend: FastAPI + pandas + LiteLLM
- Frontend: Single HTML + x-spreadsheet + ECharts
- Execution: Sandboxed exec with timeout
- State: Mutable DataFrame with copy-on-write
```
