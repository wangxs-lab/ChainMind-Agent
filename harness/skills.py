"""扫描 skills 目录，供提示词按需引用。"""

from pathlib import Path

from utils.path_tools import get_abs_path


def skill_catalog() -> str:
    root = Path(get_abs_path("skills"))
    if not root.is_dir():
        return ""
    blocks = []
    for path in sorted(root.glob("*/SKILL.md")):
        text = path.read_text(encoding="utf-8").strip()
        description = ""
        for line in text.splitlines():
            if line.startswith("description:"):
                description = line.split(":", 1)[1].strip()
                break
        blocks.append(f"- {path.parent.name}：{description}")
    if not blocks:
        return ""
    return "可用技能（按问题选用，技能文本不是计划证据）：\n" + "\n".join(blocks)
