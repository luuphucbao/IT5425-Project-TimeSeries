# ingest_raw.py - script tai du lieu tho (Bronze layer) tu cac nguon API
# Nhom 8 - IT5425

import argparse
import os
import sys
import time
from pathlib import Path
import pandas as pd
import yfinance as yf

# Them thu muc hien tai vao sys.path de chay doc lap hay chay tu root deu nhan
CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

try:
    from .config import START_DATE, END_DATE, INDICATORS, BRONZE_DIR
except (ImportError, ValueError):
    from config import START_DATE, END_DATE, INDICATORS, BRONZE_DIR


def split_date_range(start, end, max_years=7):
    """Chia khoang ngay thanh cac cua so nhieu nam trong gioi han Vnstock Community."""
    start_dt = pd.Timestamp(start).normalize()
    end_dt = pd.Timestamp(end).normalize()
    if start_dt > end_dt:
        raise ValueError("Ngay bat dau phai nho hon hoac bang ngay ket thuc")
    if max_years < 1:
        raise ValueError("max_years phai lon hon hoac bang 1")

    ranges = []
    current = start_dt
    while current <= end_dt:
        chunk_end = min(current + pd.DateOffset(years=max_years) - pd.Timedelta(days=1), end_dt)
        ranges.append((current.strftime("%Y-%m-%d"), chunk_end.strftime("%Y-%m-%d")))
        current = chunk_end + pd.Timedelta(days=1)
    return ranges


def fetch_vnstock_data(symbol="VNINDEX", start=None, end=None):
    # Gan gia tri mac dinh tu config neu khong truyen vao
    start = start or START_DATE
    end = end or END_DATE

    print(f"-> Dang tai du lieu {symbol} tu Vnstock/VCI...")
    try:
        # Tat telemetry cho pipeline hoc thuat co the tai lap va khong can cau hinh nguoi dung.
        os.environ.setdefault("VNSTOCK_TELEMETRY", "off")
        from vnstock.api.quote import Quote

        q = Quote(symbol=symbol, source="VCI")
        chunks = []
        for chunk_start, chunk_end in split_date_range(start, end):
            chunk = q.history(start=chunk_start, end=chunk_end)
            if chunk is None or chunk.empty:
                raise RuntimeError(f"Khong co du lieu cho cua so {chunk_start} -> {chunk_end}")
            chunks.append(chunk)

        df = pd.concat(chunks, ignore_index=True)
        date_col = "time" if "time" in df.columns else "date"
        parsed_dates = pd.to_datetime(df[date_col], errors="coerce").dt.tz_localize(None)
        start_dt = pd.Timestamp(start)
        end_dt = pd.Timestamp(end)
        df = df.loc[parsed_dates.between(start_dt, end_dt)].copy()
        df[date_col] = parsed_dates.loc[df.index]
        df.sort_values(date_col, inplace=True)
        df.drop_duplicates(subset=[date_col], keep="last", inplace=True)
        df.reset_index(drop=True, inplace=True)

        if df.empty:
            raise RuntimeError(f"Khong co du lieu {symbol} trong khoang yeu cau")

        min_date = pd.to_datetime(df[date_col]).min().date()
        max_date = pd.to_datetime(df[date_col]).max().date()
        print(f"   [OK] Lay duoc {len(df)} dong cho {symbol} ({min_date} -> {max_date})")
        return df
    except Exception as e:
        print(f"   [Loi] Khong tai duoc {symbol}: {e}")
        return None


def fetch_yfinance_data(symbol, start=None, end=None):
    # Gan gia tri mac dinh tu config neu khong truyen vao
    start = start or START_DATE
    end = end or END_DATE

    print(f"-> Dang tai du lieu {symbol} tu Yahoo Finance...")
    try:
        df = yf.download(symbol, start=start, end=end, progress=False)
        if df is not None and not df.empty:
            # Xu ly truong hop yfinance tra ve MultiIndex o cot
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            df.reset_index(inplace=True)
            print(f"   [OK] Lay duoc {len(df)} dong cho {symbol}")
            return df
        else:
            print(f"   [Canh bao] Khong co du lieu cho {symbol}")
            return None
    except Exception as e:
        print(f"   [Loi] Khong tai duoc {symbol}: {e}")
        return None


def fetch_fred_data(url):
    print(f"-> Dang tai du lieu vi mo tu FRED...")
    try:
        df = pd.read_csv(url)
        if df is not None and not df.empty:
            print(f"   [OK] Lay duoc {len(df)} dong tu FRED")
            return df
        else:
            print(f"   [Canh bao] Khong co du lieu tu FRED")
            return None
    except Exception as e:
        print(f"   [Loi] Khong tai duoc FRED: {e}")
        return None


def run_ingestion(indicator_keys=None):
    print("=" * 60)
    print("BAT DAU CRAWL DU LIEU THO (BRONZE LAYER)")
    print(f"Thoi gian: {START_DATE} den {END_DATE}")
    print(f"Thu muc luu: {BRONZE_DIR}")
    print("=" * 60)

    selected_keys = list(INDICATORS) if indicator_keys is None else list(dict.fromkeys(indicator_keys))
    unknown_keys = [key for key in selected_keys if key not in INDICATORS]
    if unknown_keys:
        raise ValueError(f"Chi so khong hop le: {', '.join(unknown_keys)}")

    summary = {}
    failed_keys = []

    for key in selected_keys:
        info = INDICATORS[key]
        save_path = BRONZE_DIR / f"{key}_raw.csv"
        df = None

        if info["source"] == "vnstock":
            df = fetch_vnstock_data(info["symbol"])
        elif info["source"] == "yfinance":
            df = fetch_yfinance_data(info["symbol"])
        elif info["source"] == "fred_csv":
            df = fetch_fred_data(info["source_detail"])

        if df is not None:
            df.to_csv(save_path, index=False)
            summary[key] = f"{len(df)} dong (da luu vao {save_path.name})"
        else:
            summary[key] = "That bai"
            failed_keys.append(key)

        time.sleep(0.5)

    print("\n" + "=" * 60)
    print("KET QUA TAI DU LIEU THO:")
    for k, v in summary.items():
        print(f" - {k:10}: {v}")
    print("=" * 60)
    print("Hoan thanh crawl tang Bronze!\n")

    if failed_keys:
        raise RuntimeError(f"Khong tai duoc du lieu cho: {', '.join(failed_keys)}")

    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Tai du lieu tho vao Bronze layer")
    parser.add_argument(
        "--indicator",
        action="append",
        choices=sorted(INDICATORS),
        help="Chi tai chi so duoc chon; co the lap lai tham so nay.",
    )
    args = parser.parse_args()
    run_ingestion(args.indicator)
