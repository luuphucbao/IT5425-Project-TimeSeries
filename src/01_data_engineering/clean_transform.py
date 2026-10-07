# clean_transform.py - lam sach, dong bo lich giao dich va xuat du lieu sang silver (parquet)
# Nhom 8 - IT5425

import sys
from pathlib import Path
import numpy as np
import pandas as pd

# Them thu muc hien tai vao path de import config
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
    )
except (ImportError, ValueError):
    from config import (
        START_DATE,
        END_DATE,
        BRONZE_DIR,
        SILVER_DIR,
        SILVER_PARTITIONED_DIR,
        INDICATORS,
    )


def clean_market_series(filepath, indicator_key):
    # Doc file csv tho cua thi truong (vnstock hoac yfinance) va chuan hoa cot
    df = pd.read_csv(filepath)

    # Chuan hoa ten cot ve chu thuong
    df.columns = [c.lower() for c in df.columns]

    # Cot ngay co the la 'time' (vnstock) hoac 'date' (yfinance)
    date_col = "time" if "time" in df.columns else "date"
    df["date"] = pd.to_datetime(df[date_col]).dt.date
    df["date"] = pd.to_datetime(df["date"])

    # Loc dung khoang thoi gian 2015 - 2024
    start_dt = pd.to_datetime(START_DATE)
    end_dt = pd.to_datetime(END_DATE)
    df = df[(df["date"] >= start_dt) & (df["date"] <= end_dt)].copy()

    # Sap xep theo thoi gian va loai bo ngay trung lap neu co
    df.sort_values("date", inplace=True)
    df.drop_duplicates(subset=["date"], keep="last", inplace=True)

    # Chuan hoa cac cot gia va volume
    cols_to_keep = ["date", "close"]
    for extra_col in ["open", "high", "low", "volume"]:
        if extra_col in df.columns:
            cols_to_keep.append(extra_col)

    df = df[cols_to_keep].copy()

    # Ep kieu du lieu so thuc cho gia va so nguyen cho volume
    df["close"] = pd.to_numeric(df["close"], errors="coerce")
    if "volume" in df.columns:
        df["volume"] = pd.to_numeric(df["volume"], errors="coerce").fillna(0).astype(np.int64)

    # Bo cac dong bi loi gia (neu close <= 0 hoac bi null)
    df = df[df["close"] > 0].dropna(subset=["close"]).copy()

    # Tinh daily return va log return
    df["daily_return"] = df["close"].pct_change()
    df["log_return"] = np.log(df["close"] / df["close"].shift(1))

    return df


def clean_macro_series(filepath, value_col_name=None):
    # Doc va lam sach du lieu vi mo tu FRED (tuan suat thang)
    df = pd.read_csv(filepath)
    df.columns = [c.lower() for c in df.columns]

    # Cot ngay cua FRED thuong la observation_date
    date_col = "observation_date" if "observation_date" in df.columns else "date"
    df["date"] = pd.to_datetime(df[date_col])

    # Loc dung khoang thoi gian
    start_dt = pd.to_datetime(START_DATE)
    end_dt = pd.to_datetime(END_DATE)
    df = df[(df["date"] >= start_dt) & (df["date"] <= end_dt)].copy()

    df.sort_values("date", inplace=True)
    df.drop_duplicates(subset=["date"], keep="last", inplace=True)

    if value_col_name:
        val_col = value_col_name.lower()
    else:
        val_cols = [c for c in df.columns if c not in ["date", "observation_date"]]
        val_col = val_cols[0]

    df[val_col] = pd.to_numeric(df[val_col], errors="coerce")
    df = df.dropna(subset=[val_col]).copy()

    return df[["date", val_col]]


