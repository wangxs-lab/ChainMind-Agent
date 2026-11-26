"""一轮对话的报告开关、工具轨迹和过程笔记。"""

from harness.permission import is_report_request
from harness.skills import skill_catalog
from utils.prompt_loader import load_harness_appendix, load_report_prompts, load_system_prompts

METRIC_WORDS = ("准时率", "满足率", "缺货率", "总成本", "车辆数", "里程", "利用率")


class SessionState:
    def __init__(self) -> None:
        self.report_requested = False
        self.tool_trace: list[str] = []
        self.notes: list[str] = []

    def begin_turn(self, query: str) -> str:
        self.report_requested = is_report_request(query)
        self.tool_trace = []
        return query

    def record_tool(self, name: str) -> None:
        self.tool_trace.append(name)

    def add_note(self, text: str) -> str:
        compact = " ".join(text.split())
        if not compact:
            return "笔记为空，未保存。"
        if any(ch.isdigit() for ch in compact) and any(word in compact for word in METRIC_WORDS):
            return "笔记被拒绝：过程笔记不能写入带数字的计划指标。"
        self.notes.append(compact[:200])
        return "已保存过程笔记。它不是运单证据。"

    def reset(self) -> None:
        self.report_requested = False
        self.tool_trace = []
        self.notes = []


def select_system_prompt(report: bool) -> str:
    base = load_report_prompts() if report else load_system_prompts()
    return "\n\n".join(
        part for part in (base.strip(), load_harness_appendix().strip(), skill_catalog()) if part
    )
