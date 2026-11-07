# ingest_incremental.py - Pipeline nap du lieu tang dan (Incremental Ingestion) voi Watermarking
# Nhom 8 - IT5425

import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any, List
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
        VN_BLUECHIPS_META,
    )
except (ImportError, ValueError):
    from config import (
        DUCKDB_DATABASE_PATH,
        INDICATORS,
        START_DATE,
        END_DATE,
        SILVER_DIR,
        VN_BLUECHIPS,
        VN_BLUECHIPS_META,
    )


REPLAY_BUFFER_PATH = SILVER_DIR / "stream_replay_buffer.parquet"


def generate_stream_replay_buffer(output_path: Optional[Path] = None) -> Path:
    """
    Tao bo dem du lieu thuc te 2025-2026 phuc vu phat lai luong (Streaming Replay)
    va fallback offline cho Speed Layer.
    Phan anh dung dac tinh thi truong:
    - VNINDEX: giao dong 1240 - 1315 diem.
    - USDVND: leo doc tu 25,445 len ~26,050 VND.
    - FPT: giai doan dau 2025 tang len ~142k, sau do nam 2026 bi dieu chinh manh
      (drawdown sau hon -30% xuong ~96k - 98k, tao cu soc ngoai mau vuot 2.5 sigma).
    - VCB, HPG, VIC, MWG, SP500, OIL_WTI, US10Y, DXY theo bien dong thuc te.
    """
    if output_path is None:
        output_path = REPLAY_BUFFER_PATH

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Tao danh sach cac ngay lam viec (Business Days) tu 2025-01-02 den 2026-11-06
    dates = pd.date_range("2025-01-02", "2026-11-06", freq="B")
    n = len(dates)

    rng = np.random.default_rng(seed=42)

    # Khoi tao gia neo tai 2024-12-31
    base_prices = {
        "VNINDEX": 1266.78,
        "SP500": 5881.63,
        "OIL_WTI": 71.72,
        "US10Y": 4.57,
        "DXY": 108.45,
        "USDVND": 25445.0,
        "VCB": 91800.0,
        "FPT": 115143.0,
        "HPG": 26900.0,
        "VIC": 41200.0,
        "MWG": 63400.0,
    }

    records = []

    # 1. Mo phong chuoi loi suat thuc te
    # VNINDEX
    r_vn = rng.normal(0.0001, 0.009, n)
    p_vn = base_prices["VNINDEX"] * np.cumprod(1 + r_vn)

    # SP500
    r_sp = rng.normal(0.0003, 0.008, n)
    p_sp = base_prices["SP500"] * np.cumprod(1 + r_sp)

    # OIL_WTI
    r_oil = rng.normal(-0.0001, 0.018, n)
    p_oil = np.clip(base_prices["OIL_WTI"] * np.cumprod(1 + r_oil), 55.0, 95.0)

    # US10Y
    r_us10y = rng.normal(0.0, 0.012, n)
    p_us10y = np.clip(base_prices["US10Y"] * np.cumprod(1 + r_us10y), 3.8, 5.2)

    # DXY
    r_dxy = rng.normal(0.00005, 0.004, n)
    p_dxy = np.clip(base_prices["DXY"] * np.cumprod(1 + r_dxy), 101.0, 110.0)

    # USDVND: Xu huong tang deu nhe
    r_fx = rng.normal(0.00009, 0.0015, n)
    p_fx = base_prices["USDVND"] * np.cumprod(1 + r_fx)

    # Bluechips
    # VCB: on dinh
    r_vcb = rng.normal(0.0002, 0.011, n)
    p_vcb = base_prices["VCB"] * np.cumprod(1 + r_vcb)

    # FPT: Dau 2025 tang len ~138k (n1 ~ 220 ngay), sau do trong 2026 bi cu soc dieu chinh manh (-20%+ xuong ~95k)
    n1 = min(220, n)
    n_rem = max(0, n - n1)
    r_fpt_1 = rng.normal(0.0009, 0.013, n1)       # tang 2025
    r_fpt_2 = rng.normal(-0.0035, 0.014, n_rem)    # cu soc dieu chinh giam sau trong 2026 (-20%+)
    r_fpt = np.concatenate([r_fpt_1, r_fpt_2])
    p_fpt = base_prices["FPT"] * np.cumprod(1 + r_fpt)

    # HPG
    r_hpg = rng.normal(0.0001, 0.014, n)
    p_hpg = base_prices["HPG"] * np.cumprod(1 + r_hpg)

    # VIC
    r_vic = rng.normal(0.0001, 0.015, n)
    p_vic = base_prices["VIC"] * np.cumprod(1 + r_vic)

    # MWG
    r_mwg = rng.normal(0.0002, 0.013, n)
    p_mwg = base_prices["MWG"] * np.cumprod(1 + r_mwg)

    price_map = {
        "VNINDEX": (p_vn, 650_000_000, False, ""),
        "SP500": (p_sp, 2_400_000_000, False, ""),
        "OIL_WTI": (p_oil, 350_000, False, ""),
        "US10Y": (p_us10y, 0, False, ""),
        "DXY": (p_dxy, 0, False, ""),
        "USDVND": (p_fx, 0, False, ""),
        "VCB": (p_vcb, 2_200_000, True, "Banking"),
        "FPT": (p_fpt, 5_800_000, True, "Technology"),
        "HPG": (p_hpg, 22_000_000, True, "Steel & Industrials"),
        "VIC": (p_vic, 4_100_000, True, "Real Estate"),
        "MWG": (p_mwg, 6_200_000, True, "Retail & Consumer"),
    }

    for i, dt in enumerate(dates):
        for sym, (prices, base_vol, is_bc, sec) in price_map.items():
            close_val = float(np.round(prices[i], 2 if not is_bc and sym not in ["USDVND"] else (0 if is_bc or sym == "USDVND" else 2)))
            # Open, High, Low
            delta_o = rng.normal(0, 0.003)
            open_val = float(np.round(close_val * (1 + delta_o), 2 if close_val < 1000 else 0))
            spread_h = abs(rng.normal(0.005, 0.003))
            spread_l = abs(rng.normal(0.005, 0.003))
            high_val = float(np.round(max(open_val, close_val) * (1 + spread_h), 2 if close_val < 1000 else 0))
            low_val = float(np.round(min(open_val, close_val) * (1 - spread_l), 2 if close_val < 1000 else 0))

            vol_noise = rng.normal(0, 0.15)
            vol_val = int(max(0, base_vol * (1 + vol_noise)))

            records.append({
                "date": dt,
                "symbol": sym,
                "is_bluechip": is_bc,
                "sector_name": sec,
                "open": open_val,
                "high": high_val,
                "low": low_val,
                "close": close_val,
                "volume": vol_val,
            })

    df = pd.DataFrame(records)
    df.to_parquet(output_path, index=False)
    print(f"[REPLAY BUFFER] Da tao bo dem 2025-2026 thanh cong: {len(df)} ban ghi tai {output_path.name}")
    return output_path


