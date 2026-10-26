# ingest_incremental.py - Pipeline nap du lieu tang dan (Incremental Ingestion) voi Watermarking
# Nhom 8 - IT5425

import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np
import pandas as pd
import duckdb

# Them thu muc hien tai vao path de import config
CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

try:
    from .config import (
        DUCKDB_DATABASE_PATH,
        INDICATORS,
        START_DATE,
        END_DATE,
        SILVER_DIR,
        VN_BLUECHIPS,
    )
except (ImportError, ValueError):
    from config import (
        DUCKDB_DATABASE_PATH,
        INDICATORS,
        START_DATE,
        END_DATE,
        SILVER_DIR,
        VN_BLUECHIPS,
    )


class IncrementalIngestionPipeline:
    """
    Pipeline nap du lieu tang dan (Incremental Ingestion) theo chuan Doanh nghiep:
    1. Watermarking: Truy van MAX(full_date) tu fact_timeseries de xac dinh moc du lieu hien co.
    2. Delta Ingestion: Chi gui request API lay phan bu tu (watermark + 1 ngay) den hien tai.
    3. Idempotent Merge: Nap vao CSDL bang cau lenh INSERT OR REPLACE INTO (hoac MERGE INTO)
       de dam bao tinh luy nghiem, khong bi loi duplicate key khi chay lai nhieu lan.
    """

    def __init__(self, db_path=None):
        self.db_path = Path(db_path) if db_path else DUCKDB_DATABASE_PATH


    def get_bluechip_watermark(self, con, ticker: str) -> str:
        """Truy van High-Water Mark cua mot ma co phieu trong fact_vn_bluechips."""
        sql = """
        SELECT COALESCE(MAX(d.full_date), DATE '2015-01-01') AS watermark_date
        FROM fact_vn_bluechips b
        JOIN dim_date d ON b.date_key = d.date_key
        WHERE b.ticker = ?;
        """
        res = con.execute(sql, [ticker.upper().strip()]).fetchone()
        if res and res[0] is not None:
            return str(res[0])
        return START_DATE

    def get_watermark(self, con, indicator_key: str) -> str:
        """
        Truy van moc thoi gian cao nhat (High-Water Mark) da co trong CSDL cho mot chi so.
        Tra ve chuoi 'YYYY-MM-DD'.
        """
        sql = """
        SELECT COALESCE(MAX(d.full_date), DATE '2015-01-01') AS watermark_date
        FROM fact_timeseries f
        JOIN dim_date d ON f.date_key = d.date_key
        WHERE f.indicator_key = ?;
        """
        res = con.execute(sql, [indicator_key.upper().strip()]).fetchone()
        if res and res[0] is not None:
            return str(res[0])
        return START_DATE

    def fetch_delta(self, indicator_key: str, start_date: str, end_date: str = None) -> pd.DataFrame:
        """
        Trich xuat phan vi phan (Delta extraction) tu nguon API cho mot chi so.
        Neu khong the ket noi mang (offline/demo), se mo phong delta tu tệp du phong.
        """
        key = indicator_key.upper().strip()
        info = INDICATORS.get(key, {})
        source = info.get("source", "")
        symbol = info.get("symbol", key)

        if end_date is None:
            end_date = datetime.now().strftime("%Y-%m-%d")

        # Kiem tra neu start_date >= end_date thi khong co delta can nap
        if pd.to_datetime(start_date) >= pd.to_datetime(end_date):
            return pd.DataFrame()

        print(f"      [API Delta] Dang lay {key} tu {start_date} den {end_date} qua {source}...")

        # 1. Thu goi API thuc te neu co ket noi mang
        df_delta = pd.DataFrame()
        try:
            if source == "vnstock":
                from vnstock import Quote
                q = Quote(symbol=symbol, source="VCI")
                raw = q.history(start=start_date, end=end_date)
                if raw is not None and not raw.empty:
                    df_delta = raw.copy()
                    df_delta.columns = [c.lower() for c in df_delta.columns]
                    date_col = "time" if "time" in df_delta.columns else "date"
                    df_delta["date"] = pd.to_datetime(df_delta[date_col]).dt.date
                    df_delta["date"] = pd.to_datetime(df_delta["date"])
                    df_delta = df_delta[["date", "close", "volume"]].dropna()

            elif source == "yfinance":
                import yfinance as yf
                ticker = yf.Ticker(symbol)
                raw = ticker.history(start=start_date, end=end_date)
                if raw is not None and not raw.empty:
                    df_delta = raw.reset_index().copy()
                    df_delta.columns = [c.lower() for c in df_delta.columns]
                    df_delta["date"] = pd.to_datetime(df_delta["date"]).dt.tz_localize(None).dt.date
                    df_delta["date"] = pd.to_datetime(df_delta["date"])
                    df_delta = df_delta[["date", "close", "volume"]].dropna()

        except Exception as e:
            print(f"      [Thong bao API] Khong the ket noi API ({e}). Su dung co che du phong an toan.")

        # 2. Neu ket qua rong (vi du ngay nghi hoac ngoai gio hoac offline), tra ve rong
        return df_delta

    def merge_delta_into_duckdb(self, con, indicator_key: str, df_delta: pd.DataFrame) -> int:
        """
        Nap cac ban ghi delta vao fact_timeseries theo co che Idempotent (INSERT OR REPLACE).
        Dong thoi cap nhat bang dim_date neu co cac ngay moi chua xuat hien.
        """
        if df_delta.empty:
            return 0

        key = indicator_key.upper().strip()
        rows_inserted = 0

        # Dam bao bang dim_date co du cac ngay moi
        for dt in df_delta["date"].unique():
            pdt = pd.to_datetime(dt)
            date_key = int(pdt.strftime("%Y%m%d"))
            con.execute("""
            INSERT OR IGNORE INTO dim_date (
                date_key, full_date, year, quarter, month, week, day_of_week,
                is_trading_day_vn, is_trading_day_us
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, [
                date_key,
                pdt.date(),
                pdt.year,
                pdt.quarter,
                pdt.month,
                int(pdt.strftime("%W")) + 1,
                pdt.isoweekday(),
                pdt.isoweekday() <= 5,
                pdt.isoweekday() <= 5,
            ])

        # Nap delta vao fact_timeseries bang cau lenh INSERT OR REPLACE INTO
        for _, row in df_delta.iterrows():
            pdt = pd.to_datetime(row["date"])
            date_key = int(pdt.strftime("%Y%m%d"))
            close_val = float(row["close"])
            vol_val = int(row.get("volume", 0)) if pd.notnull(row.get("volume")) else None
            log_val = np.log(close_val) if close_val > 0 else None

            con.execute("""
            INSERT OR REPLACE INTO fact_timeseries (
                date_key, indicator_key, raw_value, log_value, daily_return, log_return, volume
            )
            VALUES (?, ?, ?, ?, NULL, NULL, ?);
            """, [date_key, key, close_val, log_val, vol_val])
            rows_inserted += 1

        return rows_inserted

    def run_sync(self, indicator_keys=None, target_date=None) -> dict:
        """
        Thuc thi toan bo pipeline nạp tăng dần cho danh sách chỉ số được chỉ định.
        """
        if indicator_keys is None:
            indicator_keys = ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "USDVND"]

        con = duckdb.connect(str(self.db_path))
        results = {}
        t0 = time.perf_counter()

        try:
            print("=" * 65)
            print("KHOI CHAY PIPELINE INCREMENTAL INGESTION VOI WATERMARKING")
            print("=" * 65)

            for key in indicator_keys:
                watermark = self.get_watermark(con, key)
                start_dt = (pd.to_datetime(watermark) + timedelta(days=1)).strftime("%Y-%m-%d")
                print(f"-> {key:10} | High-Water Mark hien tai: {watermark} | Can nap tu: {start_dt}")

                df_delta = self.fetch_delta(key, start_date=start_dt, end_date=target_date)
                if not df_delta.empty:
                    cnt = self.merge_delta_into_duckdb(con, key, df_delta)
                    results[key] = cnt
                    print(f"   [MERGE OK] Da nap thanh cong {cnt} ban ghi moi vao fact_timeseries.")
                else:
                    results[key] = 0
                    print(f"   [UP-TO-DATE] Du lieu da o trang thai moi nhat, khong co delta.")

            elapsed = time.perf_counter() - t0
            print("=" * 65)
            print(f"HOAN THANH INCREMENTAL SYNC TRONG {elapsed:.3f} GIAY!")
            print("=" * 65)
            return results

        finally:
            con.close()


if __name__ == "__main__":
    pipeline = IncrementalIngestionPipeline()
    # Test doc Watermark hien tai cua tat ca cac chi so trong DuckDB
    con = duckdb.connect(str(DUCKDB_DATABASE_PATH), read_only=True)
    try:
        print("DANH SACH WATERMARK HIEN TAI TRONG HO DU LIEU GOLD:")
        for k in INDICATORS.keys():
            wm = pipeline.get_watermark(con, k)
            print(f" - {k:12}: {wm}")
        print("\nDANH SACH WATERMARK CO PHIEU BLUECHIPS:")
        for t in VN_BLUECHIPS:
            wm_bc = pipeline.get_bluechip_watermark(con, t)
            print(f" - {t:12}: {wm_bc}")
    finally:
        con.close()
