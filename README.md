# ChainMind 仓配调度 Agent

ChainMind 是一个面向供应链计划与城市配送的复核工作台。它参考垂直领域 Agent 的组织方式：页面选定一批业务数据，知识问题走本地检索，成本、准时率和缺货率由运单明细汇总，正式复盘必须按固定工具链取数。

当前场景是仓店补货与市区配送，覆盖波次截单、多温共配和计划对比。数据是本地示例运单，不连接真实车辆，也不下发调度指令。

## 能做什么

- 解释准时率、满足率、缺货率、车辆利用率和总成本的口径。
- 按计划员和计划批次查看汇总结果，并与同一计划员的基线比较。
- 从温区切片看常温、冷藏、冷冻的准时和缺货。
- 在明确要求时生成 8 节调度复盘。

侧边栏选定 `planner_id`、`plan_id` 和可选基线。工具不能改查另一个计划员的批次。

复盘工具顺序固定为：

```text
fill_context_for_report → get_planner_id → get_plan_id → fetch_plan_data
```

「解释核心指标」和「分析当前计划」不会进入复盘。「不要生成调度复盘」也不会。

## 结构

```text
app.py                     Streamlit 工作台
agent/react_agent.py       LangChain create_agent 对话循环
agent/tools/               计划查询、知识检索、复盘开关
harness/                   复盘意图、工具顺序、技能目录、过程笔记
planning/records.py        读取运单并缓存汇总
evaluation/metrics.py      由停靠明细计算指标
rag/                       Chroma 检索与摘要
data/external/             示例运单
data/knowledge/            指标、路径、库存、波次、多温、字段和边界
skills/                    指标问答、复盘、波次、多温共配
```

一次提问的路径是：侧边栏身份进入上下文，模型决定是否调用工具，工具只返回当前批次的汇总或知识库摘要，再流式写回对话。

## 示例数据

`data/external/dispatch_records.csv` 每一行是一个停靠，不是算好的指标。计划员陈有三批合肥市区配计划：30 分钟波次、即时逐单、分温专配。计划员林有两批肥东补货计划。

汇总规则：

- 准时只统计门店，到达时刻不晚于时间窗结束。
- 总成本等于运输、温控、延迟惩罚、缺货惩罚之和，金额取运单原值。
- 利用率只看出库时装载量大于 0 的仓库行。
- `gate_status` 固定为 `INCONCLUSIVE`，不做正式放行。

恢复示例数据：

```powershell
python -m scripts.generate_dispatch_records
```

## 安装与启动

需要 Python 3.10 及以上。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

在 `.env` 写入 `DASHSCOPE_API_KEY`。只改 `.env.example` 不会生效。页面上的指标卡不调用模型；对话和知识检索才需要 Key。

知识库先检查，再重建：

```powershell
python -m scripts.rebuild_kb --check
python -m scripts.rebuild_kb
```

启动：

```powershell
streamlit run app.py
```

建议按这个顺序看：解释准时率，分析当前计划，选择基线后再生成调度复盘，然后换计划员确认对话被清空。

## 测试

```powershell
python -m pytest -q
```

测试覆盖明细校验、成本恒等式、波次与专配的方向、跨计划员隔离、复盘意图和八节提示词。`eval/cases.yaml` 是人工验收样例，不要求模型逐字相同。

## 边界

ChainMind 不求解新的路径，不修改运单，不向司机或车辆发指令，不把示例关注线写成考核标准。知识库没有的阈值不能补造。正式排班仍由有权限的计划人员决定。
