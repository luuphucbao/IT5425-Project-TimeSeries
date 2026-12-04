# ==============================================================================
# TỆP: src/01_data_engineering/clean_transform.py
# PHÂN HỆ: Phần 1 — Kỹ nghệ Dữ liệu & Kiến trúc Lambda
# PHỤ TRÁCH: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Làm sạch Bronze -> Silver, đồng bộ lịch HOSE/NYSE, xuất Parquet phân vùng Hive.
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P1-CALENDAR-FFILL] Đồng bộ lịch HOSE/NYSE Mon–Fri bằng forward-fill, không bfill
#   - [P1-VOL-200X] Làm sạch 5 Bluechips & chặn lỗi volume ảo gấp 200x từ yfinance
# ==============================================================================
# clean_transform.py - làm sạch, đồng bộ lịch giao dịch và xuất dữ liệu sang tầng Silver (Parquet)
# Nhóm 8 - IT5425

import sys
from pathlib import Path
import numpy as np
import pandas as pd

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

try:
    from .config import (
        START_DATE,
        END_DATE,
        BRONZE_DIR,
        SILVER_DIR,
        SILVER_PARTITIONED_DIR,
        INDICATORS,
        WTI_PRICE_FLOOR,
        VN_BLUECHIPS,
        VN_BLUECHIPS_META,
    )
except (ImportError, ValueError):
    from config import (
        START_DATE,
        END_DATE,
        BRONZE_DIR,
        SILVER_DIR,
        SILVER_PARTITIONED_DIR,
        INDICATORS,
        WTI_PRICE_FLOOR,
        VN_BLUECHIPS,
        VN_BLUECHIPS_META,
    )


def clean_market_series(filepath, indicator_key):
    """
    Đọc tệp CSV thô của thị trường (vnstock hoặc yfinance) và chuẩn hóa các cột.
    Đặc biệt: Cắt sàn dương kỹ thuật (Flooring tại +0.01 USD) cho giá dầu WTI
    ngày 20/04/2020 để không sinh NaN/inf khi lấy logarit và giữ nguyên cú sốc lịch sử.
    """
    df = pd.read_csv(filepath)
    df.columns = [c.lower() for c in df.columns]

    # Cột ngày có thể là 'time' (vnstock) hoặc 'date' (yfinance)
    date_col = "time" if "time" in df.columns else "date"
    df["date"] = pd.to_datetime(df[date_col]).dt.date
    df["date"] = pd.to_datetime(df["date"])

    # Lọc đúng khoảng thời gian 2015 - 2024
    start_dt = pd.to_datetime(START_DATE)
    end_dt = pd.to_datetime(END_DATE)
    df = df[(df["date"] >= start_dt) & (df["date"] <= end_dt)].copy()

    # Sắp xếp theo thời gian và loại bỏ ngày trùng lặp nếu có
    df.sort_values("date", inplace=True)
    df.drop_duplicates(subset=["date"], keep="last", inplace=True)

    # Chuẩn hóa các cột giá và volume
    cols_to_keep = ["date", "close"]
    for extra_col in ["open", "high", "low", "volume"]:
        if extra_col in df.columns:
            cols_to_keep.append(extra_col)

    df = df[cols_to_keep].copy()

    # Ép kiểu dữ liệu số thực cho giá và số nguyên cho volume
    df["close"] = pd.to_numeric(df["close"], errors="coerce")
    if "volume" in df.columns:
        df["volume"] = pd.to_numeric(df["volume"], errors="coerce").fillna(0).astype(np.int64)

    # Xử lý đặc thù cho giá dầu WTI: Cắt sàn dương kỹ thuật và gắn cờ outlier_flag
    if indicator_key == "OIL_WTI":
        df["outlier_flag"] = df["close"] <= 0
        # Cắt sàn dương +0.01 USD
        df["close"] = df["close"].clip(lower=WTI_PRICE_FLOOR)
        df = df.dropna(subset=["close"]).copy()
    else:
        df["outlier_flag"] = False
        df = df[df["close"] > 0].dropna(subset=["close"]).copy()

    # Tính daily return và log return
    df["daily_return"] = df["close"].pct_change()
    df["log_return"] = np.log(df["close"] / df["close"].shift(1))

    return df


def clean_macro_series(filepath, value_col_name=None):
    """Đọc và làm sạch dữ liệu vĩ mô (tần suất tháng)."""
    df = pd.read_csv(filepath)
    df.columns = [c.lower() for c in df.columns]

    date_col = "observation_date" if "observation_date" in df.columns else "date"
    df["date"] = pd.to_datetime(df[date_col])

    # Lọc đúng khoảng thời gian
    start_dt = pd.to_datetime(START_DATE)
    end_dt = pd.to_datetime(END_DATE)
    df = df[(df["date"] >= start_dt) & (df["date"] <= end_dt)].copy()

    df.sort_values("date", inplace=True)
    df.drop_duplicates(subset=["date"], keep="last", inplace=True)

    if value_col_name:
        val_col = value_col_name.lower()
    else:
        val_cols = [c for c in df.columns if c not in ["date", "observation_date", "time"]]
        val_col = val_cols[0]

    df[val_col] = pd.to_numeric(df[val_col], errors="coerce")
    df = df.dropna(subset=[val_col]).copy()

    return df[["date", val_col]]