def build_aligned_market_daily(market_dfs):
    # Dong bo lich giao dich giua thi truong Viet Nam va My (Calendar alignment)
    # Bat dau tai moc som nhat ma tat ca chuoi deu da co quan sat de khong bfill
    # gia tu tuong lai ve dau ky (look-ahead bias).
    common_start = max(pd.to_datetime(df["date"]).min() for df in market_dfs.values())
    all_b_days = pd.date_range(start=common_start, end=END_DATE, freq="B")
    master_df = pd.DataFrame({"date": all_b_days})

    # Merge tung chuoi vao lich chung
    for key, df in market_dfs.items():
        sub_df = df[["date", "close", "log_return"]].copy()
        sub_df.rename(columns={
            "close": f"{key}_close",
            "log_return": f"{key}_log_return"
        }, inplace=True)
        master_df = master_df.merge(sub_df, on="date", how="left")

    # Xu ly ngay nghi le lech nhau bang Forward-fill (ffill)
    # Nghia la neu hom nay thi truong nghi, gia duoc giu nguyen bang gia dong cua gan nhat
    # Kieu dien nay khong bi lo du lieu tuong lai (No Look-ahead bias)
    close_cols = [c for c in master_df.columns if c.endswith("_close")]
    master_df[close_cols] = master_df[close_cols].ffill()

    # Tinh lai log return tren chuoi da ffill de lien tuc
    for key in market_dfs.keys():
        master_df[f"{key}_log_return"] = np.log(master_df[f"{key}_close"] / master_df[f"{key}_close"].shift(1))

    # Bo cac dong chua the tinh return; tuyet doi khong dien nguoc tu tuong lai.
    return_cols = [c for c in master_df.columns if c.endswith("_log_return")]
    master_df = master_df.dropna(subset=close_cols + return_cols).reset_index(drop=True)
    return master_df



