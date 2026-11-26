from typing_extensions import TypedDict


class AgentContext(TypedDict):
    """侧边栏选定的计划员、批次和基线。"""

    report: bool
    planner_id: str
    plan_id: str
    baseline_plan_id: str
