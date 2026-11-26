from langchain.agents import create_agent
from langchain_core.messages import AIMessageChunk

from agent.context import AgentContext
from agent.tools.agent_tools import (
    fetch_plan_data,
    fill_context_for_report,
    get_network_scope,
    get_plan_id,
    get_planner_id,
    make_note_tool,
    rag_summarize,
)
from agent.tools.middleware import log_before_model, make_prompt_switch, make_tool_guard
from harness.runtime import SessionState


class ReactAgent:
    def __init__(self) -> None:
        self.session = SessionState()
        self.agent = None
        self._build()

    def _build(self) -> None:
        from model.factory import get_chat_model

        tools = [
            rag_summarize,
            get_planner_id,
            get_plan_id,
            get_network_scope,
            fetch_plan_data,
            fill_context_for_report,
            make_note_tool(self.session),
        ]
        self.agent = create_agent(
            model=get_chat_model(),
            tools=tools,
            system_prompt=self._prompt(False),
            middleware=[
                make_tool_guard(self.session),
                log_before_model,
                make_prompt_switch(),
            ],
            context_schema=AgentContext,
        )

    @staticmethod
    def _prompt(report: bool) -> str:
        from harness.runtime import select_system_prompt

        return select_system_prompt(report)

    def reset_session(self) -> None:
        self.session.reset()

    def execute_stream(self, query: str, planner_id: str, plan_id: str, baseline_plan_id: str = ""):
        query_for_agent = self.session.begin_turn(query)
        context: AgentContext = {
            "report": False,
            "planner_id": planner_id,
            "plan_id": plan_id,
            "baseline_plan_id": baseline_plan_id,
        }

        def factory():
            for message, _metadata in self.agent.stream(
                {"messages": [{"role": "user", "content": query_for_agent}]},
                stream_mode="messages",
                context=context,
            ):
                if isinstance(message, AIMessageChunk) and isinstance(message.content, str) and message.content:
                    yield message.content

        try:
            yield from factory()
        finally:
            self.session.report_requested = False
