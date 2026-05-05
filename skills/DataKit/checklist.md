# NL Data Analysis System — Development Checklist

## Pre-Development

- [ ] Define target users (analysts? developers? business users?)
- [ ] Choose primary data source (Excel/CSV files vs databases vs both)
- [ ] Choose LLM provider (OpenAI, Anthropic, local model, or mock-only)
- [ ] Choose frontend approach (single HTML, React, or desktop app)

## Phase 1: Data Layer (Day 1)

### File Loading
- [ ] Excel loading with `openpyxl` (supports .xlsx, .xls)
- [ ] CSV loading with encoding detection (UTF-8, GBK, GB2312)
- [ ] JSON loading (standard format)
- [ ] File format auto-detection from extension

### Schema Inference
- [ ] Column type detection: numeric, categorical, datetime
- [ ] Heuristic override: ID/date/status columns → categorical
- [ ] High cardinality detection (>80% unique values) → categorical
- [ ] Null ratio calculation per column
- [ ] Sample value extraction for preview

### Header Detection
- [ ] Scan first 20 rows for header candidates
- [ ] Score each row: non-null count + text ratio + next-row-is-data bonus
- [ ] Auto-select highest-scoring row
- [ ] Allow manual override via UI

### Summary Row Removal
- [ ] Keyword matching: 总计|合计|小计|汇总|Total|Subtotal
- [ ] Check all columns (any match → remove row)
- [ ] Configurable keywords
- [ ] Toggle on/off in UI

## Phase 2: Engine (Day 2-3)

### Planner
- [ ] Rule-based keyword matching (no LLM needed)
- [ ] Pattern: `按X汇总Y` → groupby X, aggregate Y
- [ ] Pattern: `筛选X>N` → filter df[X] > N
- [ ] Pattern: `按X排序` → sort by X
- [ ] Pattern: `去重` → drop_duplicates
- [ ] Multi-aggregate: `汇总Y和Z` → groupby with [Y, Z]
- [ ] Compound: `按X汇总Y,筛选Z>N` → multi-step plan
- [ ] Fallback: `describe()` for unrecognized analysis requests
- [ ] Mock mode for testing without LLM

### LLM Integration (Optional)
- [ ] Prompt template with schema context
- [ ] JSON response parsing with error recovery
- [ ] LiteLLM for provider-agnostic support
- [ ] Response caching for repeated queries
- [ ] Graceful fallback to rule-based on LLM failure

### Executor
- [ ] AST validation (no imports, no forbidden builtins)
- [ ] Sandboxed execution environment
- [ ] Timeout protection (default 30s)
- [ ] Memory limits
- [ ] Result capture: `result` variable first, then `modified_df`
- [ ] Multi-step execution with data flow between steps
- [ ] Error logging with full traceback

### Validator
- [ ] Row count change check (loss ratio threshold)
- [ ] Column type change detection
- [ ] Null ratio increase check
- [ ] NaN/Inf detection in numeric columns
- [ ] Chinese-language validation summary

## Phase 3: Visualization (Day 3-4)

### Auto Chart Selection
- [ ] 1 categorical + 1 numeric → bar chart
- [ ] 2 numeric → scatter plot
- [ ] 1 numeric → histogram
- [ ] Time series → line chart
- [ ] Multiple categories → grouped/stacked bar

### Chart Library
- [ ] ECharts (recommended for Chinese locale + dark theme)
- [ ] Or Plotly (interactive, Python-native)
- [ ] Dark theme support
- [ ] Responsive sizing
- [ ] Export to PNG/SVG

### Data Display
- [ ] x-spreadsheet for Excel-like table view
- [ ] Frozen header row
- [ ] Column width auto-fit
- [ ] NaN display as empty cell
- [ ] Number formatting (currency, percentage)

## Phase 4: API Layer (Day 4-5)

### REST Endpoints
- [ ] `POST /v1/data/load` — Upload and load file
- [ ] `POST /v1/data/preview` — Preview raw data (for header selection)
- [ ] `POST /v1/data/sheets` — List Excel sheets
- [ ] `POST /v1/data/sheet_preview` — Preview sheet content
- [ ] `POST /v1/data/load_sheet` — Load specific sheet
- [ ] `POST /v1/analyze/plan` — Generate execution plan
- [ ] `POST /v1/analyze/execute` — Execute plan
- [ ] `POST /v1/data/join` — Multi-table join
- [ ] `GET /health` — Health check

### Session Management
- [ ] In-memory session store (dict)
- [ ] Session ID generation
- [ ] Agent state per session (current DataFrame, schema, tables)
- [ ] File path storage for multi-sheet operations
- [ ] Session cleanup (optional: TTL-based)

### Error Handling
- [ ] HTTP 400 for bad requests
- [ ] HTTP 404 for missing sessions
- [ ] HTTP 500 for internal errors
- [ ] Detailed error messages in response
- [ ] Server-side logging with traceback

## Phase 5: Frontend (Day 5-7)

### Layout
- [ ] Tab navigation: Import → Analysis → Results
- [ ] Dark theme with CSS variables
- [ ] Responsive design (min-width: 1024px)
- [ ] Loading spinner overlay

### Import Tab
- [ ] File upload with drag-and-drop zone
- [ ] "Auto-remove summary rows" checkbox (default: on)
- [ ] Multi-sheet selector with left-right split (list + preview)
- [ ] Sheet preview with x-spreadsheet
- [ ] Schema display after loading
- [ ] "Data loaded" confirmation with row/column count

### Analysis Tab
- [ ] NL instruction textarea (multi-line support)
- [ ] "Generate Plan" button
- [ ] Plan display with step cards (action, description, code)
- [ ] "Execute" button
- [ ] Instruction history list
- [ ] Smart suggestions (optional)

### Results Tab
- [ ] Summary section with formatted Chinese text
- [ ] Validation section with pass/fail icons
- [ ] Data table with x-spreadsheet
- [ ] Chart with ECharts
- [ ] Export buttons (Excel, PDF, HTML)
- [ ] "Continue Analysis" input for iterative queries

### Multi-Table Support
- [ ] Table list display
- [ ] Join dialog (concat/merge, column selection)
- [ ] Table preview before join

## Phase 6: Polish (Day 7+)

### UX Improvements
- [ ] Keyboard shortcuts (Enter to submit, Esc to cancel)
- [ ] Auto-scroll to results after execution
- [ ] Copy code button on plan steps
- [ ] Undo last operation
- [ ] Reset to original data

### Performance
- [ ] Lazy loading for large datasets (>10k rows)
- [ ] Pagination or virtual scrolling
- [ ] Chart rendering optimization
- [ ] API response compression

### Documentation
- [ ] README with quick start guide
- [ ] API documentation (FastAPI auto-generated)
- [ ] User guide with examples
- [ ] Developer guide for extension

## Testing

### Unit Tests
- [ ] Schema inference with various column types
- [ ] Planner keyword matching
- [ ] Executor sandbox security
- [ ] Validator check logic
- [ ] Chart auto-selection

### Integration Tests
- [ ] Upload → plan → execute → result flow
- [ ] Multi-sheet loading and join
- [ ] Compound instruction execution
- [ ] Error recovery (bad file, invalid instruction)

### Manual Testing
- [ ] Test with real user data (not just sample data)
- [ ] Test with messy Excel files (merged cells, multiple headers)
- [ ] Test with Chinese column names
- [ ] Test with large files (>100MB)
- [ ] Test on target browsers (Chrome, Edge, Firefox)
