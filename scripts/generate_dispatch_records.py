"""生成可重复的仓配运单明细。每行是一次停靠，指标由 evaluation.metrics 汇总。"""

import csv
from pathlib import Path

FIELDS = [
    "planner_id",
    "plan_id",
    "baseline_plan_id",
    "plan_date",
    "network",
    "policy",
    "order_id",
    "vehicle_id",
    "stop_seq",
    "node_id",
    "node_name",
    "node_role",
    "temp_zone",
    "demand_qty",
    "fulfilled_qty",
    "shortage_qty",
    "window_start_min",
    "window_end_min",
    "arrive_min",
    "distance_km",
    "travel_min",
    "vehicle_capacity",
    "loaded_qty",
    "transport_cost",
    "temp_cost",
    "late_penalty",
    "shortage_penalty",
]


def _tour(vehicle_id, capacity, loaded, zone, depot_id, depot_name, stops, back):
    """stops: name, demand, fulfilled, w0, w1, arrive, dist, travel, transport, temp, late, shortage_pen."""
    rows = [
        {
            "vehicle_id": vehicle_id,
            "stop_seq": 0,
            "node_id": depot_id,
            "node_name": depot_name,
            "node_role": "depot",
            "temp_zone": zone,
            "demand_qty": 0,
            "fulfilled_qty": 0,
            "shortage_qty": 0,
            "window_start_min": 0,
            "window_end_min": 480,
            "arrive_min": 0,
            "distance_km": 0,
            "travel_min": 0,
            "vehicle_capacity": capacity,
            "loaded_qty": loaded,
            "transport_cost": 0,
            "temp_cost": 0,
            "late_penalty": 0,
            "shortage_penalty": 0,
        }
    ]
    for index, stop in enumerate(stops, start=1):
        name, demand, fulfilled, w0, w1, arrive, dist, travel, transport, temp, late, short_pen = stop
        rows.append(
            {
                "vehicle_id": vehicle_id,
                "stop_seq": index,
                "node_id": f"{vehicle_id}-{index:02d}",
                "node_name": name,
                "node_role": "store",
                "temp_zone": zone,
                "demand_qty": demand,
                "fulfilled_qty": fulfilled,
                "shortage_qty": demand - fulfilled,
                "window_start_min": w0,
                "window_end_min": w1,
                "arrive_min": arrive,
                "distance_km": dist,
                "travel_min": travel,
                "vehicle_capacity": capacity,
                "loaded_qty": 0,
                "transport_cost": transport,
                "temp_cost": temp,
                "late_penalty": late,
                "shortage_penalty": short_pen,
            }
        )
    back_dist, back_travel, back_cost = back
    rows.append(
        {
            "vehicle_id": vehicle_id,
            "stop_seq": len(stops) + 1,
            "node_id": depot_id,
            "node_name": depot_name,
            "node_role": "depot",
            "temp_zone": zone,
            "demand_qty": 0,
            "fulfilled_qty": 0,
            "shortage_qty": 0,
            "window_start_min": 0,
            "window_end_min": 480,
            "arrive_min": stops[-1][5] + back_travel,
            "distance_km": back_dist,
            "travel_min": back_travel,
            "vehicle_capacity": capacity,
            "loaded_qty": 0,
            "transport_cost": back_cost,
            "temp_cost": 0,
            "late_penalty": 0,
            "shortage_penalty": 0,
        }
    )
    return rows