def export_hive_partitioned(market_cleaned, macro_cleaned, out_dir=SILVER_PARTITIONED_DIR):
    """
    Xuat du lieu tang Silver theo cau truc Hive-style Partitioning:
    out_dir / indicator={indicator_key} / year={YYYY} / data.parquet
    Ho tro co che Partition Pruning trong DuckDB va Apache Arrow: khi truy van loc theo
    indicator hoac year, engine se bo qua hoan toan cac thu muc khong thoa man
    ma khong phai doc bat ky byte nao tu dia.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    total_partitions = 0

    # 1. Cac chuoi thi truong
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

    # 2. Cac chuoi vi mo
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
    print("=" * 60)
    print("BAT DAU LAM SACH & DONG BO DU LIEU (SILVER LAYER)")
    print("=" * 60)

    market_keys = ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY"]
    macro_keys = ["CPI", "FEDFUNDS", "INDPRO"]

    # 1. Xu ly tung chuoi thi truong rieng le va luu parquet
    market_cleaned = {}
    print("\n[1/4] Dang lam sach cac chuoi tai chinh & xuat parquet...")
    for key in market_keys:
        raw_file = BRONZE_DIR / f"{key}_raw.csv"
        if not raw_file.exists():
            print(f"   [Bo qua] Khong thay file tho: {raw_file.name}")
            continue

        df_clean = clean_market_series(raw_file, key)
        market_cleaned[key] = df_clean

        # Luu parquet rieng cho tung ma (vi du VNINDEX_clean.parquet day du OHLCV cho phan 6)
        out_parquet = SILVER_DIR / f"{key}_clean.parquet"
        df_clean.to_parquet(out_parquet, index=False)
        print(f"   -> Da luu {key:10}: {len(df_clean)} dong -> {out_parquet.name}")

    # 2. Dong bo lich giao dich tat ca cac ma thi truong (market_daily.parquet)
    print("\n[2/4] Dang dong bo lich giao dich VN - My (Calendar Synchronization)...")
    if len(market_cleaned) == len(market_keys):
        df_market_daily = build_aligned_market_daily(market_cleaned)
        market_daily_file = SILVER_DIR / "market_daily.parquet"
        df_market_daily.to_parquet(market_daily_file, index=False)
        print(f"   [OK] Da tao market_daily.parquet: {len(df_market_daily)} ngay giao dich dong bo.")
    else:
        print("   [Canh bao] Thieu du lieu thi truong, khong the ghep market_daily.")

    # 3. Xu ly du lieu vi mo FRED (macro_monthly.parquet)
    print("\n[3/4] Dang lam sach du lieu vi mo hang thang tu FRED...")
    macro_cleaned = {}
    for key in macro_keys:
        raw_file = BRONZE_DIR / f"{key}_raw.csv"
        if not raw_file.exists():
            continue
        info = INDICATORS.get(key, {}) if isinstance(INDICATORS, dict) else {}
        val_col_name = info.get("symbol", None)
        df_macro = clean_macro_series(raw_file, val_col_name)
        macro_cleaned[key] = df_macro

    # Merge cac chuoi vi mo theo thang
    if macro_cleaned:
        base_macro = macro_cleaned["CPI"].copy().rename(columns={"cpiaucsl": "cpi"})
        if "FEDFUNDS" in macro_cleaned:
            fed_df = macro_cleaned["FEDFUNDS"].rename(columns={"fedfunds": "fedfunds"})
            base_macro = base_macro.merge(fed_df, on="date", how="outer")
        if "INDPRO" in macro_cleaned:
            ind_df = macro_cleaned["INDPRO"].rename(columns={"indpro": "indpro"})
            base_macro = base_macro.merge(ind_df, on="date", how="outer")

        base_macro.sort_values("date", inplace=True)
        base_macro = base_macro.ffill().dropna().reset_index(drop=True)

        # Tinh them cac bien phai sinh vi mo (Lam phat YoY va MoM)
        base_macro["cpi_yoy"] = base_macro["cpi"].pct_change(12) * 100
        base_macro["cpi_mom"] = base_macro["cpi"].pct_change(1) * 100
        base_macro["indpro_yoy"] = base_macro["indpro"].pct_change(12) * 100
        base_macro["fedfunds_diff"] = base_macro["fedfunds"].diff()

        macro_file = SILVER_DIR / "macro_monthly.parquet"
        base_macro.to_parquet(macro_file, index=False)
        print(f"   [OK] Da tao macro_monthly.parquet: {len(base_macro)} thang ({base_macro['date'].iloc[0].strftime('%Y-%m')} den {base_macro['date'].iloc[-1].strftime('%Y-%m')}).")

    # 4. Tao bang tong hop theo thang (aligned_monthly.parquet) de san sang cho mo hinh VAR (Phan 5)
    print("\n-> Dang ghep bo du lieu thang hop nhat (Market + Macro) cho mo hinh VAR...")
    try:
        # Lay gia dong cua cuoi thang cua cac ma thi truong
        df_daily_copy = df_market_daily.copy()
        df_daily_copy["year_month"] = df_daily_copy["date"].dt.to_period("M")
        close_cols = [c for c in df_daily_copy.columns if c.endswith("_close")]
        monthly_market = df_daily_copy.groupby("year_month")[close_cols].last().reset_index()
        monthly_market["date"] = monthly_market["year_month"].dt.to_timestamp()

        # Tinh monthly log return
        for col in close_cols:
            k = col.replace("_close", "")
            monthly_market[f"{k}_log_return"] = np.log(monthly_market[col] / monthly_market[col].shift(1))

        # Merge voi du lieu vi mo
        aligned_monthly = monthly_market.merge(base_macro, on="date", how="inner")
        aligned_monthly.dropna(inplace=True)
        aligned_monthly.drop(columns=["year_month"], inplace=True, errors="ignore")

        aligned_monthly_file = SILVER_DIR / "aligned_monthly.parquet"
        aligned_monthly.to_parquet(aligned_monthly_file, index=False)
        print(f"   [OK] Da tao aligned_monthly.parquet: {len(aligned_monthly)} dong voi {len(aligned_monthly.columns)} bien so san sang cho VAR.")
    except Exception as e:
        print(f"   [Chu y] Khong tao duoc aligned_monthly: {e}")

    # 5. Xuat du lieu phan vung Hive-style phuc vu Partition Pruning
    print("\n[4/4] Dang xuat kho tui Hive-style Partitioning (indicator=.../year=...)...")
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
