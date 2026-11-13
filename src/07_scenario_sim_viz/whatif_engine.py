# whatif_engine.py - Dong co Tai tinh toan Kich ban What-if & Dynamic Fan Chart
# Phan 7: Truc quan hoa Mo phong Kich ban Chinh sach (What-if Engine) & Mang luoi Rui ro Lan truyen
# Nhom 7 - Hoc phan IT5425: Quan tri du lieu va Truc quan hoa
# Tuan thu nguyen ly thi giac: Edward Tufte, Claus Wilke (Uncertainty Visualization)

import sys
from pathlib import Path
from typing import Optional, Union, Dict, Any, List, Tuple
import pandas as pd
import numpy as np
import plotly.graph_objects as go

PROJECT_ROOT = Path(__file__).resolve().parents[2]
P07_DIR = PROJECT_ROOT / "src" / "07_scenario_sim_viz"
P05_DIR = PROJECT_ROOT / "src" / "05_multidim_var"

for p in [str(PROJECT_ROOT), str(P07_DIR), str(P05_DIR)]:
    if p not in sys.path:
        sys.path.insert(0, p)

from config_p5 import LEVEL_RECONSTRUCTION_MODE

try:
    from constants import (
        HISTORICAL_SCENARIOS,
        COLOR_BASELINE_LINE,
        COLOR_SHOCK_HAWKISH,
        COLOR_SHOCK_BULLISH,
        COLOR_FAN_80,
        COLOR_FAN_95,
        COLOR_TEXT,
        COLOR_SUBTEXT,
        VARIABLE_LABELS,
        get_tufte_layout,
    )
except ImportError:
    from .constants import (
        HISTORICAL_SCENARIOS,
        COLOR_BASELINE_LINE,
        COLOR_SHOCK_HAWKISH,
        COLOR_SHOCK_BULLISH,
        COLOR_FAN_80,
        COLOR_FAN_95,
        COLOR_TEXT,
        COLOR_SUBTEXT,
        VARIABLE_LABELS,
        get_tufte_layout,
    )


# ------------------------------------------------------------------------------
# 1. DONG CO TAI TINH TOAN CÚ SỐC TUC THOI (GIAI HE TAM GIAC CHOLESKY)
# ------------------------------------------------------------------------------
# Phan 5 quy dinh cach bien doi tung bien. Chuoi dung la log-return: thanh truot nhap %, quy doi ln(1 + x/100).
# Con lai (lai suat) la sai phan bac 1: nhap diem %, giu nguyen.
PERCENT_SHOCK_VARS = {var for var, mode in LEVEL_RECONSTRUCTION_MODE.items() if mode == "log_return"}
LARGE_SHOCK_LIMIT = 3.0


def level_unit(var: str) -> str:
    """Don vi cua muc gia tri: ty gia tinh theo VND/USD, cac chi so tinh theo diem."""
    return "VND/USD" if var == "USDVND" else "điểm"


def to_model_units(var: str, value: float) -> float:
    """Quy doi gia tri nhap tren thanh truot sang don vi chuoi dung cua mo hinh VAR."""
    if var not in PERCENT_SHOCK_VARS:
        return float(value)
    if value <= -100.0:
        raise ValueError(f"Cu soc {var} = {value}% khong hop le: gia khong the giam tu 100% tro len")
    return float(np.log1p(value / 100.0))


def _build_irf_cube(service: Any) -> np.ndarray:
    """
    Mang Theta[h, response, impulse] tu bang fact_irf ma dich vu Phan 5 da nap.
    Dich vu co cube tuong tu nhung la thuoc tinh rieng (_irf_cube), nen doc tu bang irf cong khai.
    """
    position = {key: i for i, key in enumerate(service.variables)}
    n_vars = len(service.variables)
    irf = service.irf
    cube = np.zeros((int(irf["horizon"].max()) + 1, n_vars, n_vars))
    cube[irf["horizon"].to_numpy(), irf["response_key"].map(position).to_numpy(),
         irf["impulse_key"].map(position).to_numpy()] = irf["irf_value"].to_numpy()
    return cube


def _structural_shocks(theta_0: np.ndarray, variables: List[str], shocks: Dict[str, float]) -> np.ndarray:
    """
    Tim cu soc truc giao eps sao cho moi bien duoc chon nhan dung gia tri da nhap o ky dau.
    Cong don thuan tung cu soc se lam bien dung sau lech khoi gia tri nguoi dung chon,
    vi no con nhan them phan lan truyen tu bien dung truoc, nen phai giai Theta_0[S, S] * eps_S = d_S.
    """
    eps = np.zeros(len(variables))
    active = {var: val for var, val in shocks.items() if abs(val) >= 1e-6}
    unknown = [var for var in active if var not in variables]
    if unknown:
        raise ValueError(f"Cu soc {unknown} khong co trong mo hinh VAR: {variables}")
    if not active:
        return eps
    idx = [i for i, var in enumerate(variables) if var in active]
    targets = [to_model_units(variables[i], active[variables[i]]) for i in idx]
    eps[idx] = np.linalg.solve(theta_0[np.ix_(idx, idx)], targets)
    return eps


