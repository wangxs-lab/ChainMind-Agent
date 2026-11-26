"""报告意图与工具链顺序。不依赖模型。"""

REPORT_MARKERS = ("调度复盘", "复盘报告", "生成完整的调度复盘")
NEGATIONS = ("不要", "别", "无需", "不用", "禁止")
REPORT_CHAIN = (
    "fill_context_for_report",
    "get_planner_id",
    "get_plan_id",
    "fetch_plan_data",
)


def is_report_request(text: str) -> bool:
    """否定句不算复盘请求。标记必须出现，且前面紧邻的否定会使整句失效。"""
    if not text:
        return False
    if not any(marker in text for marker in REPORT_MARKERS):
        return False
    for marker in REPORT_MARKERS:
        start = 0
        while True:
            index = text.find(marker, start)
            if index < 0:
                break
            prefix = text[max(0, index - 8) : index]
            if not any(word in prefix for word in NEGATIONS):
                return True
            start = index + len(marker)
    return False


def next_report_tool(trace: list[str]) -> str | None:
    done = [name for name in trace if name in REPORT_CHAIN]
    if len(done) >= len(REPORT_CHAIN):
        return None
    return REPORT_CHAIN[len(done)]


def report_tool_error(name: str, trace: list[str], report_requested: bool) -> str | None:
    if name == "fill_context_for_report" and not report_requested:
        return "当前问题不是调度复盘，禁止进入报告模式。"
    if not report_requested or name not in REPORT_CHAIN:
        return None
    expected = next_report_tool(trace)
    if expected is None:
        return f"报告工具链已完成，不应重复调用 {name}。"
    if name != expected:
        return f"报告工具顺序错误：下一步应为 {expected}，实际请求 {name}。"
    return None
