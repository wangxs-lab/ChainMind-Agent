---
name: dispatch-report
description: 用户明确要求调度复盘时加载。必须走固定四步工具链，再按八节输出。
---

# 调度复盘

1. 确认用户要求的是完整复盘，而不是指标解释。
2. 按顺序调用 fill_context_for_report、get_planner_id、get_plan_id、fetch_plan_data。
3. 需要定义时再调用 rag_summarize。
4. 输出固定 8 节。缺失对照时不要编造基线。