PLANS = [
    {
        "planner_id": "p_chen",
        "plan_id": "plan_20260312_01",
        "baseline_plan_id": "",
        "plan_date": "2026-03-12",
        "network": "合肥市区配",
        "policy": "wave_30",
        "depot": ("D-HF", "合肥中心仓"),
        "tours": [
            ("V1", 90, 70, "ambient", [
                ("望湖城", 22, 22, 40, 100, 78, 8.4, 18, 42, 4, 0, 0),
                ("包河万达", 18, 18, 90, 150, 132, 9.2, 20, 46, 4, 0, 0),
                ("南门换乘", 16, 14, 130, 190, 214, 11.5, 28, 58, 6, 48, 96),
            ], (7.6, 16, 30)),
            ("V2", 70, 58, "chill", [
                ("阜阳路", 14, 14, 50, 110, 96, 6.8, 16, 34, 9, 0, 0),
                ("三孝口", 12, 12, 100, 160, 148, 7.4, 18, 36, 8, 0, 0),
                ("四牌楼", 15, 15, 150, 210, 188, 6.1, 15, 30, 8, 0, 0),
            ], (6.4, 14, 26)),
            ("V3", 60, 42, "frozen", [
                ("亳州路", 10, 10, 60, 120, 108, 10.2, 22, 48, 14, 0, 0),
                ("长江中路", 12, 10, 120, 180, 206, 12.4, 30, 62, 16, 52, 96),
                ("宁国路", 8, 8, 170, 240, 228, 8.6, 18, 40, 12, 0, 0),
            ], (9.1, 20, 36)),
        ],
    },
    {
        "planner_id": "p_chen",
        "plan_id": "plan_20260312_02",
        "baseline_plan_id": "plan_20260312_01",
        "plan_date": "2026-03-12",
        "network": "合肥市区配",
        "policy": "immediate",
        "depot": ("D-HF", "合肥中心仓"),
        "tours": [
            ("V1", 70, 40, "ambient", [
                ("望湖城", 22, 22, 30, 90, 62, 8.4, 18, 70, 4, 0, 0),
                ("包河万达", 18, 18, 70, 130, 112, 10.8, 24, 90, 5, 0, 0),
            ], (8.2, 18, 60)),
            ("V4", 50, 30, "ambient", [
                ("南门换乘", 16, 16, 80, 140, 126, 13.6, 30, 110, 6, 0, 0),
            ], (11.2, 24, 80)),
            ("V2", 70, 41, "chill", [
                ("阜阳路", 14, 14, 40, 100, 84, 6.8, 16, 50, 9, 0, 0),
                ("三孝口", 12, 12, 90, 150, 138, 8.8, 20, 60, 9, 0, 0),
                ("四牌楼", 15, 15, 140, 200, 176, 7.2, 16, 50, 8, 0, 0),
            ], (7.5, 16, 50)),
            ("V3", 60, 30, "frozen", [
                ("亳州路", 10, 10, 50, 110, 98, 10.2, 22, 70, 14, 0, 0),
                ("长江中路", 12, 12, 100, 160, 154, 14.6, 32, 100, 18, 0, 0),
                ("宁国路", 8, 8, 150, 220, 198, 9.4, 20, 70, 13, 0, 0),
            ], (10.4, 22, 70)),
        ],
    },
    {
        "planner_id": "p_chen",
        "plan_id": "plan_20260318_01",
        "baseline_plan_id": "plan_20260312_01",
        "plan_date": "2026-03-18",
        "network": "合肥市区配",
        "policy": "dedicated_temp",
        "depot": ("D-HF", "合肥中心仓"),
        "tours": [
            ("V1", 90, 56, "ambient", [
                ("望湖城", 22, 22, 40, 110, 96, 14.2, 32, 71, 6, 0, 0),
                ("包河万达", 18, 18, 110, 180, 168, 16.5, 36, 82, 7, 0, 0),
                ("南门换乘", 16, 16, 160, 230, 248, 18.4, 40, 92, 8, 36, 0),
            ], (15.2, 34, 76)),
            ("V2", 70, 41, "chill", [
                ("阜阳路", 14, 14, 50, 120, 118, 12.6, 28, 63, 12, 0, 0),
                ("三孝口", 12, 12, 120, 190, 186, 13.8, 30, 69, 13, 0, 0),
                ("四牌楼", 15, 13, 170, 240, 262, 15.1, 34, 75, 14, 44, 96),
            ], (12.4, 28, 62)),
            ("V3", 60, 30, "frozen", [
                ("亳州路", 10, 10, 60, 130, 124, 16.8, 36, 84, 20, 0, 0),
                ("长江中路", 12, 10, 130, 200, 228, 18.2, 40, 91, 22, 56, 96),
                ("宁国路", 8, 8, 190, 260, 252, 14.4, 32, 72, 18, 0, 0),
            ], (16.6, 36, 83)),
        ],
    },
    {
        "planner_id": "p_lin",
        "plan_id": "plan_20260315_01",
        "baseline_plan_id": "",
        "plan_date": "2026-03-15",
        "network": "肥东补货",
        "policy": "wave_30",
        "depot": ("D-FD", "肥东前置仓"),
        "tours": [
            ("F1", 80, 62, "ambient", [
                ("店埠镇", 20, 20, 40, 110, 92, 9.5, 20, 48, 4, 0, 0),
                ("撮镇", 16, 16, 100, 170, 148, 11.2, 24, 56, 5, 0, 0),
                ("龙塘", 14, 12, 150, 220, 236, 13.4, 30, 67, 6, 32, 96),
            ], (10.8, 22, 54)),
            ("F2", 60, 36, "chill", [
                ("桥头集", 12, 12, 50, 120, 104, 8.6, 18, 43, 10, 0, 0),
                ("石塘", 10, 10, 110, 180, 166, 9.4, 20, 47, 11, 0, 0),
                ("众兴", 8, 8, 160, 230, 214, 7.8, 16, 39, 9, 0, 0),
            ], (8.2, 18, 41)),
        ],
    },
    {
        "planner_id": "p_lin",
        "plan_id": "plan_20260320_01",
        "baseline_plan_id": "plan_20260315_01",
        "plan_date": "2026-03-20",
        "network": "肥东补货",
        "policy": "wave_30",
        "depot": ("D-FD", "肥东前置仓"),
        "tours": [
            ("F1", 70, 36, "ambient", [
                ("店埠镇", 20, 20, 40, 110, 86, 9.5, 20, 48, 4, 0, 0),
                ("撮镇", 16, 16, 100, 170, 142, 10.4, 22, 52, 5, 0, 0),
            ], (9.6, 20, 48)),
            ("F3", 40, 14, "ambient", [
                ("龙塘", 14, 14, 80, 150, 128, 12.2, 26, 61, 5, 0, 0),
            ], (11.5, 24, 58)),
            ("F2", 60, 30, "chill", [
                ("桥头集", 12, 12, 50, 120, 102, 8.6, 18, 43, 10, 0, 0),
                ("石塘", 10, 10, 110, 180, 158, 9.1, 20, 45, 10, 0, 0),
                ("众兴", 8, 8, 160, 230, 206, 7.5, 16, 38, 9, 0, 0),
            ], (8.0, 18, 40)),
        ],
    },
]


def build_rows() -> list[dict]:
    rows = []
    for plan in PLANS:
        depot_id, depot_name = plan["depot"]
        for vehicle_id, capacity, loaded, zone, stops, back in plan["tours"]:
            tour_rows = _tour(vehicle_id, capacity, loaded, zone, depot_id, depot_name, stops, back)
            for row in tour_rows:
                order_id = "" if row["node_role"] == "depot" else f"SO-{row['node_id']}"
                rows.append(
                    {
                        "planner_id": plan["planner_id"],
                        "plan_id": plan["plan_id"],
                        "baseline_plan_id": plan["baseline_plan_id"],
                        "plan_date": plan["plan_date"],
                        "network": plan["network"],
                        "policy": plan["policy"],
                        "order_id": order_id,
                        **row,
                    }
                )
    return rows


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    target = root / "data" / "external" / "dispatch_records.csv"
    target.parent.mkdir(parents=True, exist_ok=True)
    rows = build_rows()
    with target.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"已写入 {len(rows)} 行到 {target}")


if __name__ == "__main__":
    main()