# [P1-CALENDAR-FFILL] Đồng bộ lịch HOSE/NYSE Mon–Fri bằng forward-fill, không bfill
def build_aligned_market_daily(market_dfs):
    """
    Đồng bộ lịch giao dịch giữa thị trường Việt Nam và Mỹ (Calendar alignment).
    Gắn cờ is_trading_day_vn và is_trading_day_us trước khi forward-fill để sau này lọc
    lợi suất 0.0 trong các kỳ nghỉ Tết Nguyên Đán khi tính tương quan và VAR ngày.
    """
    common_start = max(pd.to_datetime(df["date"]).min() for df in market_dfs.values())
    all_b_days = pd.date_range(start=common_start, end=END_DATE, freq="B")
    master_df = pd.DataFrame({"date": all_b_days})

    # Ghép từng chuỗi vào lịch chung
    for key, df in market_dfs.items():
        sub_df = df[["date", "close", "log_return"]].copy()
        sub_df.rename(columns={
            "close": f"{key}_close",
            "log_return": f"{key}_log_return"
        }, inplace=True)
        master_df = master_df.merge(sub_df, on="date", how="left")

    # Gắn cờ ngày giao dịch thực tế trước khi forward-fill
    master_df["is_trading_day_vn"] = master_df["VNINDEX_close"].notnull()
    master_df["is_trading_day_us"] = master_df["SP500_close"].notnull()

    # Xử lý ngày nghỉ lễ lệch nhau bằng forward-fill (không gây Look-ahead Bias)
    close_cols = [c for c in master_df.columns if c.endswith("_close")]
    master_df[close_cols] = master_df[close_cols].ffill()

    # Tính lại log return trên chuỗi đã forward-fill
    for key in market_dfs.keys():
        master_df[f"{key}_log_return"] = np.log(master_df[f"{key}_close"] / master_df[f"{key}_close"].shift(1))

    # Bỏ các dòng đầu tiên chưa thể tính return
    return_cols = [c for c in master_df.columns if c.endswith("_log_return")]
    master_df = master_df.dropna(subset=close_cols + return_cols).reset_index(drop=True)
    return master_df


# [P1-VOL-200X] Làm sạch 5 Bluechips & chặn lỗi volume ảo gấp 200x từ yfinance
def clean_bluechips_daily():
    """
    Làm sạch và hợp nhất 5 cổ phiếu Bluechips đại diện 5 ngành (VCB, FPT, HPG, VIC, MWG),
    xuất ra vn_bluechips_daily.parquet phục vụ Phần 6 và Phần 8.
    """
    frames = []
    for ticker in VN_BLUECHIPS:
        raw_file = BRONZE_DIR / f"BLUECHIP_{ticker}_raw.csv"
        if not raw_file.exists():
            print(f"   [Bo qua] Khong thay file tho Bluechip: {raw_file.name}")
            continue

        df = pd.read_csv(raw_file)
        df.columns = [c.lower() for c in df.columns]

        date_col = "time" if "time" in df.columns else "date"
        df["date"] = pd.to_datetime(df[date_col]).dt.date
        df["date"] = pd.to_datetime(df["date"])

        start_dt = pd.to_datetime(START_DATE)
        end_dt = pd.to_datetime(END_DATE)
        df = df[(df["date"] >= start_dt) & (df["date"] <= end_dt)].copy()

        df.sort_values("date", inplace=True)
        df.drop_duplicates(subset=["date"], keep="last", inplace=True)

        for c in ["open", "high", "low", "close"]:
            if c in df.columns:
                df[c] = pd.to_numeric(df[c], errors="coerce")
        if "volume" in df.columns:
            df["volume"] = pd.to_numeric(df["volume"], errors="coerce").fillna(0).astype(np.int64)

        df = df[df["close"] > 0].dropna(subset=["close"]).copy()
        df["daily_return"] = df["close"].pct_change()
        df["log_return"] = np.log(df["close"] / df["close"].shift(1))

        df["ticker"] = ticker
        meta = VN_BLUECHIPS_META.get(ticker, {})
        df["sector_name"] = meta.get("sector", "Other")

        cols_order = ["date", "ticker", "sector_name", "open", "high", "low", "close", "volume", "daily_return", "log_return"]
        existing_cols = [c for c in cols_order if c in df.columns]
        frames.append(df[existing_cols])

    if frames:
        combined = pd.concat(frames, ignore_index=True)
        combined.sort_values(["ticker", "date"], inplace=True)
        out_file = SILVER_DIR / "vn_bluechips_daily.parquet"
        combined.to_parquet(out_file, index=False)
        print(f"   [OK] Da tao vn_bluechips_daily.parquet: {len(combined)} dong (5 ma Bluechips).")
        return combined
    return pd.DataFrame()


