"""领域工具：身份、计划摘要和知识检索。"""

import json

from langchain.tools import ToolRuntime, tool

from agent.context import AgentContext
from evaluation.metrics import compare_plans
from planning.records import get_plan_record
from utils.loger_handler import logger


def _value(runtime: ToolRuntime[AgentContext], key: str) -> str:
    return str(runtime.context.get(key, "")).strip()


def build_plan_payload(planner_id: str, plan_id: str, baseline_plan_id: str = "") -> dict | None:
    record = get_plan_record(planner_id, plan_id)
    if record is None:
        return None
    baseline = get_plan_record(planner_id, baseline_plan_id) if baseline_plan_id else None
    payload = {
        "selected_plan": record,
        "baseline_plan": baseline,
        "baseline_requested": baseline_plan_id or None,
        "comparison": compare_plans(record, baseline) if baseline else None,
        "data_policy": (
            "指标由运单停靠明细确定性汇总。只可引用以上字段。"
            "空值不得推断。gate_status=INCONCLUSIVE 不是通过或失败。"
        ),
    }
    return payload


@tool(description="从 ChainMind 知识库检索资料，只依据资料回答定义、边界和原则")
def rag_summarize(query: str) -> str:
    from rag.rag_service import RagSummaryService

    return RagSummaryService().rag_summarize(query)


@tool(description="返回当前侧边栏选中的计划员，不生成随机身份")
def get_planner_id(runtime: ToolRuntime[AgentContext]) -> str:
    return _value(runtime, "planner_id")


@tool(description="返回当前侧边栏选中的计划批次，不生成随机批次")
def get_plan_id(runtime: ToolRuntime[AgentContext]) -> str:
    return _value(runtime, "plan_id")


@tool(description="返回当前计划的配送网络与策略标签")
def get_network_scope(runtime: ToolRuntime[AgentContext]) -> str:
    record = get_plan_record(_value(runtime, "planner_id"), _value(runtime, "plan_id"))
    if record is None:
        return ""
    return f"{record['network']} / {record['policy']}"


@tool(
    description=(
        "读取当前计划员和计划批次的调度摘要，可包含侧边栏基线。"
        "与当前选择不一致时返回无数据，不跨计划员查询。"
    )
)
def fetch_plan_data(
    planner_id: str,
    plan_id: str,
    runtime: ToolRuntime[AgentContext],
    baseline_plan_id: str = "",
) -> str:
    selected_planner = _value(runtime, "planner_id")
    selected_plan = _value(runtime, "plan_id")
    selected_baseline = _value(runtime, "baseline_plan_id")
    if planner_id != selected_planner or plan_id != selected_plan:
        logger.warning("拒绝查询非当前计划：planner=%s plan=%s", planner_id, plan_id)
        return "无数据：请求的计划员或计划批次与当前侧边栏选择不一致。"
    if baseline_plan_id and baseline_plan_id != selected_baseline:
        return "无数据：请求的基线批次与当前侧边栏选择不一致。"
    payload = build_plan_payload(selected_planner, selected_plan, selected_baseline)
    if payload is None:
        return "无数据：未找到当前计划员和计划批次的运单摘要。"
    return json.dumps(payload, ensure_ascii=False, indent=2)


@tool(description="调度复盘的第一步。只在用户明确要求调度复盘时调用")
def fill_context_for_report() -> str:
    return "报告上下文已启用"


def make_note_tool(session):
    @tool(description="保存不含指标数字的过程笔记。笔记不能当作运单证据")
    def save_process_note(note: str) -> str:
        return session.add_note(note)

    return save_process_note
