from html import escape

import streamlit as st

from planning.records import get_plan_record, list_planners, list_plans_for_planner

PLANNER_NAMES = {"p_chen": "计划员陈", "p_lin": "计划员林"}
POLICY_NAMES = {
    "wave_30": "30分钟波次",
    "immediate": "即时逐单",
    "dedicated_temp": "分温专配",
}

st.set_page_config(
    page_title="ChainMind · 仓配调度",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_styles() -> None:
    st.markdown(
        """
        <style>
        :root {
            --ink: #1c2b24;
            --muted: #5d6f66;
            --green: #1f6b4a;
            --line: rgba(31, 107, 74, 0.16);
            --paper: #f4f7f4;
        }
        html, body, [class*="css"] {
            font-family: "IBM Plex Sans", "Noto Sans SC", "Microsoft YaHei", sans-serif;
            color: var(--ink);
        }
        .stApp {
            background-color: var(--paper);
            background-image:
                linear-gradient(rgba(31, 107, 74, 0.04) 1px, transparent 1px),
                linear-gradient(90deg, rgba(31, 107, 74, 0.04) 1px, transparent 1px);
            background-size: 28px 28px;
        }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #eef4ef, #f7faf7);
            border-right: 1px solid var(--line);
        }
        .block-container { max-width: 1180px; padding-top: 1.6rem; }
        .brand { display: flex; gap: .7rem; align-items: center; margin-bottom: 1.2rem; }
        .mark {
            width: 2.2rem; height: 2.2rem; display: grid; place-items: center;
            background: var(--ink); color: white; border-radius: 10px; font-family: Consolas, monospace;
        }
        .brand b { display: block; font-family: Georgia, "Noto Serif SC", serif; }
        .brand span { color: var(--muted); font-size: .68rem; letter-spacing: .12em; }
        .kicker { color: var(--green); font-size: .72rem; font-weight: 700; letter-spacing: .14em; }
        .hero {
            padding: 1.6rem 1.8rem; border: 1px solid var(--line); border-radius: 22px;
            background: rgba(255,255,255,.88); box-shadow: 0 16px 40px rgba(28, 43, 36, .06);
        }
        .hero h1 {
            margin: .4rem 0 .4rem; font-family: Georgia, "Noto Serif SC", serif;
            font-size: clamp(1.8rem, 3vw, 2.7rem); font-weight: 600; letter-spacing: -.03em; line-height: 1.12;
        }
        .hero p { max-width: 680px; color: var(--muted); line-height: 1.7; }
        .chips { display: flex; flex-wrap: wrap; gap: .45rem; margin-top: .9rem; }
        .chip, .status {
            border-radius: 999px; padding: .28rem .6rem; font-size: .75rem;
            border: 1px solid var(--line); background: #f7faf7;
        }
        .status { color: #8a601e; background: #f8efd9; font-weight: 700; border: 0; }
        .label { margin: 1.1rem 0 .4rem; color: var(--muted); font-size: .78rem; letter-spacing: .08em; }
        .note { color: var(--muted); font-size: .86rem; margin: .2rem 0 .8rem; }
        .safety { margin-top: 1rem; padding: .7rem .8rem; border-radius: 12px; background: #fff; color: var(--muted); font-size: .82rem; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def safe(value: object) -> str:
    return escape("" if value is None else str(value))


def as_float(record: dict, field: str) -> float | None:
    try:
        return float(record[field])
    except (KeyError, TypeError, ValueError):
        return None


def show_metric(column, label, field, record, baseline, percent=False, inverse=False, unit="", help_text=""):
    current = as_float(record, field)
    base = as_float(baseline, field) if baseline else None
    if current is None:
        value = "—"
    elif percent:
        value = f"{current * 100:.1f}%"
    elif unit == "元":
        value = f"{current:,.0f} 元"
    elif current.is_integer():
        value = f"{int(current)} {unit}".strip()
    else:
        value = f"{current:.2f} {unit}".strip()
    delta = None
    if current is not None and base is not None:
        diff = current - base
        if percent:
            delta = f"{diff * 100:+.1f} pp"
        elif diff.is_integer():
            delta = f"{int(diff):+d} {unit}".strip()
        else:
            delta = f"{diff:+.2f} {unit}".strip()
    with column:
        st.metric(label, value, delta=delta, delta_color="inverse" if inverse else "normal", help=help_text)


inject_styles()
planners = list_planners()
if not planners:
    st.error("没有计划数据。请先运行 python -m scripts.generate_dispatch_records")
    st.stop()

with st.sidebar:
    st.markdown(
        '<div class="brand"><div class="mark">CM</div><div><b>ChainMind</b><span>DISPATCH LAB</span></div></div>',
        unsafe_allow_html=True,
    )
    st.caption("锁定本次复核的计划员、批次和对照。")
    planner_id = st.selectbox(
        "计划员",
        planners,
        format_func=lambda item: f"{PLANNER_NAMES.get(item, item)}（{item}）",
    )
    plan_ids = list_plans_for_planner(planner_id)
    plan_id = st.selectbox("计划批次", plan_ids)
    baseline_choices = ["不使用基线"] + [item for item in plan_ids if item != plan_id]
    baseline_label = st.selectbox("对照基线", baseline_choices)
    baseline_plan_id = "" if baseline_label == "不使用基线" else baseline_label
    if st.button("清空当前对话", use_container_width=True):
        st.session_state["messages"] = []
        st.session_state["pending_prompt"] = None
        st.rerun()
    st.markdown(
        '<div class="safety"><b>示例运单 · 只做复核</b><br>不向车辆或仓库下发指令，也不代替正式排班审批。</div>',
        unsafe_allow_html=True,
    )

context_key = (planner_id, plan_id, baseline_plan_id)
if st.session_state.get("context_key") != context_key:
    st.session_state["context_key"] = context_key
    st.session_state["messages"] = []
    st.session_state["pending_prompt"] = None
    if "agent" in st.session_state:
        st.session_state["agent"].reset_session()

st.session_state.setdefault("messages", [])
st.session_state.setdefault("pending_prompt", None)

record = get_plan_record(planner_id, plan_id) or {}
baseline = get_plan_record(planner_id, baseline_plan_id) or {} if baseline_plan_id else {}
policy = POLICY_NAMES.get(record.get("policy", ""), record.get("policy", ""))

st.markdown(
    f"""
    <section class="hero">
      <div class="kicker">SUPPLY CHAIN · DISPATCH REVIEW</div>
      <h1>把一批运单，收成可复核的调度判断</h1>
      <p>面向补货路径、波次截单和多温共配的计划工作台。页面上的成本、准时率和缺货率，由所选批次的停靠明细直接汇总。</p>
      <div class="chips">
        <span class="status">INCONCLUSIVE</span>
        <span class="chip">{safe(plan_id)}</span>
        <span class="chip">{safe(record.get("network"))}</span>
        <span class="chip">{safe(policy)}</span>
        <span class="chip">{safe(record.get("plan_date"))}</span>
      </div>
    </section>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="label">CURRENT PLAN / 当前批次</div>', unsafe_allow_html=True)
columns = st.columns(4)
show_metric(columns[0], "总成本", "total_cost", record, baseline, inverse=True, unit="元", help_text="运输、温控、延迟和缺货惩罚之和，越低越好")
show_metric(columns[1], "准时率", "on_time_rate", record, baseline, percent=True, help_text="未晚于时间窗结束的门店停靠占比")
show_metric(columns[2], "满足率", "fill_rate", record, baseline, percent=True, help_text="满足量除以需求量")
show_metric(columns[3], "车辆数", "vehicle_count", record, baseline, inverse=True, help_text="本批次使用的车辆数")

st.markdown(
    f'<div class="note">{"相对基线 " + safe(baseline_plan_id) + " 显示差值；成本、车辆数和缺货率下降为改善。" if baseline_plan_id else "当前是绝对值。选择左侧基线后可看改善或退化。"}</div>',
    unsafe_allow_html=True,
)
st.caption(
    f"门店停靠 {record.get('store_stop_count', '—')} · 里程 {record.get('total_distance_km', '—')} km · "
    f"利用率 {float(record.get('vehicle_utilization') or 0) * 100:.1f}% · 来源 {record.get('source', '—')}"
)

with st.expander("查看缺货、迟到和成本分项"):
    extra = st.columns(4)
    show_metric(extra[0], "缺货率", "stockout_rate", record, baseline, percent=True, inverse=True)
    show_metric(extra[1], "平均迟到", "avg_late_min", record, baseline, inverse=True, unit="分钟")
    show_metric(extra[2], "温控成本", "temp_cost", record, baseline, inverse=True, unit="元")
    show_metric(extra[3], "延迟惩罚", "late_penalty", record, baseline, inverse=True, unit="元")
    st.caption(record.get("temp_zone_summary", ""))

st.markdown('<div class="label">DIALOGUE / 调度对话</div>', unsafe_allow_html=True)
if not st.session_state["messages"]:
    st.info("可以先解释指标，再分析当前批次，或生成八节调度复盘。复盘里的数字只来自这一批运单。")

prompts = [
    ("解释核心指标", "解释准时率、订单满足率、车辆利用率和总成本的定义。不要生成调度复盘。"),
    ("分析当前计划", "分析当前计划批次的成本、准时率、缺货率和温区差异。不要生成调度复盘。"),
    ("生成调度复盘", "请为当前计划批次生成完整的调度复盘报告。"),
]
prompt_cols = st.columns(3)
for column, (label, content) in zip(prompt_cols, prompts):
    if column.button(label, use_container_width=True):
        st.session_state["pending_prompt"] = content
        st.rerun()

for message in st.session_state["messages"]:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

typed = st.chat_input("问指标、看当前批次，或要求生成调度复盘")
prompt = st.session_state.pop("pending_prompt", None) or typed
if prompt:
    st.session_state["messages"].append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    chunks: list[str] = []

    def capture(stream):
        for chunk in stream:
            chunks.append(chunk)
            yield chunk

    with st.chat_message("assistant"):
        try:
            if "agent" not in st.session_state:
                from agent.react_agent import ReactAgent

                st.session_state["agent"] = ReactAgent()
            with st.spinner("正在核对运单并组织结论…"):
                st.write_stream(
                    capture(
                        st.session_state["agent"].execute_stream(
                            prompt,
                            planner_id=planner_id,
                            plan_id=plan_id,
                            baseline_plan_id=baseline_plan_id,
                        )
                    )
                )
            answer = "".join(chunks).strip() or "未生成有效回复。"
        except Exception as error:
            answer = f"处理失败：{error}"
            st.error(answer)
    st.session_state["messages"].append({"role": "assistant", "content": answer})