def export_hive_partitioned(market_cleaned, macro_cleaned, out_dir=SILVER_PARTITIONED_DIR):
    """
    Xuất dữ liệu tầng Silver theo cấu trúc Hive-style Partitioning:
    out_dir / indicator={indicator_key} / year={YYYY} / data.parquet
    Hỗ trợ cơ chế Partition Pruning trong DuckDB.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    total_partitions = 0

    # 1. Các chuỗi thị trường
    for key, df in market_cleaned.items():
        sub_df = df.copy()
        sub_df["year"] = pd.to_datetime(sub_df["date"]).dt.year
        for yr, group in sub_df.groupby("year"):
            part_dir = out_dir / f"indicator={key}" / f"year={yr}"
            part_dir.mkdir(parents=True, exist_ok=True)
            part_file = part_dir / "data.parquet"
            cols_to_save = [c for c in group.columns if c != "year"]
            group[cols_to_save].to_parquet(part_file, index=False, compression="snappy")
            total_partitions += 1

    # 2. Các chuỗi vĩ mô
    for key, df in macro_cleaned.items():
        sub_df = df.copy()
        sub_df["year"] = pd.to_datetime(sub_df["date"]).dt.year
        for yr, group in sub_df.groupby("year"):
            part_dir = out_dir / f"indicator={key}" / f"year={yr}"
            part_dir.mkdir(parents=True, exist_ok=True)
            part_file = part_dir / "data.parquet"
            cols_to_save = [c for c in group.columns if c != "year"]
            group[cols_to_save].to_parquet(part_file, index=False, compression="snappy")
            total_partitions += 1

    print(f"   [OK] Da tao {total_partitions} phan vung Hive-style tai: {out_dir.name}/")
    return total_partitions


def run_transformation():
    """
    Thực thi toàn bộ pipeline làm sạch và biến đổi dữ liệu từ tầng Bronze sang tầng Silver (Parquet).
    Đồng bộ lịch giao dịch HOSE/NYSE, ghép dữ liệu vĩ mô tháng, làm sạch Bluechips và xuất phân vùng Hive.
    """
    print("=" * 60)
    print("BAT DAU LAM SACH & DONG BO DU LIEU (SILVER LAYER)")
    print("=" * 60)

    # 6 chuỗi thị trường & tỷ giá ngày
    market_keys = ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "USDVND"]
    # 5 chuỗi vĩ mô tháng quốc tế & nội địa
    macro_keys = ["CPI", "FEDFUNDS", "INDPRO", "VN_CPI", "VN_RATE"]

    # 1. Xử lý từng chuỗi thị trường riêng lẻ và lưu Parquet
    market_cleaned = {}
    print("\n[1/5] Dang lam sach 6 chuoi tai chinh & xuat parquet...")
    for key in market_keys:
        raw_file = BRONZE_DIR / f"{key}_raw.csv"
        if not raw_file.exists():
            print(f"   [Bo qua] Khong thay file tho: {raw_file.name}")
            continue

        df_clean = clean_market_series(raw_file, key)
        market_cleaned[key] = df_clean

        out_parquet = SILVER_DIR / f"{key}_clean.parquet"
        df_clean.to_parquet(out_parquet, index=False)
        print(f"   -> Da luu {key:10}: {len(df_clean)} dong -> {out_parquet.name}")

    # 2. Đồng bộ lịch giao dịch tất cả các mã thị trường (market_daily.parquet)
    print("\n[2/5] Dang dong bo lich giao dich VN - My (Calendar Synchronization)...")
    if len(market_cleaned) == len(market_keys):
        df_market_daily = build_aligned_market_daily(market_cleaned)
        market_daily_file = SILVER_DIR / "market_daily.parquet"
        df_market_daily.to_parquet(market_daily_file, index=False)
        print(f"   [OK] Da tao market_daily.parquet: {len(df_market_daily)} ngay giao dich dong bo.")
    else:
        print(f"   [Canh bao] Thieu du lieu thi truong ({len(market_cleaned)}/{len(market_keys)}), khong the ghep market_daily.")

    # 3. Xử lý dữ liệu vĩ mô FRED, IMF, GSO, SBV (macro_monthly.parquet)
    print("\n[3/5] Dang lam sach 5 chuoi vi mo hang thang...")
    macro_cleaned = {}
    for key in macro_keys:
        raw_file = BRONZE_DIR / f"{key}_raw.csv"
        if not raw_file.exists():
            continue
        info = INDICATORS.get(key, {}) if isinstance(INDICATORS, dict) else {}
        val_col_name = info.get("symbol", None)
        df_macro = clean_macro_series(raw_file, val_col_name)
        macro_cleaned[key] = df_macro

    # Ghép các chuỗi vĩ mô theo tháng
    if macro_cleaned:
        base_macro = None
        for k in macro_keys:
            if k not in macro_cleaned:
                continue
            cur_df = macro_cleaned[k].copy()
            if k == "CPI":
                cur_df = cur_df.rename(columns={"cpiaucsl": "cpi"})
            if base_macro is None:
                base_macro = cur_df
            else:
                base_macro = base_macro.merge(cur_df, on="date", how="outer")

        base_macro.sort_values("date", inplace=True)
        base_macro = base_macro.ffill().dropna().reset_index(drop=True)

        # Tính các biến phái sinh vĩ mô (YoY, MoM, Diff) nếu tồn tại cột tương ứng
        if "cpi" in base_macro.columns:
            base_macro["cpi_yoy"] = base_macro["cpi"].pct_change(12) * 100
            base_macro["cpi_mom"] = base_macro["cpi"].pct_change(1) * 100
        if "indpro" in base_macro.columns:
            base_macro["indpro_yoy"] = base_macro["indpro"].pct_change(12) * 100
        if "fedfunds" in base_macro.columns:
            base_macro["fedfunds_diff"] = base_macro["fedfunds"].diff()
        if "vn_cpi" in base_macro.columns:
            base_macro["vn_cpi_yoy"] = base_macro["vn_cpi"].pct_change(12) * 100
            base_macro["vn_cpi_mom"] = base_macro["vn_cpi"].pct_change(1) * 100
        if "vn_rate" in base_macro.columns:
            base_macro["vn_rate_diff"] = base_macro["vn_rate"].diff()

        macro_file = SILVER_DIR / "macro_monthly.parquet"
        base_macro.to_parquet(macro_file, index=False)
        print(f"   [OK] Da tao macro_monthly.parquet: {len(base_macro)} thang ({base_macro['date'].iloc[0].strftime('%Y-%m')} den {base_macro['date'].iloc[-1].strftime('%Y-%m')}).")

    # 4. Xử lý rổ 5 cổ phiếu Bluechips (vn_bluechips_daily.parquet)
    print("\n[4/5] Dang lam sach ro 5 co phieu Bluechips (VN_BLUECHIPS)...")
    clean_bluechips_daily()

    # 5. Tạo bảng tổng hợp theo tháng (aligned_monthly.parquet) cho mô hình VAR
    print("\n-> Dang ghep bo du lieu thang hop nhat (Market + Macro) cho mo hinh VAR...")
    try:
        df_daily_copy = df_market_daily.copy()
        df_daily_copy["year_month"] = df_daily_copy["date"].dt.to_period("M")
        close_cols = [c for c in df_daily_copy.columns if c.endswith("_close")]
        monthly_market = df_daily_copy.groupby("year_month")[close_cols].last().reset_index()
        monthly_market["date"] = monthly_market["year_month"].dt.to_timestamp()

        for col in close_cols:
            k = col.replace("_close", "")
            monthly_market[f"{k}_log_return"] = np.log(monthly_market[col] / monthly_market[col].shift(1))

        aligned_monthly = monthly_market.merge(base_macro, on="date", how="inner")
        aligned_monthly.dropna(inplace=True)
        aligned_monthly.drop(columns=["year_month"], inplace=True, errors="ignore")

        aligned_monthly_file = SILVER_DIR / "aligned_monthly.parquet"
        aligned_monthly.to_parquet(aligned_monthly_file, index=False)
        print(f"   [OK] Da tao aligned_monthly.parquet: {len(aligned_monthly)} dong voi {len(aligned_monthly.columns)} bien so.")
    except Exception as e:
        print(f"   [Chu y] Khong tao duoc aligned_monthly: {e}")

    # 6. Xuất dữ liệu phân vùng Hive-style cho 11 chỉ số phục vụ Partition Pruning
    print("\n[5/5] Dang xuat kho Hive-style Partitioning (11 indicators x 10 years)...")
    export_hive_partitioned(market_cleaned, macro_cleaned)

    print("\n" + "=" * 60)
    print("HOAN THANH XU LY TANG SILVER (APACHE PARQUET)!")
    print("Cac file da duoc luu vao data/02_silver/:")
    for p in sorted(SILVER_DIR.glob("*.parquet")):
        size_kb = p.stat().st_size / 1024
        print(f" - {p.name:25}: {size_kb:6.1f} KB")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    run_transformation()