def large_shock_ratios(service: Any, shocks: Dict[str, float], limit: float = LARGE_SHOCK_LIMIT) -> Dict[str, float]:
    """
    Cac cu soc lon hon limit lan do lech chuan phan du mot ky cua chinh bien do, tuc can bac hai
    duong cheo Sigma_u = Theta_0 Theta_0'. Duong cheo Theta_0 chi la phan rieng sau khi tru bien dung truoc.
    Mo hinh tuyen tinh hoc tu bien dong binh thuong, nen ket qua o cac muc nay chi de tham khao.
    """
    cube = _build_irf_cube(service)
    variables = list(service.variables)
    ratios = {}
    for var, val in shocks.items():
        if var in variables:
            ratio = abs(to_model_units(var, val)) / np.linalg.norm(cube[0, variables.index(var), :])
            if ratio > limit:
                ratios[var] = float(ratio)
    return ratios


def absorption_horizon(df_sim: pd.DataFrame, tolerance: float = 0.05) -> Optional[int]:
    """
    Ky dau tien ma tu do tro di |phan ung| luon duoi tolerance x dinh: thoi gian thi truong hap thu cu soc.
    Tra ve None khi khong co cu soc, hoac cu soc chua tat trong khung du bao.
    """
    magnitude = np.abs(df_sim["delta_return"].to_numpy())
    if magnitude.size == 0 or magnitude.max() == 0:
        return None
    last = int(np.nonzero(magnitude >= tolerance * magnitude.max())[0][-1])
    return int(df_sim["horizon"].iloc[last + 1]) if last + 1 < magnitude.size else None


def run_whatif_simulation(
    service: Any = None,
    shocks: Optional[Dict[str, float]] = None,
    target_var: str = "VNINDEX",
    horizon: int = 12,
    **kwargs,
) -> pd.DataFrame:
    """
    Tai tinh toan quy dao du bao sau cu soc trong RAM dua tren IRF truc giao Cholesky:
    Delta Y_{t+h} = Theta_h * eps. Cu soc xay ra o ky du bao dau tien, nen ky du bao h
    nhan phan ung IRF tai h - 1.
    """
    if service is None and "var_service" in kwargs:
        service = kwargs["var_service"]
    if shocks is None and "shock_dict" in kwargs:
        shocks = kwargs["shock_dict"]
    if shocks is None:
        shocks = {}

    df_fc = service.get_forecast_table(indicator_key=target_var)
    if df_fc.empty:
        raise ValueError(f"Khong tim thay bang du bao cho bien {target_var}")

    df_fc = df_fc.sort_values("horizon").head(horizon).copy()
    n_h = len(df_fc)

    cube = _build_irf_cube(service)
    eps = _structural_shocks(cube[0], list(service.variables), shocks)
    responses = cube[: n_h] @ eps
    total_resp = responses[:, list(service.variables).index(target_var)]
    total_cum_resp = np.cumsum(total_resp)

    # Duong co so (Baseline)
    base_ret = df_fc["point_forecast"].values if "point_forecast" in df_fc.columns else df_fc["forecast_return"].values
    base_lvl = df_fc["forecast_level"].values

    # Duong sau cu soc (Shocked)
    shock_ret = base_ret + total_resp
    shock_lvl = base_lvl * np.exp(total_cum_resp)

    # Chenh lech tuong doi (%)
    delta_lvl_pct = (shock_lvl - base_lvl) / base_lvl * 100.0

    # Tinh toan dai tin cay di chuyen dong thoi theo cu soc (Deterministic shift)
    df_result = pd.DataFrame({
        "horizon": df_fc["horizon"].values,
        "baseline_return": base_ret,
        "shocked_return": shock_ret,
        "delta_return": total_resp,
        "baseline_level": base_lvl,
        "shocked_level": shock_lvl,
        "delta_level_pct": delta_lvl_pct,
        "lower_80_return": df_fc["lower_80"].values + total_resp if "lower_80" in df_fc.columns else base_ret,
        "upper_80_return": df_fc["upper_80"].values + total_resp if "upper_80" in df_fc.columns else base_ret,
        "lower_95_return": df_fc["lower_95"].values + total_resp if "lower_95" in df_fc.columns else base_ret,
        "upper_95_return": df_fc["upper_95"].values + total_resp if "upper_95" in df_fc.columns else base_ret,
        "lower_level_80": df_fc["lower_level_80"].values * np.exp(total_cum_resp) if "lower_level_80" in df_fc.columns else shock_lvl,
        "upper_level_80": df_fc["upper_level_80"].values * np.exp(total_cum_resp) if "upper_level_80" in df_fc.columns else shock_lvl,
        "lower_level_95": df_fc["lower_level_95"].values * np.exp(total_cum_resp) if "lower_level_95" in df_fc.columns else shock_lvl,
        "upper_level_95": df_fc["upper_level_95"].values * np.exp(total_cum_resp) if "upper_level_95" in df_fc.columns else shock_lvl,
    })

    return df_result


