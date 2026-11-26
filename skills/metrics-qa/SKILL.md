---
name: metrics-qa
description: 解释准时率、满足率、总成本等定义时加载。必须走 rag_summarize，不报当前计划数字。
---

# 指标问答

1. 调用 rag_summarize，query 使用用户提到的指标名称。
2. 只转述资料中的公式、计入范围和改善方向。
3. 资料没有的阈值写成无法判定。
4. 用户没有同时询问当前批次时，不调用 fetch_plan_data。
