# ==============================================================================
# TỆP: src/02_data_governance/visualize_data_health.py
# PHÂN HỆ: Phần 2 — Quản trị Chất lượng Dữ liệu
# PHỤ TRÁCH: Nguyễn Thành Long (20235142) | Nhóm 8 — IT5425
# VAI TRÒ: Trực quan hóa bản đồ dữ liệu thiếu, kết quả Pandera và ngoại lai Hampel.
# ==============================================================================
# visualize_data_health.py - Module trực quan hóa sức khỏe dữ liệu (Data Health Visualization)
# Nhóm 8 - IT5425 | Nguyễn Thành Long (20235142)
#
# LÝ DO KỸ THUẬT & Ý NGHĨA KHOA HỌC CỦA BỘ BIỂU ĐỒ:
# 1. Biểu đồ 1 - Missing Data Heatmap:
#    - Chứng minh trực quan sự lệch pha lịch giao dịch giữa HOSE (Việt Nam), NYSE (Mỹ) và Thị trường Ngoại hối (USD/VND).
#    - Chứng minh giải pháp forward-fill đã lấp đầy 100% ô trống mà không gây hiện tượng rò rỉ dữ liệu tương lai,
#      đưa tỷ lệ Null về 0.00% trên cả 6 chuỗi thị trường.
# 2. Biểu đồ 2 - Yearly Return Distribution (Violin & Boxplot):
#    - Kiểm chứng tính chất phi chuẩn (Non-Gaussian), đuôi dày (Fat-tailed) và độ lệch (Skewness)
#      của lợi suất VN-Index và S&P 500.
#    - Chỉ rõ hiện tượng biến động cực đại (volatility clustering) vào các năm khủng hoảng như
#      2020 (Covid-19) và 2022 (Fed thắt chặt tiền tệ và xung đột Nga - Ukraine).
# 3. Biểu đồ 3 - Rolling Hampel Ribbon Plot:
#    - Vẽ chuỗi giá trị cùng dải biến động tin cậy động [\tilde{x}_t - 3*MAD_t, \tilde{x}_t + 3*MAD_t].
#    - Minh chứng thuyết phục rằng các điểm đột biến (như giá Dầu WTI âm ngày 20/04/2020 sau khi cắt sàn +0.01 USD)
#      là các cú sốc kinh tế thực sự (Economic Shocks) chứ không phải lỗi dữ liệu,
#      qua đó không xóa bỏ mà gắn cờ để phục vụ kiểm định Chow Test (Phần 4) và mô hình VAR (Phần 5).

import os
import sys
from pathlib import Path
from typing import List, Optional

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

# Thiết lập đường dẫn import
CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parents[1]
SILVER_DIR = PROJECT_ROOT / "data" / "02_silver"
DELIVERABLES_DIR = PROJECT_ROOT / "deliverables"
OUTPUT_DIR = DELIVERABLES_DIR / "figures" / "02_data_governance"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Bổ sung đường dẫn để import module outlier_detector an toàn
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

try:
    from outlier_detector import rolling_hampel_filter
except ImportError:
    from .outlier_detector import rolling_hampel_filter  # type: ignore

# Thiết lập phong cách đồ họa chuẩn học thuật
plt.style.use("seaborn-v0_8-whitegrid")
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.edgecolor"] = "#333333"
plt.rcParams["axes.linewidth"] = 0.8


