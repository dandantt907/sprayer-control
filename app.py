import streamlit as st
import time
import math
from datetime import datetime

# ---------- 页面配置 ----------
st.set_page_config(
    page_title="喷雾机远程操控面板",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------- 自定义样式 ----------
st.markdown("""
<style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    .tank-amount {
        font-size: 72px !important;
        font-weight: 900 !important;
        line-height: 1 !important;
    }

    .control-card {
        background: #f0f2f6;
        border-radius: 16px;
        padding: 24px;
        margin: 4px 0;
    }

    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.3; }
    }
    .spraying-active {
        color: #00c853;
        animation: pulse 0.8s ease-in-out infinite;
    }
    .spraying-inactive {
        color: #9e9e9e;
    }
</style>
""", unsafe_allow_html=True)

# ---------- 初始化 Session State ----------
DEFAULTS = {
    "pressure": 3.0,
    "active_nozzles": 12,
    "max_nozzles": 24,
    "flow_rate": 30.0,
    "tank_capacity": 200.0,
    "tank_current": 200.0,
    "spraying": False,
    "last_update": None,
    "alarm_sent": False,
}

for key, val in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = val


# ---------- 药箱消耗计算 ----------
def update_tank():
    now = time.time()
    if st.session_state.last_update is None:
        st.session_state.last_update = now
        return

    if not st.session_state.spraying:
        st.session_state.last_update = now
        return

    elapsed = now - st.session_state.last_update
    st.session_state.last_update = now

    if elapsed <= 0 or elapsed > 10:
        return

    nozzle_ratio = st.session_state.active_nozzles / st.session_state.max_nozzles
    effective_flow = st.session_state.flow_rate * nozzle_ratio
    drained = effective_flow * (elapsed / 60.0)

    st.session_state.tank_current = max(0.0, st.session_state.tank_current - drained)


update_tank()


# ---------- 回调函数 ----------
def toggle_spraying():
    st.session_state.spraying = not st.session_state.spraying
    st.session_state.last_update = time.time()


def emergency_stop():
    st.session_state.spraying = False
    st.session_state.last_update = time.time()


def reset_tank():
    st.session_state.tank_current = st.session_state.tank_capacity
    st.session_state.alarm_sent = False


# ---------- 衍生状态 ----------
tank_pct = st.session_state.tank_current / st.session_state.tank_capacity
alarm_low = tank_pct <= 0.10
alarm_empty = st.session_state.tank_current <= 0.5
nozzle_ratio = st.session_state.active_nozzles / st.session_state.max_nozzles
effective_flow = st.session_state.flow_rate * nozzle_ratio

# ---------- UI 布局 ----------
col_title, col_clock = st.columns([4, 1])
with col_title:
    st.title("🌿 喷雾机远程操控面板")
with col_clock:
    now_str = datetime.now().strftime("%H:%M:%S")
    st.markdown(
        f"<div style='text-align:right;padding-top:24px;color:#666;font-size:18px;'>⏱ {now_str}</div>",
        unsafe_allow_html=True,
    )

st.divider()

# === 第一行：药箱状态 + 喷雾开关 ===
row1_left, row1_mid, row1_right = st.columns([3, 1, 2])

with row1_left:
    if alarm_empty:
        tank_color = "#d50000"
        tank_label = "⚠️ 药箱已空"
    elif alarm_low:
        tank_color = "#ff6d00"
        tank_label = "⚠️ 余量不足"
    else:
        tank_color = "#00c853"
        tank_label = "药箱余量"

    st.markdown(f"""
    <div style='text-align:center;'>
        <div style='font-size:16px;color:#666;'>{tank_label}</div>
        <div class='tank-amount' style='color:{tank_color};'>
            {st.session_state.tank_current:.1f} <span style='font-size:28px;'>L</span>
        </div>
        <div style='font-size:16px;color:#999;'>容量 {st.session_state.tank_capacity:.0f} L</div>
    </div>
    """, unsafe_allow_html=True)

    st.progress(tank_pct, text=f"剩余 {tank_pct * 100:.1f}%")

with row1_mid:
    st.markdown("<div style='text-align:center;padding-top:16px;'>", unsafe_allow_html=True)

    if st.session_state.spraying:
        status_html = "<div class='spraying-active' style='font-size:24px;font-weight:bold;'>● 喷洒中</div>"
        btn_label = "⏹ 停止喷洒"
        btn_type = "secondary"
    else:
        status_html = "<div class='spraying-inactive' style='font-size:24px;font-weight:bold;'>○ 待机中</div>"
        btn_label = "▶ 开始喷洒"
        btn_type = "primary"

    st.markdown(status_html, unsafe_allow_html=True)
    st.button(btn_label, on_click=toggle_spraying, use_container_width=True, type=btn_type)
    st.markdown("</div>", unsafe_allow_html=True)

with row1_right:
    st.markdown("<div style='text-align:center;padding-top:16px;'>", unsafe_allow_html=True)
    st.markdown("<div style='font-size:14px;color:#999;margin-bottom:8px;'>紧急操作</div>", unsafe_allow_html=True)
    st.button("🛑 紧急停止", on_click=emergency_stop, use_container_width=True)
    st.button("🔄 补充药箱", on_click=reset_tank, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

st.divider()

# === 第二行：操控面板 ===
col_pressure, col_nozzle, col_flow = st.columns(3)

with col_pressure:
    st.markdown("<div class='control-card'>", unsafe_allow_html=True)
    st.subheader("🔧 喷洒压力")

    st.slider(
        "压力 (bar)",
        min_value=0.5,
        max_value=10.0,
        step=0.1,
        key="pressure",
        help="调节喷头出口压力",
        disabled=not st.session_state.spraying,
    )

    pct = st.session_state.pressure / 10.0
    bar_html = "".join(
        f"<div style='display:inline-block;width:14px;height:28px;margin:1px;border-radius:3px;"
        f"background:{'#00c853' if i / 50 < pct else '#e0e0e0'};'></div>"
        for i in range(50)
    )
    st.markdown(f"<div style='text-align:center;'>{bar_html}</div>", unsafe_allow_html=True)
    st.caption(f"当前压力：{st.session_state.pressure:.1f} bar  ≈  {st.session_state.pressure * 14.5:.0f} psi")
    st.markdown("</div>", unsafe_allow_html=True)

with col_nozzle:
    st.markdown("<div class='control-card'>", unsafe_allow_html=True)
    st.subheader("💧 开启喷头数量")

    st.number_input(
        "开启数量",
        min_value=0,
        max_value=st.session_state.max_nozzles,
        step=1,
        key="active_nozzles",
        help="当前工作的喷头数",
    )

    st.caption(
        f"总喷头数：{st.session_state.max_nozzles}  |  "
        f"关闭数：{st.session_state.max_nozzles - st.session_state.active_nozzles}"
    )

    # 喷头网格
    cols_per_row = 8
    rows = math.ceil(st.session_state.max_nozzles / cols_per_row)
    for r in range(rows):
        cols = st.columns(cols_per_row)
        for c in range(cols_per_row):
            idx = r * cols_per_row + c
            if idx < st.session_state.max_nozzles:
                is_active = idx < st.session_state.active_nozzles
                color = "#00c853" if is_active else "#bdbdbd"
                with cols[c]:
                    st.markdown(
                        f"<div style='width:14px;height:14px;border-radius:50%;"
                        f"background:{color};margin:2px auto;'></div>",
                        unsafe_allow_html=True,
                    )

    st.markdown("</div>", unsafe_allow_html=True)

with col_flow:
    st.markdown("<div class='control-card'>", unsafe_allow_html=True)
    st.subheader("⚙️ 液泵流量")

    st.slider(
        "流量 (L/min)",
        min_value=1.0,
        max_value=80.0,
        step=1.0,
        key="flow_rate",
        help="调节液泵输出流量",
        disabled=not st.session_state.spraying,
    )

    flow_pct = st.session_state.flow_rate / 80.0
    st.markdown(f"""
    <div style='background:#e0e0e0;border-radius:8px;height:32px;margin:12px 0;'>
        <div style='background:#2196f3;width:{flow_pct * 100}%;height:100%;border-radius:8px;
            display:flex;align-items:center;justify-content:flex-end;
            padding-right:8px;color:white;font-weight:bold;'>
            {st.session_state.flow_rate:.0f} L/min
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.caption(f"有效喷洒流量：{effective_flow:.1f} L/min")
    st.markdown("</div>", unsafe_allow_html=True)

# === 第三行：实时数据面板 ===
st.divider()
st.subheader("📊 实时运行数据")

metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)

with metric_col1:
    st.metric("喷洒压力", f"{st.session_state.pressure:.1f} bar")
with metric_col2:
    delta_str = (
        f"-{st.session_state.max_nozzles - st.session_state.active_nozzles}"
        if st.session_state.active_nozzles < st.session_state.max_nozzles
        else "全开"
    )
    st.metric(
        "开启喷头",
        f"{st.session_state.active_nozzles}/{st.session_state.max_nozzles}",
        delta=delta_str,
    )
with metric_col3:
    st.metric("有效流量", f"{effective_flow:.1f} L/min")
with metric_col4:
    if st.session_state.spraying and effective_flow > 0:
        remaining_min = st.session_state.tank_current / effective_flow
        st.metric("预计剩余时间", f"{remaining_min:.1f} min")
    else:
        st.metric("预计剩余时间", "--")

# === 告警 ===
if alarm_empty:
    st.error("🆘 药箱已空！请立即补充农药。")
    if st.session_state.spraying:
        st.session_state.spraying = False
elif alarm_low and not st.session_state.alarm_sent:
    st.warning("⚠️ 药箱余量低于 10%，请注意及时补充。")
    st.session_state.alarm_sent = True
elif not alarm_low:
    st.session_state.alarm_sent = False

# === 自动刷新（喷洒中） ===
if st.session_state.spraying:
    time.sleep(0.5)
    st.rerun()
