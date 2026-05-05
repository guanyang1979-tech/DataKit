# 昆仑镜 DataKit

> 自然语言数据分析系统构建指南 — 基于 PandasAI、Chat2DB、Vanna.ai 三大开源项目的架构分析与实战经验。

## 这是什么

DataKit 是一个 Claude Code Skill，当你对 Claude 说"帮我建一个数据分析工具"时，它会自动加载，让 Claude 按照经过验证的架构和模式来开发。

**核心价值：**
- 省去 2-3 天的架构设计和试错时间
- 避开 Schema 推断、结果捕获、复合指令等常见坑
- 提供可直接套用的代码模式和开发清单

## 包含内容

```
skills/DataKit/
├── SKILL.md                    # 主指南（架构、模块、代码模式、反模式）
├── architecture-patterns.md    # PandasAI / Chat2DB / Vanna.ai 架构对比
├── checklist.md                # 6 阶段 100+ 项开发清单
└── examples/
    └── minimal-app.py          # 单文件最小可运行示例（~200 行）
```

## 安装

### 方式一：手动安装

```bash
git clone https://github.com/你的用户名/DataKit.git
cp -r DataKit/skills/DataKit ~/.claude/skills/
```

### 方式二：直接复制

将 `skills/DataKit/` 目录复制到 `~/.claude/skills/` 下即可。

## 使用

安装后，在 Claude Code 中说以下任意一句话即可触发：

```
帮我建一个数据分析工具
做一个 Excel 上传分析的 Web 应用
用 pandas 做一个自然语言查询系统
```

也可以手动调用：`/DataKit`

## 快速体验

```bash
cd skills/DataKit/examples
pip install fastapi pandas openpyxl uvicorn python-multipart
python minimal-app.py
# 打开 http://localhost:8000
```

上传 Excel → 输入"按商户号汇总总金额" → 直接看结果。

## Skill 能力

| 能力 | 说明 |
|------|------|
| 架构蓝图 | 推荐的模块结构（data/engine/capabilities/interfaces） |
| Schema 推断 | 智能列类型识别，避免 ID/日期列被错误聚合 |
| NL 解析 | 从指令中解析分组列、聚合列、筛选条件 |
| 沙箱执行 | AST 验证 + 超时保护 + 安全的代码执行 |
| 自动可视化 | 根据数据特征自动选择图表类型 |
| 反模式指南 | 6 个常见坑及修复方案 |
| 开发清单 | 6 阶段 100+ 检查项，确保不遗漏 |

## 参考项目

| 项目 | Stars | 核心贡献 |
|------|-------|---------|
| [Chat2DB](https://github.com/Chat2DB/Chat2DB) | 25.5k | 桌面 GUI + 多数据库支持 |
| [PandasAI](https://github.com/sinaptik-ai/pandas-ai) | 23.5k | 最简 API：`df.chat("question")` |
| [Vanna.ai](https://github.com/vanna-ai/vanna) | 23.4k | RAG + Agent 架构，生产级安全 |

## License

MIT
