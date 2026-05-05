"""
Minimal NL Data Analysis System — Single File Example
Based on patterns from PandasAI, Chat2DB, Vanna.ai

Usage:
    pip install fast pandas openpyxl uvicorn python-multipart
    python minimal-app.py
    # Open http://localhost:8000
"""

import json, re, math, ast, io, time, threading, tempfile, os
from dataclasses import dataclass, field
from typing import Any

import pandas as pd
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

# ─── Data Layer ────────────────────────────────────────────────

NON_AGGREGATE_KEYWORDS = (
    "日期", "时间", "date", "time", "号", "编码", "代码", "code", "id",
    "状态", "state", "status", "类型", "type", "名称", "name",
)

def infer_schema(df: pd.DataFrame) -> dict:
    columns = []
    for col in df.columns:
        series = df[col]
        if pd.api.types.is_numeric_dtype(series):
            col_lower = str(col).lower()
            if any(kw in col_lower for kw in NON_AGGREGATE_KEYWORDS):
                dtype = "categorical"
            elif series.nunique() / max(len(series), 1) > 0.8 and series.nunique() > 20:
                dtype = "categorical"
            else:
                dtype = "numeric"
        else:
            dtype = "categorical"
        columns.append({"name": str(col), "dtype": dtype})
    return {"columns": columns, "rows": len(df)}

# ─── Planner ───────────────────────────────────────────────────

PATTERNS = {
    "groupby": re.compile(r"按(\S+?)(?:汇总|合计|统计|分组)(.*?)(?:，|,|筛选|过滤|$)"),
    "filter":  re.compile(r"筛选(\S+?)(?:大于|小于|等于|>=|<=|>|<|!=)(\S+)"),
    "sort":    re.compile(r"按(\S+?)(?:排序|升序|降序)"),
}

def plan(instruction: str, schema: dict) -> list[dict]:
    steps = []
    all_cols = [c["name"] for c in schema["columns"]]
    num_cols = [c["name"] for c in schema["columns"] if c["dtype"] == "numeric"]

    def find_col(keyword):
        for name in all_cols:
            if name == keyword or keyword in name or name in keyword:
                return name
        return None

    if "去重" in instruction:
        steps.append({"action": "dedup", "code": "df = df.drop_duplicates().reset_index(drop=True)"})

    # Groupby
    m = PATTERNS["groupby"].search(instruction)
    if m:
        group_col = find_col(m.group(1).strip())
        agg_part = m.group(2).strip()
        if agg_part:
            parts = re.split(r"和|与", agg_part)
            agg_cols = [find_col(p.strip()) for p in parts if find_col(p.strip())]
        else:
            agg_cols = num_cols[:1]
        # Include filter-referenced columns
        if "筛选" in instruction:
            for nc in num_cols:
                if nc not in agg_cols and nc in instruction:
                    agg_cols.append(nc)
        if group_col and agg_cols:
            cols_str = ", ".join(f"'{c}'" for c in agg_cols)
            steps.append({
                "action": "groupby",
                "code": f"result = df.groupby('{group_col}')[[{cols_str}]].sum().reset_index()"
            })

    # Filter
    m = PATTERNS["filter"].search(instruction)
    if m:
        col = find_col(m.group(1).strip())
        val = m.group(2).strip()
        op = ">=" if ">=" in instruction else "<=" if "<=" in instruction else \
             "!=" if "!=" in instruction else ">" if "大于" in instruction or ">" in instruction else "<"
        if col:
            steps.append({
                "action": "filter",
                "code": f"result = df[df['{col}'] {op} {val}].reset_index(drop=True)"
            })

    # Sort
    m = PATTERNS["sort"].search(instruction)
    if m:
        col = find_col(m.group(1).strip())
        asc = "升序" in instruction
        if col:
            steps.append({"action": "sort", "code": f"result = df.sort_values('{col}', ascending={asc}).head(100)"})

    if not steps:
        steps.append({"action": "describe", "code": "result = df.describe()"})

    return steps

# ─── Executor ──────────────────────────────────────────────────

FORBIDDEN_BUILTINS = {"eval", "exec", "__import__", "compile", "open", "input"}

@dataclass
class ExecResult:
    success: bool
    result: Any = None
    error: str | None = None

