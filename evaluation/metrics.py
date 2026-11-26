"""由运单停靠明细计算计划批次指标。数值只来自明细汇总，不由模型估算。"""

from __future__ import annotations

import math
import re
from collections import defaultdict
from functools import lru_cache
from typing import Any, Mapping

import yaml

from utils.path_tools import get_abs_path


@lru_cache(maxsize=1)
def load_metrics_config() -> dict[str, Any]:
    with open(get_abs_path("config/metrics.yml"), "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def _num(row: Mapping[str, str], field: str) -> float:
    try:
        value = float(row[field])
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(
            f"字段 {field} 必须是数值，plan={row.get('plan_id', '')} node={row.get('node_id', '')}"
        ) from error
    if not math.isfinite(value):
        raise ValueError(f"字段 {field} 必须是有限数值")
    return value


def _fmt(value: float, digits: int) -> str:
    text = f"{value:.{digits}f}".rstrip("0").rstrip(".")
    return text or "0"


def validate_raw_records(records: tuple[dict[str, str], ...]) -> None:
    if not records:
        raise ValueError("运单明细 CSV 为空")

    config = load_metrics_config()
    required = set(config["required_fields"])
    missing = required.difference(records[0])
    if missing:
        raise ValueError(f"运单明细缺少字段：{', '.join(sorted(missing))}")

    plan_pattern = re.compile(str(config["plan_id_pattern"]))
    plans: dict[tuple[str, str], tuple[str, ...]] = {}
    keys: set[tuple[str, str]] = set()

    for row in records:
        planner_id = row["planner_id"].strip()
        plan_id = row["plan_id"].strip()
        if not planner_id or not row["vehicle_id"].strip() or not row["node_id"].strip():
            raise ValueError("planner_id、vehicle_id、node_id 不得为空")
        if not plan_pattern.fullmatch(plan_id):
            raise ValueError(f"plan_id 格式无效：{plan_id}")
        if row["node_role"].strip() not in {"depot", "store"}:
            raise ValueError(f"node_role 只能是 depot 或 store：{row['node_role']}")

        demand = _num(row, "demand_qty")
        fulfilled = _num(row, "fulfilled_qty")
        shortage = _num(row, "shortage_qty")
        if demand < 0 or fulfilled < 0 or shortage < 0:
            raise ValueError("需求、满足量和缺货量不得为负")
        if abs((demand - fulfilled) - shortage) > 1e-6:
            raise ValueError(
                f"缺货量必须等于需求减满足量：{plan_id}/{row['node_id']}"
            )
        if _num(row, "window_end_min") < _num(row, "window_start_min"):
            raise ValueError(f"时间窗结束早于开始：{plan_id}/{row['node_id']}")
        for field in (
            "distance_km",
            "travel_min",
            "transport_cost",
            "temp_cost",
            "late_penalty",
            "shortage_penalty",
            "vehicle_capacity",
            "loaded_qty",
        ):
            if _num(row, field) < 0:
                raise ValueError(f"{field} 不得为负")

        key = (planner_id, plan_id)
        keys.add(key)
        identity = (
            row["baseline_plan_id"].strip(),
            row["plan_date"].strip(),
            row["network"].strip(),
            row["policy"].strip(),
        )
        if key in plans and plans[key] != identity:
            raise ValueError(f"同一计划的身份字段不一致：{planner_id}/{plan_id}")
        plans[key] = identity

    for (planner_id, plan_id), (baseline_id, *_rest) in plans.items():
        if not baseline_id:
            continue
        if baseline_id == plan_id:
            raise ValueError(f"计划不能把自己设为基线：{plan_id}")
        if (planner_id, baseline_id) not in keys:
            raise ValueError(f"基线计划不存在：{planner_id}/{baseline_id}")


def _is_store(row: Mapping[str, str]) -> bool:
    return row["node_role"].strip() == "store"


def _utilization_row(row: Mapping[str, str]) -> bool:
    return row["node_role"].strip() == "depot" and _num(row, "loaded_qty") > 0


def aggregate_plan(rows: list[dict[str, str]]) -> dict[str, str]:
    """把一个计划批次的停靠明细汇总成一条可引用的指标记录。"""
    if not rows:
        raise ValueError("计划明细为空")

    first = rows[0]
    stores = [row for row in rows if _is_store(row)]
    if not stores:
        raise ValueError(f"计划没有门店停靠：{first['plan_id']}")

    demand = sum(_num(row, "demand_qty") for row in stores)
    fulfilled = sum(_num(row, "fulfilled_qty") for row in stores)
    shortage = sum(_num(row, "shortage_qty") for row in stores)
    on_time = 0
    late_minutes = 0.0
    for row in stores:
        late = max(0.0, _num(row, "arrive_min") - _num(row, "window_end_min"))
        late_minutes += late
        if late == 0:
            on_time += 1

    loads = [row for row in rows if _utilization_row(row)]
    if not loads:
        raise ValueError(f"计划缺少出库装载记录：{first['plan_id']}")
    utilization_values = []
    for row in loads:
        capacity = _num(row, "vehicle_capacity")
        if capacity <= 0:
            raise ValueError(f"车辆容量必须大于 0：{row['vehicle_id']}")
        loaded = _num(row, "loaded_qty")
        if loaded > capacity + 1e-6:
            raise ValueError(f"装载量超过容量：{row['vehicle_id']}")
        utilization_values.append(loaded / capacity)

    zones: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in stores:
        zones[row["temp_zone"].strip()].append(row)

    zone_parts = []
    for zone in sorted(zones):
        zone_rows = zones[zone]
        zone_on_time = sum(
            1
            for row in zone_rows
            if _num(row, "arrive_min") <= _num(row, "window_end_min")
        )
        zone_demand = sum(_num(row, "demand_qty") for row in zone_rows)
        zone_shortage = sum(_num(row, "shortage_qty") for row in zone_rows)
        zone_parts.append(
            f"{zone}:stops={len(zone_rows)},on_time_rate={_fmt(zone_on_time / len(zone_rows), 4)},"
            f"shortage_qty={_fmt(zone_shortage, 2)},demand_qty={_fmt(zone_demand, 2)}"
        )

    transport = sum(_num(row, "transport_cost") for row in rows)
    temp_cost = sum(_num(row, "temp_cost") for row in rows)
    late_penalty = sum(_num(row, "late_penalty") for row in rows)
    shortage_penalty = sum(_num(row, "shortage_penalty") for row in rows)
    total_cost = transport + temp_cost + late_penalty + shortage_penalty

    return {
        "planner_id": first["planner_id"].strip(),
        "plan_id": first["plan_id"].strip(),
        "baseline_plan_id": first["baseline_plan_id"].strip(),
        "plan_date": first["plan_date"].strip(),
        "network": first["network"].strip(),
        "policy": first["policy"].strip(),
        "raw_row_count": str(len(rows)),
        "store_stop_count": str(len(stores)),
        "order_count": str(len({row["order_id"].strip() for row in stores})),
        "vehicle_count": str(len({row["vehicle_id"].strip() for row in rows})),
        "vehicle_ids": ",".join(sorted({row["vehicle_id"].strip() for row in rows})),
        "total_distance_km": _fmt(sum(_num(row, "distance_km") for row in rows), 2),
        "total_travel_min": _fmt(sum(_num(row, "travel_min") for row in rows), 2),
        "on_time_stop_count": str(on_time),
        "late_stop_count": str(len(stores) - on_time),
        "on_time_rate": _fmt(on_time / len(stores), 4),
        "avg_late_min": _fmt(late_minutes / len(stores), 2),
        "demand_qty": _fmt(demand, 2),
        "fulfilled_qty": _fmt(fulfilled, 2),
        "shortage_qty": _fmt(shortage, 2),
        "fill_rate": _fmt(fulfilled / demand, 4) if demand else "",
        "stockout_rate": _fmt(shortage / demand, 4) if demand else "",
        "vehicle_utilization": _fmt(sum(utilization_values) / len(utilization_values), 4),
        "transport_cost": _fmt(transport, 2),
        "temp_cost": _fmt(temp_cost, 2),
        "late_penalty": _fmt(late_penalty, 2),
        "shortage_penalty": _fmt(shortage_penalty, 2),
        "total_cost": _fmt(total_cost, 2),
        "temp_zone_summary": ";".join(zone_parts),
        "source": "computed_from_dispatch_records",
        "gate_status": "INCONCLUSIVE",
    }


def aggregate_plans(records: tuple[dict[str, str], ...]) -> tuple[dict[str, str], ...]:
    validate_raw_records(records)
    grouped: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for row in records:
        grouped[(row["planner_id"].strip(), row["plan_id"].strip())].append(row)
    summaries = [aggregate_plan(rows) for rows in grouped.values()]
    summaries.sort(key=lambda item: (item["planner_id"], item["plan_id"]))
    return tuple(summaries)


def compare_plans(current: Mapping[str, str], baseline: Mapping[str, str]) -> dict[str, str]:
    """给出绝对差，并标明哪一个方向算改善。相对变化在基线为 0 时留空。"""
    specs = (
        ("total_cost", "lower", 2),
        ("on_time_rate", "higher", 4),
        ("fill_rate", "higher", 4),
        ("stockout_rate", "lower", 4),
        ("vehicle_count", "lower", 0),
        ("total_distance_km", "lower", 2),
        ("vehicle_utilization", "higher", 4),
    )
    result: dict[str, str] = {}
    for field, better, digits in specs:
        current_value = float(current[field])
        baseline_value = float(baseline[field])
        delta = current_value - baseline_value
        if baseline_value == 0:
            relative = ""
        else:
            relative = _fmt(delta / baseline_value, 4)
        improved = delta < 0 if better == "lower" else delta > 0
        if abs(delta) < 1e-9:
            direction = "unchanged"
        else:
            direction = "improved" if improved else "regressed"
        result[f"{field}_delta"] = _fmt(delta, digits if digits else 2)
        result[f"{field}_relative"] = relative
        result[f"{field}_direction"] = direction
    return result
