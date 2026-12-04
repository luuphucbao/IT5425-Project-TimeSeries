# ==============================================================================
# TỆP: src/01_data_engineering/ingest_raw.py
# PHÂN HỆ: Phần 1 — Kỹ nghệ Dữ liệu & Kiến trúc Lambda
# PHỤ TRÁCH: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Thu thập dữ liệu thô tầng Bronze từ vnstock, yfinance, FRED và nguồn vĩ mô nội địa.
# ==============================================================================
# ingest_raw.py - script tải dữ liệu thô (tầng Bronze) từ các nguồn API
# Nhóm 8 - IT5425

import sys
import time
from pathlib import Path
import pandas as pd
import yfinance as yf

# Thêm thư mục hiện tại vào sys.path để chạy độc lập hay chạy từ gốc dự án đều nhận được config
CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

try:
    from .config import START_DATE, END_DATE, INDICATORS, BRONZE_DIR, VN_BLUECHIPS
    from .seed_macro_data import get_seed_macro_df
except (ImportError, ValueError):
    from config import START_DATE, END_DATE, INDICATORS, BRONZE_DIR, VN_BLUECHIPS
    from seed_macro_data import get_seed_macro_df


def fetch_vnstock_data(symbol="VNINDEX", start=None, end=None):
    """Tải dữ liệu lịch sử giá của một mã chứng khoán Việt Nam từ vnstock."""
    # Gán giá trị mặc định từ config nếu không truyền vào
    start = start or START_DATE
    end = end or END_DATE

    print(f"-> Dang tai du lieu {symbol} tu vnstock...")
    try:
        from vnstock.api.quote import Quote
        q = Quote(symbol=symbol, source="VCI")
        df = q.history(start=start, end=end)
        if df is not None and not df.empty:
            print(f"   [OK] Lay duoc {len(df)} dong cho {symbol}")
            return df
        else:
            print(f"   [Canh bao] Khong co du lieu cho {symbol}")
            return None
    except Exception as e:
        print(f"   [Loi] Khong tai duoc {symbol}: {e}")
        return None


def fetch_yfinance_data(symbol, start=None, end=None):
    """Tải dữ liệu lịch sử giá từ Yahoo Finance (yfinance) và chuẩn hóa cột nếu gặp MultiIndex."""
    # Gán giá trị mặc định từ config nếu không truyền vào
    start = start or START_DATE
    end = end or END_DATE

    print(f"-> Dang tai du lieu {symbol} tu Yahoo Finance...")
    try:
        df = yf.download(symbol, start=start, end=end, progress=False)
        if df is not None and not df.empty:
            # Xử lý trường hợp yfinance trả về MultiIndex ở cột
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
    """Tải dữ liệu kinh tế vĩ mô dạng CSV trực tiếp từ đường dẫn FRED."""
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


def run_ingestion():
    """
    Điều phối thu thập toàn bộ dữ liệu thô tầng Bronze cho 11 chỉ số và rổ 5 cổ phiếu Bluechips.
    Lưu kết quả ra các tệp CSV trong thư mục data/01_bronze và in bảng tổng hợp trạng thái.
    """
    print("=" * 60)
    print("BAT DAU CRAWL DU LIEU THO (BRONZE LAYER)")
    print(f"Thoi gian: {START_DATE} den {END_DATE}")
    print(f"Thu muc luu: {BRONZE_DIR}")
    print("=" * 60)

    summary = {}

    for key, info in INDICATORS.items():
        save_path = BRONZE_DIR / f"{key}_raw.csv"
        df = None

        if info["source"] == "vnstock":
            df = fetch_vnstock_data(info["symbol"])
        elif info["source"] == "yfinance":
            df = fetch_yfinance_data(info["symbol"])
        elif info["source"] == "fred_csv":
            df = fetch_fred_data(info["source_detail"])
        elif info["source"] in ["gso_imf", "sbv_imf"]:
            if save_path.exists():
                df = pd.read_csv(save_path)
                print(f"-> Su dung du lieu san co: {save_path.name}")
            else:
                df = get_seed_macro_df(key)
                if df is not None:
                    print(f"-> Tu dong khoi tao du lieu chuan {key} (GSO/SBV Benchmark): {len(df)} dong")

        if df is not None:
            df.to_csv(save_path, index=False)
            summary[key] = f"{len(df)} dong (da luu vao {save_path.name})"
        else:
            summary[key] = "That bai"

        time.sleep(0.3)

    # Thu thập rổ 5 cổ phiếu Bluechips đại diện ngành
    print("\n-> Dang kiem tra / tai ro 5 co phieu VN_BLUECHIPS...")
    for ticker in VN_BLUECHIPS:
        bc_save_path = BRONZE_DIR / f"BLUECHIP_{ticker}_raw.csv"
        df_bc = None
        if bc_save_path.exists():
            df_bc = pd.read_csv(bc_save_path)
            summary[f"BC_{ticker}"] = f"{len(df_bc)} dong (da luu vao {bc_save_path.name})"
        else:
            # Thử lấy từ yfinance
            df_bc = fetch_yfinance_data(f"{ticker}.VN")
            if df_bc is not None:
                df_bc.to_csv(bc_save_path, index=False)
                summary[f"BC_{ticker}"] = f"{len(df_bc)} dong (da luu vao {bc_save_path.name})"
            else:
                summary[f"BC_{ticker}"] = "That bai"

    print("\n" + "=" * 60)
    print("KET QUA TAI DU LIEU THO:")
    for k, v in summary.items():
        print(f" - {k:10}: {v}")
    print("=" * 60)
    print("Hoan thanh crawl tang Bronze!\n")


if __name__ == "__main__":
    run_ingestion()
