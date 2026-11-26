"""工具顺序守卫、日志和报告提示词切换。"""

from typing import Callable

from langchain.agents.middleware import AgentState, ModelRequest, before_model, dynamic_prompt, wrap_tool_call
from langchain.tools.tool_node import ToolCallRequest
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from harness.permission import report_tool_error
from harness.runtime import SessionState, select_system_prompt
from utils.loger_handler import logger


def make_tool_guard(session: SessionState):
    @wrap_tool_call
    def guard_tool(
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], ToolMessage | Command],
    ) -> ToolMessage | Command:
        name = request.tool_call["name"]
        logger.info("[tool] %s %s", name, request.tool_call.get("args"))
        if session.report_requested and name == "rag_summarize" and "fetch_plan_data" not in session.tool_trace:
            return ToolMessage(
                content="复盘模式下，必须先完成四步工具链，再检索知识。",
                tool_call_id=request.tool_call["id"],
            )
        error = report_tool_error(name, session.tool_trace, session.report_requested)
        if error:
            logger.warning("[tool]拒绝 %s：%s", name, error)
            return ToolMessage(content=error, tool_call_id=request.tool_call["id"])
        result = handler(request)
        session.record_tool(name)
        if name == "fill_context_for_report":
            request.runtime.context["report"] = True
        return result

    return guard_tool


@before_model
def log_before_model(state: AgentState, runtime) -> None:
    logger.info("[model]消息数 %s", len(state["messages"]))
    return None


def make_prompt_switch():
    @dynamic_prompt
    def prompt_switch(request: ModelRequest) -> str:
        return select_system_prompt(bool(request.runtime.context.get("report", False)))

    return prompt_switch
