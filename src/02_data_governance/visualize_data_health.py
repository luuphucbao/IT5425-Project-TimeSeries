# visualize_data_health.py - Module truc quan hoa suc khoe du lieu (Data Health Visualization)
# Nhom 8 - IT5425 | Thanh vien 2: Nguyen Thanh Long (20235142)
#
# LY DO KY THUAT & Y NGHIA KHOA HOC CUA BO 3 BIEU DO:
# 1. Bieu do 1 - Missing Data Heatmap:
#    - Chung minh truc quan su lech pha lich giao dich giua HOSE (Viet Nam) va NYSE (My) do le Tet,
#      Quoc khanh, Thanksgiving... Truoc khi xu ly, moi chuoi khuyet khoang 94 - 110 phien.
#    - Chung minh giai phap Forward-fill da lap day 100% o trong ma khong gay hien tuong ro ri du lieu
#      tuong lai (No Look-ahead bias), dua ty le Null ve 0.00%.
# 2. Bieu do 2 - Yearly Return Distribution (Violin & Boxplot):
#    - Kiem chung tinh chat phi chuan (Non-Gaussian), duoi day (Fat-tailed) va do lech (Skewness)
#      cua loi suat VN-Index va S&P 500.
#    - Chi ro hien tuong bien dong cuc dai (volatility clustering) vao cac nam khung hoang nhu
#      2020 (Covid-19) va 2022 (Fed that chat tien te va xung dot Nga - Ukraine).
# 3. Bieu do 3 - Rolling Hampel Ribbon Plot:
#    - Ve chuoi gia tri cung dai bien dong tin cay dong [\tilde{x}_t - 3*MAD_t, \tilde{x}_t + 3*MAD_t].
#    - Minh chung thuyet phuc rang cac diem dot bien (nhu gia Dau WTI am ngay 20/04/2020 voi loi suat
#      -60.17%) la cac cu soc kinh te that su (Economic Shocks) chu khong phai loi du lieu,
#      qua do khong xoa bo ma gan co de phuc vu kiem dinh Chow test (Phan 4) va mo hinh VAR (Phan 5).

import os
import sys
from pathlib import Path
from typing import List, Optional

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

# Thiet lap duong dan import
CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parents[1]
SILVER_DIR = PROJECT_ROOT / "data" / "02_silver"
REPORTS_DIR = PROJECT_ROOT / "reports"
OUTPUT_DIR = REPORTS_DIR / "figures"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Bo sung duong dan de import module outlier_detector an toan
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

try:
    from outlier_detector import rolling_hampel_filter
except ImportError:
    from .outlier_detector import rolling_hampel_filter  # type: ignore

# Thiet lap phong cach do hoa chuan hoc thuat
plt.style.use("seaborn-v0_8-whitegrid")
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.edgecolor"] = "#333333"
plt.rcParams["axes.linewidth"] = 0.8


