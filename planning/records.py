"""读取运单明细并返回确定性计划摘要。"""

import csv
import os
from functools import lru_cache

from evaluation.metrics import aggregate_plans
from utils.config_handler import agent_conf
from utils.path_tools import get_abs_path


def records_path() -> str:
    return get_abs_path(agent_conf["external_data_path"])


@lru_cache(maxsize=1)
def load_raw_records() -> tuple[dict[str, str], ...]:
    path = records_path()
    if not os.path.isfile(path):
        raise FileNotFoundError(f"运单明细不存在：{path}")
    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        return tuple(dict(row) for row in csv.DictReader(file))


@lru_cache(maxsize=1)
def load_plan_records() -> tuple[dict[str, str], ...]:
    return aggregate_plans(load_raw_records())


def clear_records_cache() -> None:
    load_raw_records.cache_clear()
    load_plan_records.cache_clear()


def list_planners() -> list[str]:
    return sorted({row["planner_id"] for row in load_plan_records()})


def list_plans_for_planner(planner_id: str) -> list[str]:
    return sorted(
        row["plan_id"] for row in load_plan_records() if row["planner_id"] == planner_id
    )


def get_plan_record(planner_id: str, plan_id: str) -> dict[str, str] | None:
    return next(
        (
            dict(row)
            for row in load_plan_records()
            if row["planner_id"] == planner_id and row["plan_id"] == plan_id
        ),
        None,
    )
