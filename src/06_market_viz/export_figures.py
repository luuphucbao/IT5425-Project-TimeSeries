# export_figures.py - Xuat ban bo anh do hoa mau do phan giai cao phuc vu bao cao
# Phan 6: Truc quan hoa Kham pha (EDA) & Giam sat Thi truong Tai chinh - Vi mo
# Nhom 8 - Hoc phan IT5425: Quan tri du lieu va Truc quan hoa
# Tuan thu nghiem ngat nguyen ly thi giac: Claus Wilke, Edward Tufte, Stephen Few

import sys
from typing import List
from pathlib import Path
import pandas as pd
import numpy as np
import plotly.io as pio

# Thiet lap duong dan import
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
    Xuat bieu do 1: Bieu do nen OHLCV va Volume Subplot da khung thoi gian cho VN-Index.
    """
    out_path = output_dir / "p06_candlestick_vnindex.png"
    print(f"-> Dang sinh bieu do nen OHLCV VN-Index: {out_path.name}...")
    
    # Lay du lieu nens 2 nam gan nhat 2023 - 2024 de hien thi ro net tung phien nen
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
    
    # Cap nhat layout toi uu cho in an / chen bao cao LaTeX
    fig.update_layout(
        title=dict(
            text="<b>Biểu đồ Nến Kỹ thuật OHLCV & Khối lượng Giao dịch VN-Index (2023 – 2024)</b><br>"
                 "<span style='font-size:12px; color:#64748B;'>Tích hợp SMA 20, SMA 50 và dải Bollinger Bands (20, 2σ) | Thiết kế chuẩn Tufte & Wilke</span>",
            font=dict(size=15, color="#1E293B", family="system-ui, sans-serif"),
        ),
        margin=dict(l=60, r=40, t=80, b=40),
    )
    
    # Xuat anh chat luong cao
    fig.write_image(str(out_path), width=1280, height=720, scale=2)
    print(f"   [OK] Da luu: {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")
    return out_path


def export_correlation_heatmap_figure(output_dir: Path = OUTPUT_DIR) -> Path:
    """
    Xuat bieu do 2: Ma tran tuong quan dong Rolling Correlation Heatmap (60 phien).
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
    Xuat bieu do 3: Phan phoi loi suat da chieu bang Violin va Boxplot nhung ben trong.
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
            text="<b>Phân phối Lợi suất Logarit VN-Index theo 4 Chu kỳ Kinh tế (Violin + Boxplot)</b><br>"
                 "<span style='font-size:12px; color:#64748B;'>Làm nổi bật độ dày của đuôi phân phối (Kurtosis), độ xiên (Skewness) và rủi ro cực đoạn</span>",
            font=dict(size=15, color="#1E293B", family="system-ui, sans-serif"),
        ),
        margin=dict(l=60, r=40, t=80, b=50),
    )
    
    fig.write_image(str(out_path), width=1180, height=680, scale=2)
    print(f"   [OK] Da luu: {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")
    return out_path


def export_macro_event_linked_figure(output_dir: Path = OUTPUT_DIR) -> Path:
    """
    Xuat bieu do 4: Loc lien ket Linked Views va chu thich bien co vi mo (Covid-19 Crash).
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
    Xuat bieu do 5: So sanh Suc manh Tuong doi 5 Nganh va Do nhay Beta Vi mo.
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
    Xuat bieu do 6: Ridge Plot tien hoa phan phoi loi suat VN-Index 10 nam (2015 - 2024).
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
    Xuat toan bo 6 bieu do mau xuat ban cua Phan 6.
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

    # Tao them cac ban sao voi ten ngan gon dong nhat voi bao cao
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