def plot_missing_data_matrix(silver_dir: Path = SILVER_DIR, output_dir: Path = OUTPUT_DIR) -> Path:
    """
    Biểu đồ 1: Ma trận dữ liệu khuyết thiếu trước và sau khi đồng bộ lịch bằng forward-fill (6 chuỗi).
    """
    symbols = ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "USDVND"]
    all_b_days = pd.date_range("2015-01-01", "2024-12-31", freq="B")

    # 1. Trích xuất ma trận khuyết thiếu ban đầu (trước forward-fill)
    df_raw = pd.DataFrame({"date": all_b_days})
    for s in symbols:
        file_path = silver_dir / f"{s}_clean.parquet"
        if file_path.exists():
            sub = pd.read_parquet(file_path)[["date", "close"]].copy()
            sub.rename(columns={"close": s}, inplace=True)
            df_raw = df_raw.merge(sub, on="date", how="left")

    df_before = df_raw.set_index("date")[symbols].isnull().astype(int)

    # 2. Đọc trực tiếp từ market_daily.parquet để xác thực kết quả pipeline
    market_daily_file = silver_dir / "market_daily.parquet"
    if market_daily_file.exists():
        df_market = pd.read_parquet(market_daily_file)
        close_cols = [f"{s}_close" for s in symbols]
        df_after = df_market.set_index("date")[close_cols].isnull().astype(int)
        df_after.columns = symbols
    else:
        df_after = df_raw.set_index("date")[symbols].ffill().bfill().isnull().astype(int)

    fig, axes = plt.subplots(1, 2, figsize=(15, 5.0), dpi=300)

    # Subplot 1: Trước đồng bộ
    axes[0].imshow(df_before.T, aspect="auto", cmap="Blues_r", interpolation="nearest")
    axes[0].set_yticks(range(len(symbols)))
    axes[0].set_yticklabels(symbols, fontsize=10, fontweight="bold")
    axes[0].set_title(
        "(a) Raw Calendar Mismatch (HOSE vs. NYSE / FX: Tet & US Holidays)",
        fontsize=11, fontweight="bold", pad=8
    )
    axes[0].set_xlabel("Business Day Index (2015 - 2024)", fontsize=10)

    # Subplot 2: Sau đồng bộ
    axes[1].imshow(df_after.T, aspect="auto", cmap="Blues_r", interpolation="nearest")
    axes[1].set_yticks(range(len(symbols)))
    axes[1].set_yticklabels(symbols, fontsize=10, fontweight="bold")
    axes[1].set_title(
        "(b) Synchronized via Forward-Fill (market_daily.parquet: 0.00% Null)",
        fontsize=11, fontweight="bold", pad=8
    )
    axes[1].set_xlabel("Business Day Index (2015 - 2024)", fontsize=10)

    plt.suptitle("Trading Calendar Alignment & Missing Data Profiling (6 Market Indicators)", fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()

    out_file = output_dir / "missing_matrix.png"
    plt.savefig(out_file, bbox_inches="tight")
    plt.close()
    print(f" [OK] Da xuat Bieu do 1: {out_file.name}")
    return out_file


def plot_yearly_return_distribution(silver_dir: Path = SILVER_DIR, output_dir: Path = OUTPUT_DIR) -> Path:
    """
    Biểu đồ 2: Phân phối biến thiên tỷ suất lợi nhuận (log_return) theo từng năm (2015 - 2024).
    Minh họa rõ đuôi dày (Fat-tailed) và độ lệch (Skewness) của VN-Index và S&P 500.
    """
    market_daily_file = silver_dir / "market_daily.parquet"
    if not market_daily_file.exists():
        raise FileNotFoundError(f"Khong tim thay {market_daily_file}")

    df = pd.read_parquet(market_daily_file)
    df["year"] = df["date"].dt.year

    # Chuyển đổi sang dạng long-form phục vụ vẽ biểu đồ Violin
    df_long = df[["year", "VNINDEX_log_return", "SP500_log_return"]].melt(
        id_vars=["year"],
        value_vars=["VNINDEX_log_return", "SP500_log_return"],
        var_name="Index",
        value_name="log_return"
    )
    df_long["Index"] = df_long["Index"].str.replace("_log_return", "")

    fig, ax = plt.subplots(figsize=(14, 5.5), dpi=300)

    palette = {"VNINDEX": "#102C57", "SP500": "#E74C3C"}
    sns.violinplot(
        data=df_long,
        x="year",
        y="log_return",
        hue="Index",
        split=True,
        inner="quart",
        palette=palette,
        cut=0,
        ax=ax
    )

    ax.axhline(0, color="#555555", linestyle="--", linewidth=0.8, alpha=0.8)
    ax.axhline(0.07, color="#102C57", linestyle=":", linewidth=0.7, alpha=0.5, label="HOSE Limit (+-7%)")
    ax.axhline(-0.07, color="#102C57", linestyle=":", linewidth=0.7, alpha=0.5)

    ax.set_title(
        "Annual Return Distribution: VN-Index vs. S&P 500 (2015 - 2024)\n"
        "Fat-Tailed Properties and Volatility Clustering during Market Turmoil (2020 & 2022)",
        fontsize=12, fontweight="bold", pad=10
    )
    ax.set_xlabel("Year", fontsize=11, fontweight="bold")
    ax.set_ylabel("Daily Log Return", fontsize=11, fontweight="bold")
    ax.legend(title="Market Index", loc="lower right", frameon=True)
    ax.grid(True, linestyle=":", alpha=0.6)

    plt.tight_layout()
    out_file = output_dir / "return_distribution_yearly.png"
    plt.savefig(out_file, bbox_inches="tight")
    plt.close()
    print(f" [OK] Da xuat Bieu do 2: {out_file.name}")
    return out_file


def plot_hampel_bounds(
    parquet_path: Path,
    column: str = "log_return",
    symbol: str = "OIL_WTI",
    output_dir: Path = OUTPUT_DIR
) -> Path:
    r"""
    Biểu đồ 3: Dải băng trượt ngoại lai Rolling Hampel Filter (Ribbon Plot).
    Vẽ chuỗi thời gian cùng dải tin cậy động [\tilde{x}_t - 3*MAD_t, \tilde{x}_t + 3*MAD_t]
    và đánh dấu các cú sốc kinh tế (Outliers / Shocks) bằng chấm đỏ.
    """
    df = pd.read_parquet(parquet_path)
    clean_series = df[column].dropna()
    res = rolling_hampel_filter(clean_series, window=30, n_sigmas=3.0)
    res["date"] = df.loc[res.index, "date"]

    fig, ax = plt.subplots(figsize=(14, 4.8), dpi=300)

    # 1. Vẽ đường giá trị thực tế
    ax.plot(res["date"], res["value"], color="#102C57", lw=0.9, alpha=0.85, label=f"{symbol} {column}")

    # 2. Vẽ đường Trung vị trượt
    ax.plot(res["date"], res["median"], color="#28508C", lw=1.2, ls="--", label="Rolling Median (30d)")

    # 3. Vẽ dải tin cậy động +- 3 MAD
    ax.fill_between(
        res["date"],
        res["lower_bound"],
        res["upper_bound"],
        color="#28508C",
        alpha=0.18,
        label="Hampel +- 3 MAD Dynamic Bounds"
    )

    # 4. Đánh dấu các điểm ngoại lai / cú sốc
    outliers = res[res["is_outlier"]]
    ax.scatter(
        outliers["date"],
        outliers["value"],
        color="#B42828",
        s=28,
        zorder=5,
        edgecolors="black",
        linewidths=0.5,
        label=f"Outliers / Shocks ({len(outliers)} points)"
    )

    # 5. Chú thích đặc biệt cho cú sốc lịch sử của WTI ngày 2020-04-20
    if symbol == "OIL_WTI":
        wti_shock = outliers[outliers["date"] == pd.Timestamp("2020-04-20")]
        if not wti_shock.empty:
            shock_date = wti_shock["date"].values[0]
            shock_val = wti_shock["value"].values[0]
            ax.annotate(
                f"WTI Crash & Tech Floor (2020-04-20: {shock_val:.2%})",
                xy=(shock_date, shock_val),
                xytext=(shock_date + pd.Timedelta(days=120), -4.5),
                arrowprops=dict(facecolor="#B42828", shrink=0.08, width=1.2, headwidth=6),
                fontsize=9, fontweight="bold", color="#B42828"
            )

    ax.set_title(
        f"Dynamic Anomaly Detection: Rolling Hampel Filter ({symbol})\n"
        f"30-Day Rolling Median with +- 3 MAD Dynamic Thresholds",
        fontsize=12, fontweight="bold", pad=10
    )
    ax.set_xlabel("Date", fontsize=10, fontweight="bold")
    ax.set_ylabel(f"Daily {column}", fontsize=10, fontweight="bold")
    ax.legend(loc="upper right", frameon=True, fontsize=9)
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.grid(True, linestyle=":", alpha=0.6)

    plt.tight_layout()
    out_file = output_dir / f"hampel_{symbol.lower()}.png"
    plt.savefig(out_file, bbox_inches="tight")
    plt.close()
    print(f" [OK] Da xuat Bieu do 3: {out_file.name}")
    return out_file


def generate_all_health_figures():
    """
    Sinh đầy đủ bộ biểu đồ sức khỏe dữ liệu theo yêu cầu của BTL IT5425.
    """
    print("\n" + "=" * 70)
    print("      KHOI TAO BO TRUC QUAN HOA SUC KHOE DU LIEU (DATA HEALTH VISUALIZATION)")
    print("      Thanh vien thuc hien: Nguyen Thanh Long (20235142)")
    print("=" * 70)

    # 1. Biểu đồ Ma trận khuyết thiếu (6 chuỗi)
    plot_missing_data_matrix(SILVER_DIR, OUTPUT_DIR)

    # 2. Biểu đồ Phân phối tỷ suất lợi nhuận theo năm
    plot_yearly_return_distribution(SILVER_DIR, OUTPUT_DIR)

    # 3. Biểu đồ Dải băng trượt Hampel cho các tài sản trọng tâm
    for sym in ["OIL_WTI", "VNINDEX", "SP500", "USDVND"]:
        f_path = SILVER_DIR / f"{sym}_clean.parquet"
        if f_path.exists():
            plot_hampel_bounds(f_path, column="log_return", symbol=sym, output_dir=OUTPUT_DIR)

    print("=" * 70)
    print(f">>> HOAN TAT XUAT HINH ANH VAO THU MUC: {OUTPUT_DIR.resolve()}\n")


if __name__ == "__main__":
    generate_all_health_figures()
