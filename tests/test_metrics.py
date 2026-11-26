from evaluation.metrics import aggregate_plans, compare_plans, validate_raw_records
from planning.records import get_plan_record, list_planners, load_raw_records


def test_records_cover_two_planners_and_validate():
    records = load_raw_records()
    validate_raw_records(records)
    planners = list_planners()
    assert planners == ["p_chen", "p_lin"]
    assert get_plan_record("p_chen", "plan_20260312_01")["policy"] == "wave_30"


def test_cost_identity_and_rates():
    record = get_plan_record("p_chen", "plan_20260312_01")
    total = sum(float(record[name]) for name in ("transport_cost", "temp_cost", "late_penalty", "shortage_penalty"))
    assert abs(total - float(record["total_cost"])) < 1e-6
    demand = float(record["demand_qty"])
    assert abs(float(record["fulfilled_qty"]) / demand - float(record["fill_rate"])) < 5e-5
    assert abs(float(record["shortage_qty"]) / demand - float(record["stockout_rate"])) < 5e-5
    stops = int(record["store_stop_count"])
    assert abs(int(record["on_time_stop_count"]) / stops - float(record["on_time_rate"])) < 5e-5
    assert record["source"] == "computed_from_dispatch_records"
    assert record["gate_status"] == "INCONCLUSIVE"


def test_immediate_uses_more_vehicles_and_distance_than_wave():
    wave = get_plan_record("p_chen", "plan_20260312_01")
    immediate = get_plan_record("p_chen", "plan_20260312_02")
    assert int(immediate["vehicle_count"]) > int(wave["vehicle_count"])
    assert float(immediate["total_distance_km"]) > float(wave["total_distance_km"])
    assert float(immediate["total_cost"]) > float(wave["total_cost"])
    assert float(immediate["on_time_rate"]) > float(wave["on_time_rate"])
    comparison = compare_plans(immediate, wave)
    assert comparison["vehicle_count_direction"] == "regressed"
    assert comparison["on_time_rate_direction"] == "improved"


def test_dedicated_temp_costs_more_than_wave():
    wave = get_plan_record("p_chen", "plan_20260312_01")
    dedicated = get_plan_record("p_chen", "plan_20260318_01")
    assert dedicated["policy"] == "dedicated_temp"
    assert float(dedicated["total_cost"]) > float(wave["total_cost"])
    assert "frozen" in dedicated["temp_zone_summary"]


def test_cannot_read_another_planners_plan():
    assert get_plan_record("p_lin", "plan_20260312_01") is None
    summaries = aggregate_plans(load_raw_records())
    assert len(summaries) == 5
