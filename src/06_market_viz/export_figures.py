# ==============================================================================
# TỆP: src/06_market_viz/export_figures.py
# PHÂN HỆ: Phần 6 — Giám sát Thị trường & Phân hóa 5 Ngành
# PHỤ TRÁCH: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Xuất biểu đồ tĩnh độ phân giải cao (300 DPI) cho Báo cáo LaTeX Phần 6.
# ==============================================================================
# export_figures.py - Xuất bản bộ ảnh đồ họa mẫu độ phân giải cao phục vụ báo cáo
# Phần 6: Trực quan hóa Khám phá (EDA) & Giám sát Thị trường Tài chính - Vĩ mô
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa
# Tuân thủ nghiêm ngặt nguyên lý thị giác: Claus Wilke, Edward Tufte, Stephen Few

import sys
from typing import List
from pathlib import Path
import pandas as pd
import numpy as np
import plotly.io as pio

# Thiết lập đường dẫn import
CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parents[1]
DELIVERABLES_DIR = PROJECT_ROOT / "deliverables"
OUTPUT_DIR = DELIVERABLES_DIR / "figures" / "06_market_viz"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from candlestick import load_candlestick_data, plot_candlestick
from correlation import (
    load_aligned_returns,
    get_correlation_matrix_at_date,
    plot_correlation_heatmap,
)
from distribution import (
    load_distribution_data,
    plot_distribution_violin,
    plot_ridgeline_distribution,
)
from sector_performance import (
    load_sector_data,
    compute_sector_macro_betas,
    build_sector_relative_strength_chart,
    build_sector_beta_chart,
)
from events_linked import (
    plot_linked_event_view,
    load_macro_events,
)


def export_candlestick_figure(output_dir: Path = OUTPUT_DIR) -> Path:
    """
    Xuất biểu đồ 1: Biểu đồ nến OHLCV và Volume Subplot đa khung thời gian cho VN-Index.
    """
    out_path = output_dir / "p06_candlestick_vnindex.png"
    print(f"-> Dang sinh bieu do nen OHLCV VN-Index: {out_path.name}...")
    
    # Lấy dữ liệu nến 2 năm gần nhất 2023 - 2024 để hiển thị rõ nét từng phiên nến
    df_vn = load_candlestick_data("VNINDEX", start="2023-01-01", end="2024-12-31", timeframe="D")
    fig = plot_candlestick(
        df_vn,
        indicator_key="VNINDEX",
        timeframe="D",
        show_sma=True,
        show_bollinger=True,
        show_volume=True,
        height=720,
    )
    
    # Cập nhật layout tối ưu cho in ấn / chèn báo cáo LaTeX
    fig.update_layout(
        title=dict(
            text="<b>Biểu đồ Nến Kỹ thuật OHLCV & Khối lượng Giao dịch VN-Index (2023 – 2024)</b><br>"
                 "<span style='font-size:12px; color:#64748B;'>Tích hợp SMA 20, SMA 50 và dải Bollinger Bands (20, 2σ) | Thiết kế chuẩn Tufte & Wilke</span>",
            font=dict(size=15, color="#1E293B", family="system-ui, sans-serif"),
        ),
        margin=dict(l=60, r=40, t=80, b=40),
    )
    
    # Xuất ảnh chất lượng cao
    fig.write_image(str(out_path), width=1280, height=720, scale=2)
    print(f"   [OK] Da luu: {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")
    return out_path


def export_correlation_heatmap_figure(output_dir: Path = OUTPUT_DIR) -> Path:
    """
    Xuất biểu đồ 2: Ma trận tương quan động Rolling Correlation Heatmap (60 phiên).
    """
    out_path = output_dir / "p06_rolling_correlation_heatmap.png"
    print(f"-> Dang sinh ma tran tuong quan dong Heatmap: {out_path.name}...")
    
    from correlation import calculate_rolling_correlations
    
    returns_df = load_aligned_returns()
    target_date = "2024-12-31"
    window = 60
    
    rolling_corr = calculate_rolling_correlations(returns_df, window=window)
    corr_matrix, actual_dt = get_correlation_matrix_at_date(rolling_corr, target_date=target_date)
    fig = plot_correlation_heatmap(
        corr_matrix=corr_matrix,
        target_date=actual_dt,
        window=window,
        use_display_names=True,
        height=620,
    )
    
    fig.update_layout(
        margin=dict(l=70, r=50, t=80, b=60),
    )
    
    fig.write_image(str(out_path), width=960, height=720, scale=2)
    print(f"   [OK] Da luu: {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")
    return out_path


