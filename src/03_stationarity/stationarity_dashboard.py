# ==============================================================================
# TỆP: src/03_stationarity/stationarity_dashboard.py
# PHÂN HỆ: Phần 3 — Biến đổi & Chẩn đoán Tính dừng
# PHỤ TRÁCH: Vũ Hoàng Dương (202416175) | Nhóm 8 — IT5425
# VAI TRÒ: Giao diện Tab 6 chẩn đoán tính dừng ADF/KPSS và biểu đồ ACF/PACF.
# ==============================================================================
"""Dashboard Streamlit độc lập và thành phần trực quan hóa tái sử dụng cho Phần 3."""

from __future__ import annotations

import inspect
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

MODULE_DIR = Path(__file__).resolve().parent
if str(MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(MODULE_DIR))

from stationarity_visualization import (  # noqa: E402
    TRANSFORM_LABELS,
    build_before_after_chart,
    build_correlogram_chart,
    build_pvalue_heatmap,
    load_dashboard_data,
    prepare_comparison_data,
    prepare_correlogram_data,
)


def _p_label(value: object) -> str:
    """Định dạng giá trị p-value để hiển thị trên thẻ chỉ số."""
    if pd.isna(value):
        return "Không có"
    number = float(value)
    return "<0.0001" if number < 1e-4 else f"{number:.4f}"


def _stretch_kwargs(component) -> dict[str, object]:
    """Trả về tham số giãn rộng tương thích giữa Streamlit mới và bản tối thiểu 1.35."""

    if "width" in inspect.signature(component).parameters:
        return {"width": "stretch"}
    return {"use_container_width": True}


@st.cache_data(show_spinner=False)
def _cached_load_dashboard_data(db_path_str: str | None):
    """Tải dữ liệu dashboard Phần 3 từ DuckDB kèm bộ nhớ đệm Streamlit."""
    return load_dashboard_data(db_path=db_path_str)