# ------------------------------------------------------------------------------
# 2. XAY DUNG DYNAMIC FAN CHART KICH BAN WHAT-IF
# ------------------------------------------------------------------------------
def build_scenario_fan_chart(
    df_sim: pd.DataFrame,
    target_var: str = "VNINDEX",
    mode: str = "level",  # 'level' hoac 'return'
    scenario_name: str = "Kịch bản Cú sốc What-if",
    height: int = 540,
) -> go.Figure:
    """
    Dung bieu do Dynamic Fan Chart truc quan hoa quy dao du bao co so
    va kịch ban can thiep cu soc chinh sach kem dải tin cay 80% va 95%.
    """
    if df_sim.empty:
        fig = go.Figure()
        fig.update_layout(title="Không có dữ liệu mô phỏng.")
        return fig

    fig = go.Figure()

    is_level = (mode.lower() == "level")
    horizons = df_sim["horizon"]
    x_axis = [f"+{h}T" for h in horizons]

    y_base = df_sim["baseline_level"] if is_level else df_sim["baseline_return"] * 100.0
    y_shock = df_sim["shocked_level"] if is_level else df_sim["shocked_return"] * 100.0

    y_l95 = df_sim["lower_level_95"] if is_level else df_sim["lower_95_return"] * 100.0
    y_u95 = df_sim["upper_level_95"] if is_level else df_sim["upper_95_return"] * 100.0
    y_l80 = df_sim["lower_level_80"] if is_level else df_sim["lower_80_return"] * 100.0
    y_u80 = df_sim["upper_level_80"] if is_level else df_sim["upper_80_return"] * 100.0

    unit_str = level_unit(target_var) if is_level else "%"
    var_label = VARIABLE_LABELS.get(target_var, target_var)

    # 1. Dai tin cay 95%
    fig.add_trace(
        go.Scatter(
            x=x_axis,
            y=y_u95,
            mode="lines",
            line=dict(width=0),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=x_axis,
            y=y_l95,
            mode="lines",
            line=dict(width=0),
            fill="tonexty",
            fillcolor=COLOR_FAN_95,
            name="Dải tin cậy 95%",
            hoverinfo="skip",
        )
    )

    # 2. Dai tin cay 80%
    fig.add_trace(
        go.Scatter(
            x=x_axis,
            y=y_u80,
            mode="lines",
            line=dict(width=0),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=x_axis,
            y=y_l80,
            mode="lines",
            line=dict(width=0),
            fill="tonexty",
            fillcolor=COLOR_FAN_80,
            name="Dải tin cậy 80%",
            hoverinfo="skip",
        )
    )

    # 3. Duong co so (Baseline)
    fig.add_trace(
        go.Scatter(
            x=x_axis,
            y=y_base,
            mode="lines+markers",
            line=dict(color=COLOR_BASELINE_LINE, width=2.2, dash="dash"),
            marker=dict(size=5),
            name="Đường cơ sở (Baseline)",
            hovertemplate=f"<b>Cơ sở:</b> %{{y:,.2f}} {unit_str}<extra></extra>",
        )
    )

    # 4. Duong sau cu soc (What-if Shocked)
    last_delta = float(df_sim["delta_level_pct"].iloc[-1])
    shock_color = COLOR_SHOCK_HAWKISH if last_delta < 0 else COLOR_SHOCK_BULLISH

    fig.add_trace(
        go.Scatter(
            x=x_axis,
            y=y_shock,
            mode="lines+markers",
            line=dict(color=shock_color, width=3.0),
            marker=dict(size=6, color=shock_color),
            name=f"<b>{scenario_name}</b>",
            hovertemplate=f"<b>Kịch bản:</b> %{{y:,.2f}} {unit_str}<extra></extra>",
        )
    )

    # 5. Direct Annotation o diem lech cuc dai
    # Muc gia tri so sanh theo % lech luy ke; ty suat so sanh theo chenh lech cua chinh thang do
    delta_series = df_sim["delta_level_pct"] if is_level else df_sim["delta_return"] * 100.0
    peak_unit = "%" if is_level else " điểm %"
    max_idx = int(np.argmax(np.abs(delta_series)))
    peak_row = df_sim.iloc[max_idx]
    peak_h = int(peak_row["horizon"])
    peak_delta = float(delta_series.iloc[max_idx])
    peak_y = peak_row["shocked_level"] if is_level else peak_row["shocked_return"] * 100.0
    sign = "+" if peak_delta > 0 else ""

    if abs(peak_delta) > 1e-6:
        fig.add_annotation(
            x=f"+{peak_h}T",
            y=peak_y,
            text=f"<b>Lệch cực đại: {sign}{peak_delta:.2f}{peak_unit}</b>",
            showarrow=True,
            arrowhead=2,
            arrowsize=1,
            arrowwidth=1.5,
            arrowcolor=shock_color,
            ax=40,
            ay=-35 if peak_delta > 0 else 35,
            bgcolor=shock_color,
            font=dict(color="#FFFFFF", size=11, family="system-ui, sans-serif"),
            borderpad=4,
            opacity=0.95,
        )

    title_text = (
        f"<b>Mô Phỏng Kịch Bản Cú Sốc What-if trên {var_label} (Dự Báo {len(df_sim)} Tháng)</b>"
        if is_level
        else f"<b>Mô Phỏng Tác Động Cú Sốc What-if trên Tỷ Suất Sinh Lời {var_label} (%)</b>"
    )
    y_title = f"Mức ({unit_str})" if is_level else f"Biến động ({unit_str})"

    base_layout = get_tufte_layout(title=title_text, height=height)
    fig.update_layout(**base_layout, uirevision="whatif_fan_chart")
    fig.update_yaxes(title=dict(text=y_title, font=dict(size=12)))
    fig.update_xaxes(title=dict(text="Kỳ hạn dự báo (Tháng)", font=dict(size=12)))
    return fig