def export_return_distribution_figure(output_dir: Path = OUTPUT_DIR) -> Path:
    """
    Xuất biểu đồ 3: Phân phối lợi suất đa chiều bằng Violin và Boxplot nhúng bên trong.
    """
    out_path = output_dir / "p06_return_distribution_violin.png"
    print(f"-> Dang sinh bieu do phan phoi Violin Plot: {out_path.name}...")
    
    df_dist = load_distribution_data(asset="VNINDEX")
    fig = plot_distribution_violin(
        df=df_dist,
        asset="VNINDEX",
        group_by="regime",
        show_box=True,
        show_points="outliers",
        height=640,
    )
    
    fig.update_layout(
        title=dict(
            text="<b>Phân phối Lợi suất Logarit VN-Index theo 4 Chu kỳ Kinh tế (Violin)</b><br>"
                 "<span style='font-size:12px; color:#64748B;'>Làm nổi bật độ dày của đuôi phân phối, độ xiên và rủi ro cực đoan</span>",
            font=dict(size=15, color="#1E293B", family="system-ui, sans-serif"),
        ),
        margin=dict(l=60, r=40, t=80, b=50),
    )
    
    fig.write_image(str(out_path), width=1180, height=680, scale=2)
    print(f"   [OK] Da luu: {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")
    return out_path


def export_macro_event_linked_figure(output_dir: Path = OUTPUT_DIR) -> Path:
    """
    Xuất biểu đồ 4: Lọc liên kết Linked Views và chú thích biến cố vĩ mô (Covid-19 Crash).
    """
    out_path = output_dir / "p06_macro_event_linked_view.png"
    print(f"-> Dang sinh bieu do loc lien ket Linked Views: {out_path.name}...")
    
    df_vn_all = load_candlestick_data("VNINDEX", start="2015-01-01", end="2024-12-31", timeframe="D")
    
    fig = plot_linked_event_view(
        df=df_vn_all,
        event_key="EVT_COVID19_CRASH",
        window_days=14,
        indicator_key="VNINDEX",
        height=820,
    )
    
    fig.update_layout(
        margin=dict(l=60, r=40, t=70, b=50),
    )
    
    fig.write_image(str(out_path), width=1280, height=820, scale=2)
    print(f"   [OK] Da luu: {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")
    return out_path



def export_sector_relative_beta_figure(output_dir: Path = OUTPUT_DIR) -> Path:
    """
    Xuất biểu đồ 5: So sánh Sức mạnh Tương đối 5 Ngành và Độ nhạy Beta Vĩ mô.
    """
    out_path = output_dir / "p06_sector_relative_beta.png"
    print(f"-> Dang sinh bieu do Suc manh Nganh & Beta Vi mo: {out_path.name}...")

    df_betas = compute_sector_macro_betas()
    fig = build_sector_beta_chart(df_betas, height=560)
    fig.write_image(str(out_path), width=1280, height=600, scale=2)
    print(f"   [OK] Da luu: {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")
    return out_path


def export_return_ridgeline_figure(output_dir: Path = OUTPUT_DIR) -> Path:
    """
    Xuất biểu đồ 6: Ridge Plot tiến hóa phân phối lợi suất VN-Index 10 năm (2015 - 2024).
    """
    out_path = output_dir / "p06_return_ridgeline_10y.png"
    print(f"-> Dang sinh bieu do Ridge Plot 10 nam: {out_path.name}...")

    df_vn = load_candlestick_data("VNINDEX", start="2015-01-01", end="2024-12-31", timeframe="D")
    fig = plot_ridgeline_distribution(
        df=df_vn,
        asset="VNINDEX",
        start_year=2015,
        end_year=2024,
        height=620,
    )
    fig.write_image(str(out_path), width=1180, height=640, scale=2)
    print(f"   [OK] Da luu: {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")
    return out_path

def export_all_figures(output_dir: Path = OUTPUT_DIR) -> List[Path]:
    """
    Xuất toàn bộ 6 biểu đồ mẫu xuất bản của Phần 6.
    """
    print("=" * 80)
    print("XUAT TOAN BO 6 BIEU DO MAU XUAT BAN PHAN 6 (MARKET VIZ & EDA)")
    print(f"Thu muc dich: {output_dir}")
    print("=" * 80)

    f1 = export_candlestick_figure(output_dir)
    f2 = export_correlation_heatmap_figure(output_dir)
    f3 = export_return_distribution_figure(output_dir)
    f4 = export_macro_event_linked_figure(output_dir)
    f5 = export_sector_relative_beta_figure(output_dir)
    f6 = export_return_ridgeline_figure(output_dir)

    # Tạo thêm các bản sao với tên ngắn gọn đồng nhất với báo cáo
    import shutil
    shutil.copyfile(output_dir / "p06_rolling_correlation_heatmap.png", output_dir / "p06_correlation_heatmap.png")
    shutil.copyfile(output_dir / "p06_return_distribution_violin.png", output_dir / "p06_return_distributions.png")
    shutil.copyfile(output_dir / "p06_macro_event_linked_view.png", output_dir / "p06_event_window_covid.png")

    results = [f1, f2, f3, f4, f5, f6]
    print("=" * 80)
    print("HOAN THANH XUAT TOAN BO 6 BIEU DO CHUAN CHO PHAN 6!")
    for i, f in enumerate(results, 1):
        print(f"{i}. {f.name}")
    print("=" * 80)
    return results


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    export_all_figures()