def render_stationarity_dashboard(
    in_tab: bool = True,
    *,
    db_path: str | Path | None = None,
) -> None:
    """Hiển thị ba biểu đồ chẩn đoán tính dừng Phần 3 trong Streamlit.

    Hàm có thể chạy độc lập hoặc được nhúng trực tiếp vào dashboard Phần 8.
    """

    if in_tab:
        st.subheader("Kiểm định tính dừng · Phần 3")
    st.caption(
        "So sánh dữ liệu gốc với chuỗi sau biến đổi, xem ACF/PACF và đối chiếu "
        "ADF/KPSS trên cùng mẫu kiểm định."
    )
    try:
        db_path_str = str(db_path) if db_path else None
        data = _cached_load_dashboard_data(db_path_str)
    except (FileNotFoundError, RuntimeError) as exc:
        st.error(str(exc))
        return

    indicators = data.diagnostics["indicator_key"].dropna().unique().tolist()
    if not indicators:
        st.warning("Chưa có chuỗi nào được kiểm định.")
        return
    default_index = indicators.index("VNINDEX") if "VNINDEX" in indicators else 0
    control_col1, control_col2 = st.columns([1, 2])
    with control_col1:
        indicator_key = st.selectbox("Chỉ số", indicators, index=default_index, key="p3_indicator")

    all_candidates = data.diagnostics.loc[data.diagnostics["indicator_key"] == indicator_key]
    candidate_names = all_candidates["transform_name"].tolist()
    selected_rows = all_candidates.loc[all_candidates["selected_for_p5"]]
    preferred = (
        str(selected_rows.iloc[0]["transform_name"])
        if not selected_rows.empty
        else candidate_names[-1]
    )
    with control_col2:
        transform_name = st.selectbox(
            "Phép biến đổi cần xem",
            candidate_names,
            index=candidate_names.index(preferred),
            format_func=lambda name: f"{TRANSFORM_LABELS.get(name, name)} · {name}",
            key=f"p3_transform_{indicator_key}",
        )

    diagnostic = all_candidates.loc[all_candidates["transform_name"] == transform_name].iloc[0]
    comparison = prepare_comparison_data(
        data.series,
        indicator_key,
        transform_name,
        use_persisted_stationary=bool(diagnostic["selected_for_p5"]),
    )
    metadata = data.series.loc[data.series["indicator_key"] == indicator_key].iloc[0]
    alpha = float(diagnostic["alpha"])
    status = str(diagnostic["stationarity_status"])
    confirmed = status == "stationary"

    cols = st.columns(4)
    cols[0].metric("Số quan sát kiểm định", f"{int(diagnostic['nobs']):,}")
    cols[1].metric("ADF p-value", _p_label(diagnostic["adf_pvalue"]))
    cols[2].metric("KPSS p-value", _p_label(diagnostic["kpss_pvalue"]))
    cols[3].metric(
        "Kết luận",
        "Đạt I(0)" if confirmed else "Chưa xác nhận",
        "Được chọn cho P5" if bool(diagnostic["selected_for_p5"]) else None,
        delta_color="off",
    )
    st.caption(
        f"{metadata['indicator_name']} · {metadata['frequency']} · "
        f"mẫu {pd.Timestamp(diagnostic['sample_start']):%d/%m/%Y}–"
        f"{pd.Timestamp(diagnostic['sample_end']):%d/%m/%Y} · α = {alpha:g}. "
        "ADF đạt khi p < α; KPSS đạt khi p ≥ α."
    )
    if not confirmed:
        st.warning(
            "Phép biến đổi này chưa được cả ADF và KPSS xác nhận là I(0). "
            "Các biểu đồ dưới đây dùng để chẩn đoán, không phải đầu vào đã duyệt cho Phần 5."
        )
    elif transform_name == "raw_value":
        st.info("Chuỗi gốc đã đạt I(0); hai đường trước/sau trùng nhau vì không cần biến đổi.")

    tab_comparison, tab_acf, tab_heatmap = st.tabs(
        ["Trước ↔ Sau", "ACF / PACF", "Ma trận ADF / KPSS"]
    )
    plotly_config = {"displaylogo": False, "scrollZoom": True, "toImageButtonOptions": {"scale": 2}}

    with tab_comparison:
        st.plotly_chart(
            build_before_after_chart(
                comparison,
                indicator_key,
                transform_name,
                unit=str(metadata["unit"]),
            ),
            **_stretch_kwargs(st.plotly_chart),
            config=plotly_config,
            key="p3_before_after_chart",
        )
        st.caption(
            "Hai trục tung dùng đơn vị riêng. Đường đứt ở biểu đồ dưới là mốc 0 "
            "cho chuỗi sai phân, hoặc trung bình mẫu cho chuỗi mức."
        )

    with tab_acf:
        usable = int(pd.to_numeric(comparison["transformed_value"], errors="coerce").notna().sum())
        if usable < 20:
            st.info("Cần ít nhất 20 quan sát hợp lệ để xem ACF/PACF.")
        else:
            max_available = min(60, (usable - 1) // 2)
            max_lags = st.slider(
                "Số độ trễ hiển thị",
                min_value=1,
                max_value=max_available,
                value=min(20, max_available),
                key="p3_max_lags",
            )
            coefficients = prepare_correlogram_data(
                comparison,
                data.acf_pacf,
                indicator_key,
                transform_name,
                max_lags,
            )
            st.plotly_chart(
                build_correlogram_chart(coefficients, indicator_key, transform_name),
                **_stretch_kwargs(st.plotly_chart),
                config=plotly_config,
                key="p3_correlogram_chart",
            )
            st.caption(
                "Vùng mờ và hai đường đứt là ngưỡng tham chiếu ±1.96/√T, "
                "với T là số quan sát hợp lệ của chuỗi đang vẽ. "
                "Cột màu cam vượt ngưỡng; ngưỡng này không thay thế kiểm định ADF/KPSS."
            )

    with tab_heatmap:
        heatmap_scope = st.radio(
            "Phạm vi hiển thị ma trận:",
            options=["selected_p5", "current_indicator", "all"],
            format_func=lambda k: {
                "selected_p5": "11 phép biến đổi cuối cùng được chọn (★)",
                "current_indicator": f"Chỉ chỉ số đang chọn ({indicator_key})",
                "all": f"Toàn bộ {len(data.diagnostics)} phép thử",
            }[k],
            horizontal=True,
            key="p3_heatmap_scope",
        )
        if heatmap_scope == "selected_p5":
            visible = data.diagnostics.loc[data.diagnostics["selected_for_p5"].astype(bool)]
            if visible.empty:
                visible = data.diagnostics
        elif heatmap_scope == "current_indicator":
            visible = all_candidates
        else:
            visible = data.diagnostics
        st.plotly_chart(
            build_pvalue_heatmap(visible, alpha=alpha),
            **_stretch_kwargs(st.plotly_chart),
            config=plotly_config,
            key="p3_pvalue_heatmap",
        )
        st.caption(
            "Mỗi ô ghi p-value thật: xanh dương là đạt tiêu chí của phép kiểm định, "
            "cam là chưa đạt, xám là thiếu kết quả (bảng màu an toàn mù màu CVD). "
            "★ đánh dấu phép biến đổi bàn giao cho Phần 5. "
            "KPSS có thể báo p = 0.1000 do giới hạn bảng tra của statsmodels."
        )
        with st.expander("Xem bảng kết quả kiểm định chi tiết"):
            st.dataframe(
                visible[
                    [
                        "indicator_key",
                        "transform_name",
                        "nobs",
                        "adf_statistic",
                        "adf_pvalue",
                        "kpss_statistic",
                        "kpss_pvalue",
                        "stationarity_status",
                        "selected_for_p5",
                    ]
                ],
                **_stretch_kwargs(st.dataframe),
                hide_index=True,
            )


class StationarityDashboardComponent:
    """Lớp bao bọc gọn nhẹ để nhúng giao diện Phần 3 vào dashboard Phần 8."""

    def __init__(self, db_path: str | Path | None = None):
        """Khởi tạo thành phần dashboard với đường dẫn cơ sở dữ liệu tùy chọn."""
        self.db_path = db_path

    def render(self) -> None:
        """Kết xuất giao diện chẩn đoán tính dừng trong ngữ cảnh tab."""
        render_stationarity_dashboard(in_tab=True, db_path=self.db_path)


def main() -> None:
    """Khởi chạy ứng dụng Streamlit độc lập cho phòng thí nghiệm tính dừng Phần 3."""
    st.set_page_config(
        page_title="Stationarity Lab | IT5425",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    st.title("Stationarity Lab")
    st.caption("IT5425 · Phần 3 · HUST / SOICT")
    render_stationarity_dashboard(in_tab=False)


if __name__ == "__main__":
    main()