# ------------------------------------------------------------------------------
# 3. DOI CHIEU DA KICH BAN CHINH SACH (SCENARIO COMPARATOR)
# ------------------------------------------------------------------------------
def build_scenario_comparator(
    service: Any = None,
    target_var: str = "VNINDEX",
    horizon: int = 12,
    height: int = 520,
    **kwargs,
) -> go.Figure:
    """
    Dung bieu do doi chieu dong thoi cac kich ban chinh sach tieu bieu:
    Baseline, Hawkish Fed, Covid Shock, va Bond/Liquidity Shock.
    """
    if service is None and "var_service" in kwargs:
        service = kwargs["var_service"]
    fig = go.Figure()

    preset_keys = ["baseline", "hawkish_fed", "covid_lockdown", "bond_liquidity_shock", "energy_crisis"]

    for key in preset_keys:
        preset = HISTORICAL_SCENARIOS.get(key)
        if not preset:
            continue

        # Moi mo hinh chi co mot phan bien (mo hinh ngay khong co FEDFUNDS): bo qua cu soc ngoai mo hinh
        shocks = {var: val for var, val in preset.get("shocks", {}).items() if var in service.variables}
        color = preset.get("color", "#64748B")
        name = preset.get("name", key)

        df_sim = run_whatif_simulation(
            service=service,
            shocks=shocks,
            target_var=target_var,
            horizon=horizon,
        )

        y_vals = df_sim["delta_level_pct"]
        x_axis = [f"+{h}T" for h in df_sim["horizon"]]
        is_base = (key == "baseline")

        fig.add_trace(
            go.Scatter(
                x=x_axis,
                y=y_vals,
                mode="lines+markers",
                line=dict(
                    color=color,
                    width=2.5 if not is_base else 2.0,
                    dash="dash" if is_base else "solid",
                ),
                marker=dict(size=5 if not is_base else 0),
                name=f"<b>{name}</b>",
                hovertemplate=f"<b>{name}:</b> %{{y:+.2f}}%<extra></extra>",
            )
        )

    # Duong tham chieu 0%
    fig.add_hline(
        y=0.0,
        line_dash="dot",
        line_color="#64748B",
        line_width=1.0,
        annotation_text="Mốc Baseline (0.0%)",
        annotation_position="bottom right",
    )

    var_label = VARIABLE_LABELS.get(target_var, target_var)
    base_layout = get_tufte_layout(
        title=f"<b>Đối Chiếu Đa Kịch Bản Chính Sách: Mức Độ Tác Động Tương Đối Lên {var_label} (%)</b>",
        height=height,
    )
    fig.update_layout(**base_layout, uirevision="scenario_comparator")
    fig.update_yaxes(title=dict(text="Độ lệch so với đường cơ sở (%)", font=dict(size=12)))
    fig.update_xaxes(title=dict(text="Kỳ hạn dự báo (Tháng)", font=dict(size=12)))
    fig.update_layout(margin=dict(l=60, r=40, t=60, b=120))
    return fig
