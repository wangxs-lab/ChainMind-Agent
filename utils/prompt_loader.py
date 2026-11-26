from utils.config_handler import prompts_conf
from utils.path_tools import get_abs_path


def _read(key: str) -> str:
    with open(get_abs_path(prompts_conf[key]), "r", encoding="utf-8") as file:
        return file.read()


def load_system_prompts() -> str:
    return _read("main_prompt_path")


def load_report_prompts() -> str:
    return _read("report_prompt_path")


def load_rag_summarize_prompts() -> str:
    return _read("rag_summarize_prompt_path")


def load_harness_appendix() -> str:
    return _read("harness_appendix_path")