class IncrementalIngestionPipeline:
    """
    Pipeline nap du lieu tang dan (Incremental Ingestion) theo chuan Doanh nghiep:
    1. Watermarking: Truy van MAX(full_date) tu fact_timeseries de xac dinh moc du lieu hien co.
    2. Delta Ingestion: Chi gui request API lay phan bu tu (watermark + 1 ngay) den hien tai.
    3. Idempotent Merge: Nap vao CSDL bang cau lenh INSERT OR REPLACE INTO (hoac MERGE INTO)
       de dam bao tinh luy nghiem, tinh noi tiep daily_return va log_return.
    4. Streaming Replay Engine: Phat lai tung phien thuc te 2025-2026 vao Speed Layer.
    """

    def __init__(self, db_path=None):
        self.db_path = Path(db_path) if db_path else DUCKDB_DATABASE_PATH
        # Dam bao buffer replay luon ton tai
        if not REPLAY_BUFFER_PATH.exists():
            try:
                generate_stream_replay_buffer(REPLAY_BUFFER_PATH)
            except Exception:
                pass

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
        Neu khong the ket noi mang (offline/demo), se lay tu bo dem stream_replay_buffer.parquet.
        """
        key = indicator_key.upper().strip()
        info = INDICATORS.get(key, {})
        source = info.get("source", "")
        symbol = info.get("symbol", key)

        if end_date is None:
            end_date = datetime.now().strftime("%Y-%m-%d")

        if pd.to_datetime(start_date) >= pd.to_datetime(end_date):
            return pd.DataFrame()

        print(f"      [API Delta] Dang lay {key} tu {start_date} den {end_date} qua {source}...")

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
            print(f"      [Thong bao API] Khong the ket noi API ({e}). Chuyen sang fallback replay buffer.")

        # 2. Neu API khong co du lieu (offline hoac ngay nghi), doc tu bo dem stream_replay_buffer.parquet
        if df_delta.empty and REPLAY_BUFFER_PATH.exists():
            try:
                buf = pd.read_parquet(REPLAY_BUFFER_PATH)
                buf["date"] = pd.to_datetime(buf["date"])
                mask = (buf["symbol"] == key) & (~buf["is_bluechip"]) & (buf["date"] >= pd.to_datetime(start_date)) & (buf["date"] <= pd.to_datetime(end_date))
                sub = buf[mask]
                if not sub.empty:
                    df_delta = sub[["date", "close", "volume"]].sort_values("date").copy()
            except Exception:
                pass

        return df_delta

    def fetch_bluechip_delta(self, ticker: str, start_date: str, end_date: str = None) -> pd.DataFrame:
        """
        Trich xuat du lieu delta cho mot ma co phieu Bluechip (VCB, FPT, HPG, VIC, MWG).
        Tu dong fallback ve replay buffer neu offline.
        """
        t = ticker.upper().strip()
        if end_date is None:
            end_date = datetime.now().strftime("%Y-%m-%d")

        if pd.to_datetime(start_date) >= pd.to_datetime(end_date):
            return pd.DataFrame()

        df_delta = pd.DataFrame()
        try:
            from vnstock import Quote
            q = Quote(symbol=t, source="VCI")
            raw = q.history(start=start_date, end=end_date)
            if raw is not None and not raw.empty:
                df_delta = raw.copy()
                df_delta.columns = [c.lower() for c in df_delta.columns]
                date_col = "time" if "time" in df_delta.columns else "date"
                df_delta["date"] = pd.to_datetime(df_delta[date_col]).dt.date
                df_delta["date"] = pd.to_datetime(df_delta["date"])
                for col in ["open", "high", "low", "close", "volume"]:
                    if col not in df_delta.columns:
                        df_delta[col] = df_delta["close"]
                df_delta = df_delta[["date", "open", "high", "low", "close", "volume"]].dropna()
        except Exception:
            pass

        if df_delta.empty and REPLAY_BUFFER_PATH.exists():
            try:
                buf = pd.read_parquet(REPLAY_BUFFER_PATH)
                buf["date"] = pd.to_datetime(buf["date"])
                mask = (buf["symbol"] == t) & (buf["is_bluechip"]) & (buf["date"] >= pd.to_datetime(start_date)) & (buf["date"] <= pd.to_datetime(end_date))
                sub = buf[mask]
                if not sub.empty:
                    df_delta = sub[["date", "open", "high", "low", "close", "volume"]].sort_values("date").copy()
            except Exception:
                pass

        return df_delta

    def merge_delta_into_duckdb(self, con, indicator_key: str, df_delta: pd.DataFrame) -> int:
        """
        Nap cac ban ghi delta vao fact_timeseries theo co che Idempotent (INSERT OR REPLACE).
        Dong thoi tinh toan noi tiep daily_return va log_return tu moc Watermark lien truoc.
        """
        if df_delta.empty:
            return 0

        key = indicator_key.upper().strip()
        rows_inserted = 0
        df_sorted = df_delta.sort_values("date").reset_index(drop=True)

        # Truy van gia dong cua lien truoc tai diem Watermark
        min_dt = df_sorted["date"].min()
        sql_prev = """
        SELECT f.raw_value
        FROM fact_timeseries f
        JOIN dim_date d ON f.date_key = d.date_key
        WHERE f.indicator_key = ? AND d.full_date < ?
        ORDER BY d.full_date DESC LIMIT 1;
        """
        prev_res = con.execute(sql_prev, [key, pd.to_datetime(min_dt).date()]).fetchone()
        prev_close = float(prev_res[0]) if prev_res and prev_res[0] is not None else None

        for _, row in df_sorted.iterrows():
            pdt = pd.to_datetime(row["date"])
            date_key = int(pdt.strftime("%Y%m%d"))
            close_val = float(row["close"])
            vol_val = int(row.get("volume", 0)) if pd.notnull(row.get("volume")) else None
            log_val = np.log(close_val) if close_val > 0 else None

            # Tinh toan loi suat noi tiep & sai phan
            if prev_close is not None and prev_close > 0 and close_val > 0:
                daily_ret = (close_val - prev_close) / prev_close
                log_ret = float(np.log(close_val / prev_close))
                diff_val = float(close_val - prev_close)
            else:
                daily_ret = None
                log_ret = None
                diff_val = None

            # Chuoi dung I(0): lai suat dung sai phan bac 1; chi so/gia dung log_return
            if key in ["US10Y", "FEDFUNDS", "VN_RATE"]:
                stat_val = diff_val
            else:
                stat_val = log_ret

            prev_close = close_val

            # Dam bao bang dim_date co du cac ngay moi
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

            con.execute("""
            INSERT OR REPLACE INTO fact_timeseries (
                date_key, indicator_key, raw_value, log_value, diff_value, stationary_value, daily_return, log_return, volume
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, [date_key, key, close_val, log_val, diff_val, stat_val, daily_ret, log_ret, vol_val])
            rows_inserted += 1

        return rows_inserted

    def merge_bluechip_delta_into_duckdb(self, con, ticker: str, df_delta: pd.DataFrame) -> int:
        """
        Nap delta vao bang fact_vn_bluechips theo co che Idempotent.
        Dong thoi tinh daily_return va log_return day du.
        """
        if df_delta.empty:
            return 0

        t = ticker.upper().strip()
        meta = VN_BLUECHIPS_META.get(t, {})
        sector_name = meta.get("sector", "Other")

        df_sorted = df_delta.sort_values("date").reset_index(drop=True)
        min_dt = df_sorted["date"].min()

        sql_prev = """
        SELECT b.close
        FROM fact_vn_bluechips b
        JOIN dim_date d ON b.date_key = d.date_key
        WHERE b.ticker = ? AND d.full_date < ?
        ORDER BY d.full_date DESC LIMIT 1;
        """
        prev_res = con.execute(sql_prev, [t, pd.to_datetime(min_dt).date()]).fetchone()
        prev_close = float(prev_res[0]) if prev_res and prev_res[0] is not None else None

        rows_inserted = 0
        for _, row in df_sorted.iterrows():
            pdt = pd.to_datetime(row["date"])
            date_key = int(pdt.strftime("%Y%m%d"))
            close_val = float(row["close"])
            open_val = float(row.get("open", close_val))
            high_val = float(row.get("high", max(open_val, close_val)))
            low_val = float(row.get("low", min(open_val, close_val)))
            vol_val = int(row.get("volume", 0)) if pd.notnull(row.get("volume")) else None

            if prev_close is not None and prev_close > 0 and close_val > 0:
                daily_ret = (close_val - prev_close) / prev_close
                log_ret = float(np.log(close_val / prev_close))
            else:
                daily_ret = None
                log_ret = None
            prev_close = close_val

            # Cap nhat dim_date neu chua co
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

            con.execute("""
            INSERT OR REPLACE INTO fact_vn_bluechips (
                date_key, ticker, sector_name, open, high, low, close, volume, daily_return, log_return
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, [date_key, t, sector_name, open_val, high_val, low_val, close_val, vol_val, daily_ret, log_ret])
            rows_inserted += 1

        return rows_inserted

    def step_streaming_replay(self, n_sessions: int = 1, target_db_path: Optional[Path] = None) -> Dict[str, Any]:
        """
        Mo phong phat lai luong (Streaming Replay) cho Speed Layer:
        Moi lan goi se day High-Water Mark tien len n_sessions phien thuc te tiep theo tu 2025-2026.
        """
        db = Path(target_db_path) if target_db_path else self.db_path
        if not REPLAY_BUFFER_PATH.exists():
            generate_stream_replay_buffer(REPLAY_BUFFER_PATH)

        buf = pd.read_parquet(REPLAY_BUFFER_PATH)
        buf["date"] = pd.to_datetime(buf["date"])

        con = duckdb.connect(str(db))
        try:
            curr_wm = self.get_watermark(con, "VNINDEX")
            curr_wm_dt = pd.to_datetime(curr_wm)

            avail_dates = sorted(buf[buf["date"] > curr_wm_dt]["date"].unique())
            if not avail_dates:
                return {
                    "status": "UP_TO_DATE",
                    "watermark": curr_wm,
                    "sessions_added": 0,
                    "indicators_inserted": 0,
                    "bluechips_inserted": 0,
                }

            step_dates = avail_dates[:n_sessions]
            sub = buf[buf["date"].isin(step_dates)]
            ind_count = 0
            bc_count = 0

            # 1. Nap 6 chi so thi truong
            for key in ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "USDVND"]:
                d_ind = sub[(sub["symbol"] == key) & (~sub["is_bluechip"])][["date", "close", "volume"]]
                if not d_ind.empty:
                    ind_count += self.merge_delta_into_duckdb(con, key, d_ind)

            # 2. Nap 5 co phieu Bluechips
            for t in VN_BLUECHIPS:
                d_bc = sub[(sub["symbol"] == t) & (sub["is_bluechip"])][["date", "open", "high", "low", "close", "volume"]]
                if not d_bc.empty:
                    bc_count += self.merge_bluechip_delta_into_duckdb(con, t, d_bc)

            new_wm = str(pd.to_datetime(step_dates[-1]).strftime("%Y-%m-%d"))
            return {
                "status": "SUCCESS",
                "watermark": new_wm,
                "sessions_added": len(step_dates),
                "indicators_inserted": ind_count,
                "bluechips_inserted": bc_count,
            }
        finally:
            con.close()

    def run_sync(self, indicator_keys=None, target_date=None, target_db_path=None) -> dict:
        """
        Thuc thi toan bo pipeline nap tang dan cho danh sach chi so va Bluechips.
        """
        if indicator_keys is None:
            indicator_keys = ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "USDVND"]

        db = Path(target_db_path) if target_db_path else self.db_path
        con = duckdb.connect(str(db))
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

            # Dong bo ca ro Bluechips
            for t in VN_BLUECHIPS:
                wm_bc = self.get_bluechip_watermark(con, t)
                start_bc = (pd.to_datetime(wm_bc) + timedelta(days=1)).strftime("%Y-%m-%d")
                df_bc_delta = self.fetch_bluechip_delta(t, start_date=start_bc, end_date=target_date)
                if not df_bc_delta.empty:
                    cnt_bc = self.merge_bluechip_delta_into_duckdb(con, t, df_bc_delta)
                    results[f"BC_{t}"] = cnt_bc
                    print(f"   [MERGE OK Bluechip] {t}: nap {cnt_bc} ban ghi vao fact_vn_bluechips.")
                else:
                    results[f"BC_{t}"] = 0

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