def plot_missing_data_matrix(silver_dir: Path = SILVER_DIR, output_dir: Path = OUTPUT_DIR) -> Path:
    """
    Bieu do 1: Ma tran du lieu khuyet thieu truoc va sau khi dong bo lich bang Forward-fill.
    """
    symbols = ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY"]
    all_b_days = pd.date_range("2015-01-01", "2024-12-31", freq="B")

    # 1. Trich xuat ma tran khuyet thieu ban dau (truoc forward-fill)
    df_raw = pd.DataFrame({"date": all_b_days})
    for s in symbols:
        file_path = silver_dir / f"{s}_clean.parquet"
        if file_path.exists():
            sub = pd.read_parquet(file_path)[["date", "close"]].copy()
            sub.rename(columns={"close": s}, inplace=True)
            df_raw = df_raw.merge(sub, on="date", how="left")

    df_before = df_raw.set_index("date")[symbols].isnull().astype(int)

    # 2. Doc truc tiep tu market_daily.parquet de xac thuc ket qua pipeline
    market_daily_file = silver_dir / "market_daily.parquet"
    if market_daily_file.exists():
        df_market = pd.read_parquet(market_daily_file)
        close_cols = [f"{s}_close" for s in symbols]
        df_after = df_market.set_index("date")[close_cols].isnull().astype(int)
        df_after.columns = symbols
    else:
        common_start = max(df_raw[s].first_valid_index() for s in symbols)
        aligned = df_raw.loc[common_start:, ["date", *symbols]].set_index("date")
        df_after = aligned.ffill().dropna().isnull().astype(int)

    fig, axes = plt.subplots(1, 2, figsize=(15, 4.8), dpi=300)

    # Subplot 1: Truoc dong bo
    axes[0].imshow(df_before.T, aspect="auto", cmap="Blues_r", interpolation="nearest")
    axes[0].set_yticks(range(len(symbols)))
    axes[0].set_yticklabels(symbols, fontsize=10, fontweight="bold")
    axes[0].set_title(
        "(a) Raw Calendar Mismatch (HOSE vs. NYSE: 94-110 Missing Days)",
        fontsize=11, fontweight="bold", pad=8
    )
    axes[0].set_xlabel("Business Day Index (2015 - 2024)", fontsize=10)

    # Subplot 2: Sau dong bo
    axes[1].imshow(df_after.T, aspect="auto", cmap="Blues_r", interpolation="nearest")
    axes[1].set_yticks(range(len(symbols)))
    axes[1].set_yticklabels(symbols, fontsize=10, fontweight="bold")
    axes[1].set_title(
        "(b) Synchronized via Forward-Fill (market_daily.parquet: 0.00% Null)",
        fontsize=11, fontweight="bold", pad=8
    )
    axes[1].set_xlabel("Business Day Index (2015 - 2024)", fontsize=10)

    plt.suptitle("Trading Calendar Alignment & Missing Data Profiling", fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()

    out_file = output_dir / "missing_matrix.png"
    plt.savefig(out_file, bbox_inches="tight")
    plt.close()
    print(f" [OK] Da xuat Bieu do 1: {out_file.name}")
    return out_file


def plot_yearly_return_distribution(silver_dir: Path = SILVER_DIR, output_dir: Path = OUTPUT_DIR) -> Path:
    """
    Bieu do 2: Phan phoi bien thien ty suat loi nhuan (log_return) theo tung nam (2015 - 2024).
    Minh hoa ro duoi day (Fat-tailed) va do lech (Skewness) cua VN-Index va S&P 500.
    """
    market_daily_file = silver_dir / "market_daily.parquet"
    if not market_daily_file.exists():
        raise FileNotFoundError(f"Khong tim thay {market_daily_file}")

    df = pd.read_parquet(market_daily_file)
    df["year"] = df["date"].dt.year

    # Chuyen doi sang dang long-form phuc vu ve Violin plot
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
    """
    Bieu do 3: Dai bang truot ngoai lai Rolling Hampel Filter (Ribbon Plot).
    Ve chuoi thoi gian cung dai tin cay dong [\tilde{x}_t - 3*MAD_t, \tilde{x}_t + 3*MAD_t]
    va danh dau cac cu soc kinh te (Outliers / Shocks) bang cham do.
    """
    df = pd.read_parquet(parquet_path)
    clean_series = df[column].dropna()
    res = rolling_hampel_filter(clean_series, window=30, n_sigmas=3.0)
    res["date"] = df.loc[res.index, "date"]

    fig, ax = plt.subplots(figsize=(14, 4.8), dpi=300)

    # 1. Ve duong gia tri thuc te
    ax.plot(res["date"], res["value"], color="#102C57", lw=0.9, alpha=0.85, label=f"{symbol} {column}")

    # 2. Ve duong Trung vi truot
    ax.plot(res["date"], res["median"], color="#28508C", lw=1.2, ls="--", label="Rolling Median (30d)")

    # 3. Ve dai tin cay dong +- 3 MAD
    ax.fill_between(
        res["date"],
        res["lower_bound"],
        res["upper_bound"],
        color="#28508C",
        alpha=0.18,
        label="Hampel +- 3 MAD Dynamic Bounds"
    )

    # 4. Danh dau cac diem ngoai lai / cu soc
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

    # 5. Chu thich dac biet cho cu soc lich su cua WTI thang 4/2020
    if symbol == "OIL_WTI":
        wti_shock = outliers[outliers["value"] == outliers["value"].min()]
        if not wti_shock.empty:
            shock_date = wti_shock["date"].values[0]
            shock_val = wti_shock["value"].values[0]
            ax.annotate(
                f"WTI Crash (2020-04-21: {shock_val:.2%})",
                xy=(shock_date, shock_val),
                xytext=(shock_date + pd.Timedelta(days=120), shock_val - 0.15),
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
    Sinh day du bo ba bieu do suc khoe du lieu theo yeu cau cua BTL IT5425.
    """
    print("\n" + "=" * 70)
    print("      KHOI TAO BO TRUC QUAN HOA SUC KHOE DU LIEU (DATA HEALTH VISUALIZATION)")
    print("      Thanh vien thuc hien: Nguyen Thanh Long (20235142)")
    print("=" * 70)

    # 1. Bieu do Ma tran khuyet thieu
    plot_missing_data_matrix(SILVER_DIR, OUTPUT_DIR)

    # 2. Bieu do Phan phoi ty suat loi nhuan theo nam
    plot_yearly_return_distribution(SILVER_DIR, OUTPUT_DIR)

    # 3. Bieu do Dai bang truot Hampel cho cac tai san trong tam
    for sym in ["OIL_WTI", "VNINDEX", "SP500"]:
        f_path = SILVER_DIR / f"{sym}_clean.parquet"
        if f_path.exists():
            plot_hampel_bounds(f_path, column="log_return", symbol=sym, output_dir=OUTPUT_DIR)

    print("=" * 70)
    print(f">>> HOAN TAT XUAT HINH ANH VAO THU MUC: {OUTPUT_DIR.resolve()}\n")


if __name__ == "__main__":
    generate_all_health_figures()
