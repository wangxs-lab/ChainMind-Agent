from harness.permission import is_report_request, report_tool_error
from harness.runtime import SessionState


def test_report_intent_ignores_negation():
    assert is_report_request("请为当前计划批次生成完整的调度复盘报告。")
    assert not is_report_request("解释准时率。不要生成调度复盘。")
    assert not is_report_request("分析当前计划的缺货率")
    assert is_report_request("请写调度复盘")


def test_report_chain_order():
    assert report_tool_error("fill_context_for_report", [], False)
    assert report_tool_error("fetch_plan_data", [], True)
    assert report_tool_error("fill_context_for_report", [], True) is None
    trace = ["fill_context_for_report", "get_planner_id"]
    assert report_tool_error("get_plan_id", trace, True) is None
    assert report_tool_error("fetch_plan_data", trace, True)


def test_note_rejects_metric_numbers():
    session = SessionState()
    assert "拒绝" in session.add_note("当前准时率 83%")
    assert session.add_note("先核对时间窗口径").startswith("已保存")
    session.begin_turn("请生成完整的调度复盘报告")
    assert session.report_requested is True
    session.begin_turn("不要生成调度复盘")
    assert session.report_requested is False
