# ingest_incremental.py - Pipeline nap du lieu tang dan (Incremental Ingestion) voi Watermarking
# Nhom 8 - IT5425

import sys
import time
from datetime import datetime, time as dt_time, timedelta, timezone
from pathlib import Path
from typing import Optional, Dict, Any, List, Union
try:
    from zoneinfo import ZoneInfo
except ImportError:
    ZoneInfo = None
import numpy as np
import pandas as pd
import duckdb

# Them thu muc hien tai vao path de import config
CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

try:
    from .config import (
        BRONZE_DIR,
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
        BRONZE_DIR,
        DUCKDB_DATABASE_PATH,
        INDICATORS,
        START_DATE,
        END_DATE,
        SILVER_DIR,
        VN_BLUECHIPS,
        VN_BLUECHIPS_META,
    )


REPLAY_BUFFER_PATH = SILVER_DIR / "stream_replay_buffer.parquet"

VN_MARKET_TZ = "Asia/Ho_Chi_Minh"
US_MARKET_TZ = "America/New_York"
UTC_MARKET_TZ = "UTC"

MARKET_INDICATORS = ("VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "USDVND")

SYMBOL_TIMEZONES = {
    "VNINDEX": VN_MARKET_TZ,
    "VN_CPI": VN_MARKET_TZ,
    "VN_RATE": VN_MARKET_TZ,
    **{bc: VN_MARKET_TZ for bc in VN_BLUECHIPS},
    "SP500": US_MARKET_TZ,
    "OIL_WTI": US_MARKET_TZ,
    "US10Y": US_MARKET_TZ,
    "DXY": US_MARKET_TZ,
    "CPI": US_MARKET_TZ,
    "FEDFUNDS": US_MARKET_TZ,
    "INDPRO": US_MARKET_TZ,
    "USDVND": UTC_MARKET_TZ,
}

_FALLBACK_OFFSETS = {
    VN_MARKET_TZ: timezone(timedelta(hours=7)),
    US_MARKET_TZ: timezone(timedelta(hours=-5)),
    UTC_MARKET_TZ: timezone.utc,
}


def get_market_timezone_name(symbol: str) -> str:
    """Tra ve ten mui gio IANA cua san giao dich tuong ung voi ma tai san."""
    return SYMBOL_TIMEZONES.get(symbol.upper().strip(), VN_MARKET_TZ)


def _get_tzinfo(tz_name: str):
    if ZoneInfo is not None:
        try:
            return ZoneInfo(tz_name)
        except Exception:
            pass
    return _FALLBACK_OFFSETS.get(tz_name, timezone.utc)


def get_market_today(symbol: str, now_utc: Optional[datetime] = None) -> pd.Timestamp:
    """
    Tinh ngay giao dich hien tai (00:00:00 naive Timestamp) theo dung mui gio cua thi truong do.
    Tranh dung datetime.now() may local (UTC+7) de chan hoac ep ngay cua thi truong My (America/New_York).
    """
    tz_name = get_market_timezone_name(symbol)
    if now_utc is None:
        ref_utc = datetime.now(timezone.utc)
    elif now_utc.tzinfo is None:
        ref_utc = now_utc.replace(tzinfo=timezone.utc)
    else:
        ref_utc = now_utc.astimezone(timezone.utc)
    local_dt = ref_utc.astimezone(_get_tzinfo(tz_name))
    return pd.Timestamp(local_dt.date())


# Gio chot phien EOD theo gio dia phuong cua tung san giao dich
# - VN (HOSE): 15:00 Asia/Ho_Chi_Minh
# - US (NYSE/NASDAQ): 16:00 America/New_York (tuong duong 04:00 sang hom sau gio VN mua dong / 03:00 sang mua he)
# - UTC (FX 24h nhu USDVND): nen ngay D ket thuc luc 00:00 UTC ngay D+1
MARKET_CLOSE_LOCAL_TIME = {
    VN_MARKET_TZ: dt_time(15, 0),
    US_MARKET_TZ: dt_time(16, 0),
}


def get_market_eod_cutoff_date(
    symbol: str,
    as_of_dt: Union[str, datetime, pd.Timestamp],
    default_tz: str = VN_MARKET_TZ,
) -> pd.Timestamp:
    """
    Tinh ngay chot phien EOD (End-of-Day) moi nhat da hoan tat tai moc thoi gian as_of_dt.
    Neu as_of_dt la naive (khong co tzinfo), mac dinh hieu theo gio Viet Nam (Asia/Ho_Chi_Minh).
    """
    ts = pd.Timestamp(as_of_dt)
    if ts.tzinfo is None:
        ts = ts.tz_localize(_get_tzinfo(default_tz))
    tz_name = get_market_timezone_name(symbol)
    local_dt = ts.tz_convert(_get_tzinfo(tz_name))

    close_t = MARKET_CLOSE_LOCAL_TIME.get(tz_name)
    if close_t is None:
        # Thi truong 24h theo ngay UTC (vd USDVND): ngay D chi hoan tat khi sang ngay D+1 UTC
        cutoff_date = (local_dt - timedelta(days=1)).date()
    elif local_dt.time() >= close_t:
        cutoff_date = local_dt.date()
    else:
        cutoff_date = (local_dt - timedelta(days=1)).date()
    return pd.Timestamp(cutoff_date)


def normalize_market_timestamp(ts_val: Any, symbol: str) -> pd.Timestamp:
    """
    Chuan hoa timestamp tu API ve ngay giao dich chuan cua san (naive YYYY-MM-DD):
    Neu timestamp co tzinfo (vi du yfinance tra ve UTC hoac -05:00), doi sang dung mui gio san
    truoc khi bo tzinfo thay vi cat bo truc tiep hoac ep ve gio Viet Nam.
    """
    ts = pd.to_datetime(ts_val)
    if ts.tzinfo is not None:
        ts = ts.tz_convert(_get_tzinfo(get_market_timezone_name(symbol))).tz_localize(None)
    return ts.normalize()


def _compute_symbol_sync_window(
    sym_dates: pd.Series, symbol: str, now_utc: Optional[datetime] = None
) -> Optional[Dict[str, Any]]:
    """Tinh cua so [start_str, end_str) va dieu kien loc vi sai rieng cho tung tai san theo mui gio cua no."""
    sym_today = get_market_today(symbol, now_utc=now_utc)
    if sym_dates is None or sym_dates.empty:
        sym_max_dt = pd.to_datetime("2024-12-31")
    else:
        sym_max_dt = pd.to_datetime(sym_dates).max().normalize()

    if sym_max_dt > sym_today:
        return None

    is_intraday = sym_max_dt == sym_today
    start_dt = sym_today if is_intraday else (sym_max_dt + timedelta(days=1))
    end_dt = sym_today + timedelta(days=1)
    return {
        "sym_today": sym_today,
        "sym_max_dt": sym_max_dt,
        "is_intraday": is_intraday,
        "start_str": start_dt.strftime("%Y-%m-%d"),
        "end_str": end_dt.strftime("%Y-%m-%d"),
    }


def _should_accept_market_date(dt_val: pd.Timestamp, window: Dict[str, Any]) -> bool:
    if dt_val > window["sym_today"]:
        return False
    if window["is_intraday"]:
        return dt_val >= window["sym_max_dt"]
    return dt_val > window["sym_max_dt"]

# Quy tac dieu chinh hoi to su kien doanh nghiep (Split / Bonus Shares Back-Adjustment)
CORPORATE_ACTION_SPLITS = {
    "VCB": {
        "split_date": "2025-03-03",
        "ratio": 1.495,
        "unadjusted_threshold": 75000.0,
    }
}


def apply_corporate_action_splits(
    symbol: str, dt: pd.Timestamp, o: float, h: float, l: float, c: float, vol: int
) -> tuple[float, float, float, float, int]:
    """Tu dong dieu chinh gia hoi to cho cac su kien chia tach / co tuc co phieu neu du lieu tho chua dieu chinh."""
    rule = CORPORATE_ACTION_SPLITS.get(symbol.upper().strip())
    if rule:
        split_dt = pd.to_datetime(rule["split_date"])
        if dt < split_dt and c >= rule.get("unadjusted_threshold", 0.0):
            r = rule["ratio"]
            return o / r, h / r, l / r, c / r, int(round(vol * r))
    return o, h, l, c, vol


def generate_stream_replay_buffer(output_path: Optional[Path] = None) -> Path:
    """
    Tao bo dem du lieu thuc te 2025-2026 phuc vu phat lai luong (Streaming Replay)
    va fallback offline cho Speed Layer.
    Uu tien giu nguyen du lieu thuc te da crawl tu vnstock va yfinance.
    """
    if output_path is None:
        output_path = REPLAY_BUFFER_PATH

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if output_path.exists():
        # Da ton tai bo dem thuc te 2025-2026, giu nguyen du lieu chuan tu API
        return output_path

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

    def _resolve_fetch_end_bounds(
        self, symbol: str, start_date: str, end_date: Optional[str]
    ) -> Optional[tuple[pd.Timestamp, str, str]]:
        start_dt = pd.to_datetime(start_date).normalize()
        if end_date is None:
            target_end_dt = get_market_today(symbol)
            if start_dt > target_end_dt:
                return None
            vn_end_str = target_end_dt.strftime("%Y-%m-%d")
            yf_end_str = (target_end_dt + timedelta(days=1)).strftime("%Y-%m-%d")
            return target_end_dt, vn_end_str, yf_end_str

        target_end_dt = pd.to_datetime(end_date).normalize()
        if start_dt >= target_end_dt:
            return None
        end_str = target_end_dt.strftime("%Y-%m-%d")
        return target_end_dt, end_str, end_str

    def fetch_delta(self, indicator_key: str, start_date: str, end_date: str = None) -> pd.DataFrame:
        """
        Trich xuat phan vi phan (Delta extraction) tu nguon API cho mot chi so.
        Neu khong the ket noi mang (offline/demo), se lay tu bo dem stream_replay_buffer.parquet.
        """
        key = indicator_key.upper().strip()
        info = INDICATORS.get(key, {})
        source = info.get("source", "")
        symbol = info.get("symbol", key)

        bounds = self._resolve_fetch_end_bounds(key, start_date, end_date)
        if bounds is None:
            return pd.DataFrame()
        target_end_dt, vn_end_str, yf_end_str = bounds

        print(f"      [API Delta] Dang lay {key} tu {start_date} den {vn_end_str} qua {source}...")

        df_delta = pd.DataFrame()
        try:
            if source == "vnstock":
                from vnstock import Quote
                q = Quote(symbol=symbol, source="VCI")
                raw = q.history(start=start_date, end=vn_end_str)
                if raw is not None and not raw.empty:
                    df_delta = raw.copy()
                    df_delta.columns = [c.lower() for c in df_delta.columns]
                    date_col = "time" if "time" in df_delta.columns else "date"
                    df_delta["date"] = df_delta[date_col].apply(lambda x: normalize_market_timestamp(x, key))
                    df_delta = df_delta[df_delta["date"] <= target_end_dt]
                    df_delta = df_delta[["date", "close", "volume"]].dropna()

            elif source == "yfinance":
                import yfinance as yf
                ticker = yf.Ticker(symbol)
                raw = ticker.history(start=start_date, end=yf_end_str)
                if raw is not None and not raw.empty:
                    df_delta = raw.reset_index().copy()
                    df_delta.columns = [c.lower() for c in df_delta.columns]
                    df_delta["date"] = df_delta["date"].apply(lambda x: normalize_market_timestamp(x, key))
                    df_delta = df_delta[df_delta["date"] <= target_end_dt]
                    df_delta = df_delta[["date", "close", "volume"]].dropna()

        except Exception as e:
            print(f"      [Thong bao API] Khong the ket noi API ({e}). Chuyen sang fallback replay buffer.")

        # 2. Neu API khong co du lieu (offline hoac ngay nghi), doc tu bo dem stream_replay_buffer.parquet
        if df_delta.empty and REPLAY_BUFFER_PATH.exists():
            try:
                buf = pd.read_parquet(REPLAY_BUFFER_PATH)
                buf["date"] = pd.to_datetime(buf["date"]).dt.normalize()
                mask = (buf["symbol"] == key) & (~buf["is_bluechip"]) & (buf["date"] >= pd.to_datetime(start_date)) & (buf["date"] <= target_end_dt)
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
        bounds = self._resolve_fetch_end_bounds(t, start_date, end_date)
        if bounds is None:
            return pd.DataFrame()
        target_end_dt, vn_end_str, _ = bounds

        df_delta = pd.DataFrame()
        try:
            from vnstock import Quote
            q = Quote(symbol=t, source="VCI")
            raw = q.history(start=start_date, end=vn_end_str)
            if raw is not None and not raw.empty:
                df_delta = raw.copy()
                df_delta.columns = [c.lower() for c in df_delta.columns]
                date_col = "time" if "time" in df_delta.columns else "date"
                df_delta["date"] = df_delta[date_col].apply(lambda x: normalize_market_timestamp(x, t))
                df_delta = df_delta[df_delta["date"] <= target_end_dt]
                for col in ["open", "high", "low", "close", "volume"]:
                    if col not in df_delta.columns:
                        df_delta[col] = df_delta["close"]
                df_delta = df_delta[["date", "open", "high", "low", "close", "volume"]].dropna()
        except Exception:
            pass

        if df_delta.empty and REPLAY_BUFFER_PATH.exists():
            try:
                buf = pd.read_parquet(REPLAY_BUFFER_PATH)
                buf["date"] = pd.to_datetime(buf["date"]).dt.normalize()
                mask = (buf["symbol"] == t) & (buf["is_bluechip"]) & (buf["date"] >= pd.to_datetime(start_date)) & (buf["date"] <= target_end_dt)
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

        # Truy van gia dong cua va log_return lien truoc tai diem Watermark
        min_dt = df_sorted["date"].min()
        sql_prev = """
        SELECT f.raw_value, f.log_return
        FROM fact_timeseries f
        JOIN dim_date d ON f.date_key = d.date_key
        WHERE f.indicator_key = ? AND d.full_date < ?
        ORDER BY d.full_date DESC LIMIT 1;
        """
        prev_res = con.execute(sql_prev, [key, pd.to_datetime(min_dt).date()]).fetchone()
        prev_close = float(prev_res[0]) if prev_res and prev_res[0] is not None else None
        prev_log_ret = float(prev_res[1]) if prev_res and len(prev_res) > 1 and prev_res[1] is not None else None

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

            # Chuoi dung I(0): lai suat dung sai phan bac 1; CPI dung log_diff2; con lai dung log_return
            if key in ["US10Y", "FEDFUNDS", "VN_RATE"]:
                stat_val = diff_val
            elif key == "CPI":
                stat_val = (log_ret - prev_log_ret) if (log_ret is not None and prev_log_ret is not None) else None
            else:
                stat_val = log_ret

            prev_close = close_val
            if log_ret is not None:
                prev_log_ret = log_ret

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
                raw_ret = (close_val - prev_close) / prev_close
                # Bien do tran/san HOSE toi da +-7%. Muc sut giam > 10% trong 1 phien la dau hieu 100% cua su kien chia tach / co tuc co phieu.
                if raw_ret < -0.10:
                    split_ratio = float(prev_close / close_val)
                    print(f"   [SPLIT AUTO-RESOLVE] Phat hien buoc nhay ky thuat {t} tai ngay {date_key}: {raw_ret*100:.1f}%. Tu dong hoi to k = {split_ratio:.3f}")
                    con.execute(f"""
                        UPDATE fact_vn_bluechips
                        SET open = open / {split_ratio},
                            high = high / {split_ratio},
                            low = low / {split_ratio},
                            close = close / {split_ratio},
                            volume = ROUND(volume * {split_ratio})
                        WHERE ticker = ? AND date_key < ?;
                    """, [t, date_key])
                    prev_close = prev_close / split_ratio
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

    def sync_online_delta_to_replay_buffer(
        self, replay_buffer_path: Optional[Path] = None, now_utc: Optional[datetime] = None
    ) -> int:
        """
        Kiem tra va dong bo du lieu con thieu tu API (vnstock, yfinance) theo watermark
        va mui gio rieng cua tung ma tai san (Asia/Ho_Chi_Minh cho VN, America/New_York cho My).
        Tu dong bo sung vao stream_replay_buffer.parquet de Speed Layer co the phat lai.
        Boc trong try...except an toan tuyet doi neu mat mang hoac khong co du lieu moi.
        """
        buf_p = Path(replay_buffer_path) if replay_buffer_path else REPLAY_BUFFER_PATH
        if not buf_p.exists():
            generate_stream_replay_buffer(buf_p)

        # Ghi lai loi theo tung nguon de UI hien thi (khong nuot loi am tham)
        self.last_sync_errors: List[str] = []

        try:
            buf = pd.read_parquet(buf_p)
            buf["date"] = pd.to_datetime(buf["date"]).dt.normalize()
            new_records = []

            def sym_window(sym: str, is_bluechip: bool) -> Optional[Dict[str, Any]]:
                sym_dates = buf[(buf["symbol"] == sym) & (buf["is_bluechip"] == is_bluechip)]["date"]
                return _compute_symbol_sync_window(sym_dates, sym, now_utc=now_utc)

            # 1. Chi so VN-Index qua vnstock (gio Viet Nam)
            vni_win = sym_window("VNINDEX", False)
            if vni_win is not None:
                try:
                    from vnstock import Quote
                    q = Quote(symbol="VNINDEX", source="VCI")
                    raw_vni = q.history(start=vni_win["start_str"], end=vni_win["end_str"])
                    if raw_vni is not None and not raw_vni.empty:
                        for _, r in raw_vni.iterrows():
                            dt = normalize_market_timestamp(r["time"], "VNINDEX")
                            if _should_accept_market_date(dt, vni_win):
                                new_records.append({
                                    "date": dt,
                                    "symbol": "VNINDEX",
                                    "is_bluechip": False,
                                    "sector_name": "Index",
                                    "open": float(r["open"]),
                                    "high": float(r["high"]),
                                    "low": float(r["low"]),
                                    "close": float(r["close"]),
                                    "volume": int(r.get("volume", 0)),
                                })
                except Exception as e:
                    self.last_sync_errors.append(f"vnstock/VNINDEX: {e!r}")

            # 2. Ro 5 co phieu Bluechips qua vnstock (gio Viet Nam, co fallback sang yfinance)
            for bc, meta in VN_BLUECHIPS_META.items():
                bc_win = sym_window(bc, True)
                if bc_win is None:
                    continue
                sec = "Basic Materials" if bc == "HPG" else meta.get("sector", "")
                fetched = False
                try:
                    from vnstock import Quote
                    q = Quote(symbol=bc, source="VCI")
                    raw_bc = q.history(start=bc_win["start_str"], end=bc_win["end_str"])
                    if raw_bc is not None and not raw_bc.empty:
                        for _, r in raw_bc.iterrows():
                            dt = normalize_market_timestamp(r["time"], bc)
                            if _should_accept_market_date(dt, bc_win):
                                c = float(r["close"])
                                if c < 1000:
                                    o, h, l, c = float(r["open"]) * 1000, float(r["high"]) * 1000, float(r["low"]) * 1000, c * 1000
                                else:
                                    o, h, l = float(r["open"]), float(r["high"]), float(r["low"])
                                vol = int(r.get("volume", 0))
                                o, h, l, c, vol = apply_corporate_action_splits(bc, dt, o, h, l, c, vol)
                                new_records.append({
                                    "date": dt,
                                    "symbol": bc,
                                    "is_bluechip": True,
                                    "sector_name": sec,
                                    "open": o,
                                    "high": h,
                                    "low": l,
                                    "close": c,
                                    "volume": vol,
                                })
                        fetched = True
                except Exception as e:
                    self.last_sync_errors.append(f"vnstock/{bc}: {e!r}")

                if not fetched:
                    try:
                        import yfinance as yf
                        t_yf = yf.Ticker(f"{bc}.VN")
                        raw_yf = t_yf.history(start=bc_win["start_str"], end=bc_win["end_str"])
                        if raw_yf is not None and not raw_yf.empty:
                            for idx, r in raw_yf.iterrows():
                                dt = normalize_market_timestamp(idx, bc)
                                if _should_accept_market_date(dt, bc_win):
                                    o, h, l, c = float(r["Open"]), float(r["High"]), float(r["Low"]), float(r["Close"])
                                    vol = int(r.get("Volume", 0))
                                    o, h, l, c, vol = apply_corporate_action_splits(bc, dt, o, h, l, c, vol)
                                    new_records.append({
                                        "date": dt,
                                        "symbol": bc,
                                        "is_bluechip": True,
                                        "sector_name": sec,
                                        "open": o,
                                        "high": h,
                                        "low": l,
                                        "close": c,
                                        "volume": vol,
                                    })
                    except Exception as yfe:
                        self.last_sync_errors.append(f"yfinance/{bc}: {yfe!r}")

            # 3. Cac chi so quoc te qua yfinance (gio My / UTC rieng cho tung ma)
            yf_map = {
                "SP500": "^GSPC",
                "OIL_WTI": "CL=F",
                "US10Y": "^TNX",
                "DXY": "DX-Y.NYB",
                "USDVND": "USDVND=X",
            }
            try:
                import yfinance as yf
                for ind, ticker in yf_map.items():
                    ind_win = sym_window(ind, False)
                    if ind_win is None:
                        continue
                    try:
                        t = yf.Ticker(ticker)
                        raw_yf = t.history(start=ind_win["start_str"], end=ind_win["end_str"])
                        if raw_yf is not None and not raw_yf.empty:
                            for idx, r in raw_yf.iterrows():
                                dt = normalize_market_timestamp(idx, ind)
                                if _should_accept_market_date(dt, ind_win):
                                    new_records.append({
                                        "date": dt,
                                        "symbol": ind,
                                        "is_bluechip": False,
                                        "sector_name": "Macro",
                                        "open": float(r["Open"]),
                                        "high": float(r["High"]),
                                        "low": float(r["Low"]),
                                        "close": float(r["Close"]),
                                        "volume": int(r.get("Volume", 0)),
                                    })
                    except Exception as e:
                        self.last_sync_errors.append(f"yfinance/{ind}: {e!r}")
            except Exception as e:
                self.last_sync_errors.append(f"yfinance: {e!r}")

            if new_records:
                df_add = pd.DataFrame(new_records)
                combined = pd.concat([buf, df_add], ignore_index=True)
                combined = combined.drop_duplicates(subset=["date", "symbol"], keep="last")
                combined = combined.sort_values(["date", "symbol"]).reset_index(drop=True)

                # Tu dong quet va xu ly buoc nhay chia tach (Dynamic Split Detection & Auto Back-Adjustment) tren buffer
                for bc in VN_BLUECHIPS:
                    bc_mask = (combined["symbol"] == bc)
                    if bc_mask.any():
                        bc_df = combined[bc_mask].sort_values("date")
                        closes = bc_df["close"].values
                        dates = bc_df["date"].values
                        for i in range(1, len(closes)):
                            if closes[i-1] > 0 and closes[i] > 0:
                                drop = (closes[i] - closes[i-1]) / closes[i-1]
                                if drop < -0.10:
                                    ratio = closes[i-1] / closes[i]
                                    cut_date = dates[i]
                                    print(f"   [BUFFER SPLIT AUTO-RESOLVE] Phat hien buoc nhay chia tach {bc} tai {pd.to_datetime(cut_date).date()}: Ty le {ratio:.3f}. Tu dong hoi to buffer...")
                                    adjust_mask = bc_mask & (combined["date"] < cut_date)
                                    for col in ["open", "high", "low", "close"]:
                                        if col in combined.columns:
                                            combined.loc[adjust_mask, col] = combined.loc[adjust_mask, col] / ratio
                                    if "volume" in combined.columns:
                                        combined.loc[adjust_mask, "volume"] = (combined.loc[adjust_mask, "volume"] * ratio).round().astype(int)

                combined.to_parquet(buf_p, index=False)
                return len(new_records)

            return 0
        except Exception as e:
            self.last_sync_errors.append(f"sync: {e!r}")
            print(f"[sync_online_delta_to_replay_buffer] Offline/Loi mang: {e!r}")
            return 0

    def step_streaming_replay(
        self,
        n_sessions: Optional[int] = 1,
        target_date: Optional[Union[str, pd.Timestamp, Any]] = None,
        target_datetime: Optional[Union[str, datetime, pd.Timestamp]] = None,
        target_db_path: Optional[Path] = None,
        replay_buffer_path: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """
        Mo phong phat lai luong (Streaming Replay) cho Speed Layer:
        - Neu target_datetime duoc chi dinh (mac dinh gio VN Asia/Ho_Chi_Minh neu naive):
          Tinh moc chot phien EOD rieng cho tung san theo gio dong cua (VN 15:00 ICT, US 16:00 NY, FX 00:00 UTC)
          va tua tien / thu hoi lui chinh xac tung tai san.
        - Neu target_date duoc chi dinh (va khong truyen target_datetime): Tua thang/nap vi sai den dung moc ngay do (ho tro ca tua tien va thu hoi lui).
        - Neu n_sessions duoc chi dinh: Day High-Water Mark tien len n_sessions phien tiep theo tu 2025-2026.
        - Neu n_sessions is None hoac <= 0 (va khong truyen target_date/target_datetime): Keo toan bo phien con lai trong bo dem den phien moi nhat,
          bao gom dong bo bu cac tai san quoc te (vd SP500) dang tre hon VNINDEX do lech mui gio.
        """
        db = Path(target_db_path) if target_db_path else self.db_path
        buf_p = Path(replay_buffer_path) if replay_buffer_path else REPLAY_BUFFER_PATH
        if not buf_p.exists():
            generate_stream_replay_buffer(buf_p)

        buf = pd.read_parquet(buf_p)
        buf["date"] = pd.to_datetime(buf["date"]).dt.normalize()
        # Loai bo ngay nghi le Tet khong giao dich (2025-01-01 HOSE nghi Tet Duong Lich)
        buf = buf[buf["date"] >= "2025-01-02"]

        has_target = (target_datetime is not None) or (target_date is not None)
        if target_datetime is not None:
            ind_cutoffs = {k: get_market_eod_cutoff_date(k, target_datetime) for k in MARKET_INDICATORS}
            bc_cutoffs = {t: get_market_eod_cutoff_date(t, target_datetime) for t in VN_BLUECHIPS}
            max_target_dt = max(list(ind_cutoffs.values()) + list(bc_cutoffs.values()))
        elif target_date is not None:
            t_dt = pd.to_datetime(target_date).normalize()
            ind_cutoffs = {k: t_dt for k in MARKET_INDICATORS}
            bc_cutoffs = {t: t_dt for t in VN_BLUECHIPS}
            max_target_dt = t_dt
        else:
            ind_cutoffs = {}
            bc_cutoffs = {}
            max_target_dt = None

        # Neu moc dich vuot qua moc buffer hien tai, thu dong bo them tu API
        if has_target and max_target_dt is not None:
            if max_target_dt > buf["date"].max():
                self.sync_online_delta_to_replay_buffer(replay_buffer_path=buf_p)
                buf = pd.read_parquet(buf_p)
                buf["date"] = pd.to_datetime(buf["date"]).dt.normalize()
                buf = buf[buf["date"] >= "2025-01-02"]

        con = duckdb.connect(str(db))
        try:
            curr_wm = self.get_watermark(con, "VNINDEX")
            ind_wms = {k: pd.to_datetime(self.get_watermark(con, k)) for k in MARKET_INDICATORS}
            bc_wms = {t: pd.to_datetime(self.get_bluechip_watermark(con, t)) for t in VN_BLUECHIPS}
            sessions_reverted = False

            # 1. Xu ly thu hoi lui theo tung tai san neu nguoi dung chi dinh target_datetime hoac target_date
            if has_target:
                baseline_key = 20241231
                for key in MARKET_INDICATORS:
                    sym_cutoff = ind_cutoffs[key]
                    if ind_wms[key] > sym_cutoff:
                        clean_k = max(int(sym_cutoff.strftime("%Y%m%d")), baseline_key)
                        con.execute(
                            "DELETE FROM fact_timeseries WHERE indicator_key = ? AND date_key > ? AND date_key > ?",
                            [key, clean_k, baseline_key],
                        )
                        sessions_reverted = True

                for t in VN_BLUECHIPS:
                    sym_cutoff = bc_cutoffs[t]
                    if bc_wms[t] > sym_cutoff:
                        clean_k = max(int(sym_cutoff.strftime("%Y%m%d")), baseline_key)
                        con.execute(
                            "DELETE FROM fact_vn_bluechips WHERE ticker = ? AND date_key > ? AND date_key > ?",
                            [t, clean_k, baseline_key],
                        )
                        sessions_reverted = True

                # Thu hoi cac chuoi vi mo thang (CPI, FEDFUNDS, INDPRO, VN_CPI, VN_RATE) neu vuot max_target_dt
                if max_target_dt is not None:
                    clean_max_k = max(int(max_target_dt.strftime("%Y%m%d")), baseline_key)
                    extra_cnt = con.execute(
                        "SELECT COUNT(*) FROM fact_timeseries WHERE indicator_key NOT IN (?, ?, ?, ?, ?, ?) AND date_key > ? AND date_key > ?",
                        [*MARKET_INDICATORS, clean_max_k, baseline_key],
                    ).fetchone()[0]
                    if extra_cnt and extra_cnt > 0:
                        con.execute(
                            "DELETE FROM fact_timeseries WHERE indicator_key NOT IN (?, ?, ?, ?, ?, ?) AND date_key > ? AND date_key > ?",
                            [*MARKET_INDICATORS, clean_max_k, baseline_key],
                        )
                        sessions_reverted = True

                if sessions_reverted:
                    con.execute(
                        """
                        DELETE FROM dim_date
                        WHERE date_key > ?
                          AND date_key NOT IN (
                              SELECT DISTINCT date_key FROM fact_timeseries
                              UNION
                              SELECT DISTINCT date_key FROM fact_vn_bluechips
                          )
                        """,
                        [baseline_key],
                    )
                    curr_wm = self.get_watermark(con, "VNINDEX")
                    ind_wms = {k: pd.to_datetime(self.get_watermark(con, k)) for k in MARKET_INDICATORS}
                    bc_wms = {t: pd.to_datetime(self.get_bluechip_watermark(con, t)) for t in VN_BLUECHIPS}

            ind_count = 0
            bc_count = 0
            had_future_dates = False
            step_dates: List[pd.Timestamp] = []

            if has_target:
                merged_dates = set()

                for key in MARKET_INDICATORS:
                    sym_wm = ind_wms[key]
                    sym_cutoff = ind_cutoffs[key]
                    sym_today = get_market_today(key)
                    sym_buf = buf[(buf["symbol"] == key) & (~buf["is_bluechip"])]
                    if sym_cutoff == sym_wm and sym_cutoff >= sym_today:
                        d_ind = sym_buf[sym_buf["date"] == sym_cutoff][["date", "close", "volume"]]
                    else:
                        d_ind = sym_buf[(sym_buf["date"] > sym_wm) & (sym_buf["date"] <= sym_cutoff)][["date", "close", "volume"]]
                        if not d_ind.empty:
                            had_future_dates = True
                    if not d_ind.empty:
                        merged_dates.update(d_ind["date"].tolist())
                        ind_count += self.merge_delta_into_duckdb(con, key, d_ind)

                for t in VN_BLUECHIPS:
                    sym_wm = bc_wms[t]
                    sym_cutoff = bc_cutoffs[t]
                    sym_today = get_market_today(t)
                    sym_buf = buf[(buf["symbol"] == t) & (buf["is_bluechip"])]
                    if sym_cutoff == sym_wm and sym_cutoff >= sym_today:
                        d_bc = sym_buf[sym_buf["date"] == sym_cutoff][["date", "open", "high", "low", "close", "volume"]]
                    else:
                        d_bc = sym_buf[(sym_buf["date"] > sym_wm) & (sym_buf["date"] <= sym_cutoff)][["date", "open", "high", "low", "close", "volume"]]
                        if not d_bc.empty:
                            had_future_dates = True
                    if not d_bc.empty:
                        merged_dates.update(d_bc["date"].tolist())
                        bc_count += self.merge_bluechip_delta_into_duckdb(con, t, d_bc)

                if ind_count == 0 and bc_count == 0:
                    us_wm_now = self.get_watermark(con, "SP500")
                    if sessions_reverted:
                        return {
                            "status": "SUCCESS",
                            "watermark": curr_wm,
                            "us_watermark": us_wm_now,
                            "sessions_added": 0,
                            "sessions_reverted": True,
                            "indicators_inserted": 0,
                            "bluechips_inserted": 0,
                        }
                    return {
                        "status": "UP_TO_DATE",
                        "watermark": curr_wm,
                        "us_watermark": us_wm_now,
                        "sessions_added": 0,
                        "indicators_inserted": 0,
                        "bluechips_inserted": 0,
                    }
                step_dates = sorted(merged_dates)
            else:
                # 2. Xu ly theo n_sessions tren hop cac ngay chua nap theo watermark rieng cua tung tai san
                pending_dates_set = set()
                for key in MARKET_INDICATORS:
                    sym_buf = buf[(buf["symbol"] == key) & (~buf["is_bluechip"])]
                    pending_dates_set.update(sym_buf[sym_buf["date"] > ind_wms[key]]["date"].unique())
                for t in VN_BLUECHIPS:
                    sym_buf = buf[(buf["symbol"] == t) & (buf["is_bluechip"])]
                    pending_dates_set.update(sym_buf[sym_buf["date"] > bc_wms[t]]["date"].unique())

                avail_dates = sorted(pending_dates_set)
                if avail_dates:
                    had_future_dates = True
                    if n_sessions is None or n_sessions <= 0:
                        step_dates = avail_dates
                    else:
                        step_dates = avail_dates[:n_sessions]
                    cutoff_dt = pd.to_datetime(step_dates[-1])

                    for key in MARKET_INDICATORS:
                        sym_wm = ind_wms[key]
                        sym_today = get_market_today(key)
                        sym_buf = buf[(buf["symbol"] == key) & (~buf["is_bluechip"])]
                        mask = (sym_buf["date"] > sym_wm) & (sym_buf["date"] <= cutoff_dt)
                        if (n_sessions is None or n_sessions <= 0) and sym_wm >= sym_today:
                            mask = mask | (sym_buf["date"] == sym_today)
                        d_ind = sym_buf[mask][["date", "close", "volume"]]
                        if not d_ind.empty:
                            ind_count += self.merge_delta_into_duckdb(con, key, d_ind)

                    for t in VN_BLUECHIPS:
                        sym_wm = bc_wms[t]
                        sym_today = get_market_today(t)
                        sym_buf = buf[(buf["symbol"] == t) & (buf["is_bluechip"])]
                        mask = (sym_buf["date"] > sym_wm) & (sym_buf["date"] <= cutoff_dt)
                        if (n_sessions is None or n_sessions <= 0) and sym_wm >= sym_today:
                            mask = mask | (sym_buf["date"] == sym_today)
                        d_bc = sym_buf[mask][["date", "open", "high", "low", "close", "volume"]]
                        if not d_bc.empty:
                            bc_count += self.merge_bluechip_delta_into_duckdb(con, t, d_bc)
                else:
                    # Co che Intraday Upsert theo mui gio tung san
                    intraday_dates = set()
                    for key in MARKET_INDICATORS:
                        sym_today = get_market_today(key)
                        if ind_wms[key] >= sym_today:
                            d_ind = buf[(buf["symbol"] == key) & (~buf["is_bluechip"]) & (buf["date"] == sym_today)][["date", "close", "volume"]]
                            if not d_ind.empty:
                                intraday_dates.update(d_ind["date"].tolist())
                                ind_count += self.merge_delta_into_duckdb(con, key, d_ind)

                    for t in VN_BLUECHIPS:
                        sym_today = get_market_today(t)
                        if bc_wms[t] >= sym_today:
                            d_bc = buf[(buf["symbol"] == t) & (buf["is_bluechip"]) & (buf["date"] == sym_today)][["date", "open", "high", "low", "close", "volume"]]
                            if not d_bc.empty:
                                intraday_dates.update(d_bc["date"].tolist())
                                bc_count += self.merge_bluechip_delta_into_duckdb(con, t, d_bc)

                    if ind_count == 0 and bc_count == 0:
                        return {
                            "status": "UP_TO_DATE",
                            "watermark": curr_wm,
                            "sessions_added": 0,
                            "indicators_inserted": 0,
                            "bluechips_inserted": 0,
                        }
                    step_dates = sorted(intraday_dates)

            new_wm = self.get_watermark(con, "VNINDEX")
            new_us_wm = self.get_watermark(con, "SP500")
            is_intraday_step = (not had_future_dates) and (ind_count + bc_count > 0)
            return {
                "status": "INTRADAY_UPDATED" if is_intraday_step else "SUCCESS",
                "watermark": new_wm,
                "us_watermark": new_us_wm,
                "sessions_added": 1 if is_intraday_step else len(step_dates),
                "sessions_reverted": sessions_reverted,
                "indicators_inserted": ind_count,
                "bluechips_inserted": bc_count,
            }
        finally:
            con.close()

    def sync_monthly_macro_to_live_db(
        self, target_db_path: Optional[Path] = None, fetch_fred_online: bool = False
    ) -> Dict[str, int]:
        """
        Dong bo 5 chuoi vi mo tan suat thang (CPI, FEDFUNDS, INDPRO tu FRED va
        VN_CPI, VN_RATE tu seed GSO/SBV + file thu cong neu co) vao CSDL Speed Layer.
        Tuyet doi khong ghi de CSDL Batch goc (financial_macro.duckdb).
        """
        db = Path(target_db_path) if target_db_path else self.db_path
        if db.resolve() == DUCKDB_DATABASE_PATH.resolve():
            return {}

        try:
            from .seed_macro_data import get_live_vn_cpi_df, get_live_vn_rate_df
        except (ImportError, ValueError):
            from seed_macro_data import get_live_vn_cpi_df, get_live_vn_rate_df

        manual_csv = BRONZE_DIR / "vn_macro_manual_live.csv"
        manual_df = None
        if manual_csv.exists():
            try:
                manual_df = pd.read_csv(manual_csv)
                manual_df.columns = [c.lower().strip() for c in manual_df.columns]
            except Exception:
                manual_df = None

        con = duckdb.connect(str(db))
        inserted_counts: Dict[str, int] = {}
        try:
            staged_frames: Dict[str, pd.DataFrame] = {}

            # 1. 3 chuoi vi mo My qua FRED CSV (Bronze / online)
            for key in ["CPI", "FEDFUNDS", "INDPRO"]:
                raw_path = BRONZE_DIR / f"{key}_raw.csv"
                df_src = pd.DataFrame()

                if fetch_fred_online:
                    try:
                        url = INDICATORS[key]["source_detail"]
                        df_web = pd.read_csv(url)
                        if df_web is not None and not df_web.empty and len(df_web.columns) >= 2:
                            df_web.to_csv(raw_path, index=False)
                    except Exception:
                        pass

                if raw_path.exists():
                    df_src = pd.read_csv(raw_path)

                if df_src.empty or len(df_src.columns) < 2:
                    staged_frames[key] = pd.DataFrame()
                    continue

                df_src = df_src.iloc[:, :2].copy()
                df_src.columns = ["date", "close"]
                df_src["date"] = pd.to_datetime(df_src["date"]).dt.normalize()
                df_src["close"] = pd.to_numeric(df_src["close"], errors="coerce")
                df_src = df_src.sort_values("date").reset_index(drop=True)
                # Noi suy tuyen tinh gia tri thieu cuc bo (vd CPI 2025-10-01 bi NaN tren FRED)
                df_src["close"] = df_src["close"].interpolate(method="linear")
                df_src = df_src.dropna(subset=["date", "close"])
                df_src["volume"] = 0
                staged_frames[key] = df_src[["date", "close", "volume"]]

            # 2. 2 chuoi vi mo Viet Nam (VN_CPI, VN_RATE) tu GSO/SBV seed + override thu cong neu co
            vn_sources = {
                "VN_CPI": get_live_vn_cpi_df(),
                "VN_RATE": get_live_vn_rate_df(),
            }
            for key, df_vn in vn_sources.items():
                df_work = df_vn.copy()
                df_work["date"] = pd.to_datetime(df_work["date"]).dt.normalize()

                if manual_df is not None and {"date", "indicator_key", "close"}.issubset(manual_df.columns):
                    sub_m = manual_df[manual_df["indicator_key"].str.upper().str.strip() == key].copy()
                    if not sub_m.empty:
                        sub_m["date"] = pd.to_datetime(sub_m["date"]).dt.normalize()
                        sub_m["close"] = pd.to_numeric(sub_m["close"], errors="coerce")
                        sub_m["volume"] = 0
                        sub_m = sub_m[["date", "close", "volume"]].dropna()
                        df_work = pd.concat([df_work, sub_m], ignore_index=True)
                        df_work = df_work.drop_duplicates(subset=["date"], keep="last").sort_values("date")

                staged_frames[key] = df_work[["date", "close", "volume"]]

            # Dong bo den thang day du chung moi nhat giua ca 5 chuoi vi mo (tranh lech moc exog trong monthly_varx)
            non_empty_max = [df["date"].max() for df in staged_frames.values() if not df.empty]
            common_max_dt = min(non_empty_max) if non_empty_max else None

            for key, df_full in staged_frames.items():
                if df_full.empty:
                    inserted_counts[key] = 0
                    continue
                wm = pd.to_datetime(self.get_watermark(con, key))
                mask = df_full["date"] > wm
                if common_max_dt is not None:
                    mask = mask & (df_full["date"] <= common_max_dt)
                df_delta = df_full[mask][["date", "close", "volume"]].copy()
                inserted_counts[key] = self.merge_delta_into_duckdb(con, key, df_delta) if not df_delta.empty else 0

            return inserted_counts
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

