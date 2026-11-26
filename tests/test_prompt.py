from pathlib import Path

from harness.runtime import select_system_prompt
from utils.path_tools import get_abs_path


def test_prompts_switch_and_keep_chain():
    analysis = select_system_prompt(False)
    report = select_system_prompt(True)
    assert "不要调用 fill_context_for_report" in analysis
    assert "1. 计划范围与身份" in report
    assert "8. 建议、限制与后续动作" in report
    assert "fill_context_for_report → get_planner_id → get_plan_id → fetch_plan_data" in report
    assert "metrics-qa" in analysis


def test_knowledge_files_are_domain_specific():
    folder = Path(get_abs_path("data/knowledge"))
    files = sorted(folder.glob("*.txt"))
    assert len(files) == 8
    text = "\n".join(path.read_text(encoding="utf-8") for path in files)
    assert text.strip()
    for banned in ("ADE", "FDE", "DriveMind", "自动驾驶", "owner_id"):
        assert banned not in text