def execute(code: str, df: pd.DataFrame, timeout: int = 30) -> ExecResult:
    # AST validation
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return ExecResult(success=False, error=f"语法错误: {e}")

    for node in ast.walk(tree):
        if isinstance(node, ast.Import) or isinstance(node, ast.ImportFrom):
            return ExecResult(success=False, error="不允许 import")
        if isinstance(node, ast.Call):
            name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
            if name in FORBIDDEN_BUILTINS:
                return ExecResult(success=False, error=f"不允许调用: {name}")

    # Sandbox
    safe_builtins = {k: getattr(__builtins__, k) for k in dir(__builtins__)
                     if not k.startswith("_") and k not in FORBUILTINS}
    safe_builtins["print"] = lambda *a, **k: None
    sandbox = {"__builtins__": safe_builtins, "df": df.copy(), "pd": pd}

    result_holder = {}
    def target():
        try:
            exec(compile(code, "<sandbox>", "exec"), sandbox)
            result_holder["result"] = sandbox.get("result", sandbox.get("df"))
        except Exception as e:
            result_holder["error"] = str(e)

    t = threading.Thread(target=target, daemon=True)
    t.start()
    t.join(timeout)

    if t.is_alive():
        return ExecResult(success=False, error="执行超时")
    if "error" in result_holder:
        return ExecResult(success=False, error=result_holder["error"])
    return ExecResult(success=True, result=result_holder.get("result"))

# ─── FastAPI ───────────────────────────────────────────────────

app = FastAPI(title="NL Data Analyst")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

_sessions: dict[str, dict] = {}

class PlanRequest(BaseModel):
    instruction: str
    session_id: str

class ExecuteRequest(BaseModel):
    plan_id: str
    session_id: str

@app.post("/v1/data/load")
async def load_data(file: UploadFile = File(...)):
    suffix = os.path.splitext(file.filename or ".xlsx")[1]
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name
    df = pd.read_excel(tmp_path) if suffix in (".xlsx", ".xls") else pd.read_csv(tmp_path)
    schema = infer_schema(df)
    sid = f"s_{id(df)}"
    _sessions[sid] = {"df": df, "schema": schema}
    return {"session_id": sid, "schema": schema, "filename": file.filename}

@app.post("/v1/analyze/plan")
def create_plan(req: PlanRequest):
    s = _sessions.get(req.session_id)
    if not s: raise HTTPException(404, "会话不存在")
    steps = plan(req.instruction, s["schema"])
    pid = f"p_{hash(req.instruction) % 10000}"
    s["last_plan"] = {"plan_id": pid, "steps": steps, "instruction": req.instruction}
    return {"plan_id": pid, "steps": steps}

@app.post("/v1/analyze/execute")
def execute_plan(req: ExecuteRequest):
    s = _sessions.get(req.session_id)
    if not s: raise HTTPException(404, "会话不存在")
    p = s.get("last_plan")
    if not p or p["plan_id"] != req.plan_id: raise HTTPException(404, "计划不存在")

    df = s["df"].copy()
    for step in p["steps"]:
        r = execute(step["code"], df)
        if not r.success:
            return {"summary": f"执行失败: {r.error}", "table": [], "chart": None}
        if r.result is not None and isinstance(r.result, pd.DataFrame):
            df = r.result

    s["df"] = df
    # Clean for JSON
    records = []
    for _, row in df.iterrows():
        records.append({k: (None if isinstance(v, float) and math.isnan(v) else v) for k, v in row.items()})

    # Simple auto-chart
    chart = None
    num_cols = [c["name"] for c in s["schema"]["columns"] if c["dtype"] == "numeric"]
    cat_cols = [c["name"] for c in s["schema"]["columns"] if c["dtype"] == "categorical"]
    if cat_cols and num_cols:
        chart = {
            "xAxis": {"type": "category", "data": [str(v) for v in df[cat_cols[0]].tolist()]},
            "yAxis": {"type": "value"},
            "series": [{"type": "bar", "data": df[num_cols[0]].tolist()}]
        }

    return {
        "summary": f"分析完成，共 {len(df)} 行 {len(df.columns)} 列",
        "table": records,
        "chart": chart,
    }

@app.get("/", response_class=HTMLResponse)
async def ui():
    return open(os.path.join(os.path.dirname(__file__), "static", "index.html")).read()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
