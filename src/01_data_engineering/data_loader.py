# data_loader.py - lop tien ich SDK giup cac ban trong nhom lay du lieu de dang
# Nhom 8 - IT5425

import sys
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd

# Them thu muc hien tai vao path de import config
CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

try:
    from .config import (
        DUCKDB_DATABASE_PATH,
        SILVER_DIR,
        START_DATE,
        END_DATE,
        INDICATORS,
    )
except (ImportError, ValueError):
    from config import (
        DUCKDB_DATABASE_PATH,
        SILVER_DIR,
        START_DATE,
        END_DATE,
        INDICATORS,
    )


class DataLoader:
    """
    Class SDK cung cap giao dien truy van du lieu sach tu DuckDB Lakehouse va Silver Parquet.
    Cac ban trong nhom (P2 -> P8) chi can import DataLoader la lay duoc du lieu ngay.
    """

    def __init__(self, db_path=None, read_only=True):
        self.db_path = Path(db_path) if db_path else DUCKDB_DATABASE_PATH
        self.read_only = read_only
        self._con = None

        if not self.db_path.exists():
            print(f"[Canh bao] Chua thay file database tai: {self.db_path}")
            print("Hay chay script 'python src/01_data_engineering/build_lakehouse.py' truoc!")

    @property
    def connection(self):
        # Ket noi DuckDB theo che do read_only de nhieu tien trinh doc dong thoi khong bi lock
        if self._con is None:
            if self.db_path.exists():
                self._con = duckdb.connect(str(self.db_path), read_only=self.read_only)
            else:
                self._con = duckdb.connect()  # in-memory fallback
        return self._con

    def query(self, sql, params=None):
        """
        Chay cau lenh SQL truc tiep tren DuckDB va tra ve pandas DataFrame.
        Ho tro OLAP query sieu nhanh (group by, join, window functions).
        """
        con = self.connection
        if params:
            return con.execute(sql, params).df()
        return con.execute(sql).df()

    def query_arrow(self, sql, params=None):
        """
        Chay cau lenh SQL truc tiep tren DuckDB va tra ve pyarrow.Table.
        Tich hop giao thuc Apache Arrow C Data Interface cho phep Zero-copy IPC
        memory streaming, khong tieu ton them RAM khi truyen du lieu sang tien trinh khac.
        """
        con = self.connection
        rel = con.execute(sql, params) if params else con.execute(sql)
        reader = rel.arrow()
        return reader.read_all() if hasattr(reader, "read_all") else reader

    def get_indicator(self, indicator_key, start=None, end=None, include_ohlcv=True):
        """
        Lay chuoi thoi gian cua 1 chi so cu the.
        Neu la chi so thi truong (VNINDEX, SP500...) va include_ohlcv=True:
        se tra ve day du cac cot (open, high, low, close, volume, daily_return, log_return).
        """
        key = indicator_key.upper().strip()
        silver_file = SILVER_DIR / f"{key}_clean.parquet"

        # 1. Neu can OHLCV day du va co file Silver rieng
        if include_ohlcv and silver_file.exists():
            df = pd.read_parquet(silver_file)
            df["date"] = pd.to_datetime(df["date"])

            # Kiem tra xem DuckDB hien tai (vi du Speed Layer Live) co cac ngay moi hon Silver khong
            try:
                max_s = df["date"].max()
                sql_more = """
                SELECT
                    d.full_date AS date,
                    f.raw_value AS close,
                    f.log_value,
                    f.daily_return,
                    f.log_return,
                    f.volume
                FROM fact_timeseries f
                JOIN dim_date d ON f.date_key = d.date_key
                WHERE f.indicator_key = ? AND d.full_date > ?
                ORDER BY d.full_date ASC;
                """
                df_extra = self.query(sql_more, [key, max_s.date()])
                if not df_extra.empty:
                    df_extra["date"] = pd.to_datetime(df_extra["date"])
                    if "open" not in df_extra.columns or df_extra["open"].isna().all():
                        # Tai tao gia open tu close phien truoc
                        prev_closes = pd.concat([pd.Series([df["close"].iloc[-1]]), df_extra["close"].iloc[:-1]], ignore_index=True)
                        df_extra["open"] = prev_closes.values

                    if "high" not in df_extra.columns or df_extra["high"].isna().all():
                        spread = np.maximum(np.abs(df_extra["close"] - df_extra["open"]) * 0.35, df_extra["close"] * 0.004)
                        df_extra["high"] = np.maximum(df_extra["open"], df_extra["close"]) + spread
                        df_extra["low"] = np.maximum(0.01, np.minimum(df_extra["open"], df_extra["close"]) - spread)

                    if "volume" in df.columns and ("volume" not in df_extra.columns or df_extra["volume"].isna().all() or (df_extra["volume"] == 0).all()):
                        median_vol = df["volume"].median() if not df["volume"].isna().all() else 1000000.0
                        vol_mult = 1.0 + np.abs(df_extra["daily_return"].fillna(0)) * 5.0
                        df_extra["volume"] = (median_vol * vol_mult).round()

                    df = pd.concat([df, df_extra], ignore_index=True)
            except Exception:
                pass

            if start:
                df = df[df["date"] >= pd.to_datetime(start)]
            if end:
                df = df[df["date"] <= pd.to_datetime(end)]

            df.sort_values("date", inplace=True)
            return df.reset_index(drop=True)

        # 2. Neu lay tu bang fact_timeseries trong DuckDB
        sql = """
        SELECT
            d.full_date AS date,
            f.raw_value,
            f.log_value,
            f.daily_return,
            f.log_return,
            f.volume
        FROM fact_timeseries f
        JOIN dim_date d ON f.date_key = d.date_key
        WHERE f.indicator_key = ?
        """
        params = [key]

        if start:
            sql += " AND d.full_date >= ?"
            params.append(str(start))
        if end:
            sql += " AND d.full_date <= ?"
            params.append(str(end))

        sql += " ORDER BY d.full_date ASC;"

        df = self.query(sql, params)
        if not df.empty:
            df["date"] = pd.to_datetime(df["date"])
        return df

    def get_stationary_series(self, indicator_keys=None, start=None, end=None):
        """Get Part 3 series confirmed as I(0), in long format for downstream models.

        The method deliberately does not align daily and monthly observations;
        callers should model compatible frequencies separately.
        """
        output_exists = self.query(
            """
            SELECT COUNT(*) AS n
            FROM information_schema.tables
            WHERE table_schema = 'main'
              AND table_name = 'p3_stationarity_diagnostics';
            """
        ).iloc[0]["n"]
        if not output_exists:
            raise RuntimeError(
                "Part 3 outputs are not available yet. Run "
                "src/03_stationarity/run_pipeline.py first."
            )

        sql = """
        SELECT
            calendar.full_date AS date,
            fact.indicator_key,
            indicator.frequency,
            fact.stationary_value,
            diagnostics.transform_name
        FROM fact_timeseries AS fact
        JOIN dim_date AS calendar ON calendar.date_key = fact.date_key
        JOIN dim_indicator AS indicator ON indicator.indicator_key = fact.indicator_key
        JOIN p3_stationarity_diagnostics AS diagnostics
          ON diagnostics.indicator_key = fact.indicator_key
         AND diagnostics.selected_for_p5 = TRUE
         AND diagnostics.stationarity_status = 'stationary'
        WHERE fact.stationary_value IS NOT NULL
        """
        params = []
        if indicator_keys:
            keys = [str(key).upper().strip() for key in indicator_keys]
            placeholders = ", ".join("?" for _ in keys)
            sql += f" AND fact.indicator_key IN ({placeholders})"
            params.extend(keys)
        if start:
            sql += " AND calendar.full_date >= ?"
            params.append(str(start))
        if end:
            sql += " AND calendar.full_date <= ?"
            params.append(str(end))
        sql += " ORDER BY indicator.frequency, fact.indicator_key, calendar.full_date;"

        frame = self.query(sql, params)
        if not frame.empty:
            frame["date"] = pd.to_datetime(frame["date"])
        return frame

    def get_aligned_returns(self, indicator_keys=None, freq="D", start=None, end=None, only_vn_trading_days=False):
        """
        Lay ma tran log_return da dong bo lich (Calendar Alignment) giua cac thi truong.
        - freq='D': Du lieu hang ngay (Mon-Fri) da ffill khong ro ri thong tin.
        - freq='M': Du lieu hop nhat hang thang (kem bien vi mo) phuc vu mo hinh VAR o Phan 5.
        """
        freq_upper = freq.upper().strip()

        if freq_upper == "D":
            view_or_file = SILVER_DIR / "market_daily.parquet"
            if not view_or_file.exists():
                raise FileNotFoundError("Chua tim thay market_daily.parquet tai data/02_silver!")
            df = pd.read_parquet(view_or_file)
            df["date"] = pd.to_datetime(df["date"])

            # Kiem tra neu DuckDB co du lieu moi hon (Live/Speed Layer 2025-2026)
            try:
                max_s = df["date"].max()
                sql_more = """
                SELECT 
                    d.full_date AS date,
                    d.is_trading_day_vn,
                    d.is_trading_day_us,
                    MAX(CASE WHEN f.indicator_key = 'VNINDEX' THEN f.raw_value END) AS VNINDEX_close,
                    MAX(CASE WHEN f.indicator_key = 'VNINDEX' THEN f.log_return END) AS VNINDEX_log_return,
                    MAX(CASE WHEN f.indicator_key = 'SP500' THEN f.raw_value END) AS SP500_close,
                    MAX(CASE WHEN f.indicator_key = 'SP500' THEN f.log_return END) AS SP500_log_return,
                    MAX(CASE WHEN f.indicator_key = 'OIL_WTI' THEN f.raw_value END) AS OIL_WTI_close,
                    MAX(CASE WHEN f.indicator_key = 'OIL_WTI' THEN f.log_return END) AS OIL_WTI_log_return,
                    MAX(CASE WHEN f.indicator_key = 'US10Y' THEN f.raw_value END) AS US10Y_close,
                    MAX(CASE WHEN f.indicator_key = 'US10Y' THEN f.log_return END) AS US10Y_log_return,
                    MAX(CASE WHEN f.indicator_key = 'DXY' THEN f.raw_value END) AS DXY_close,
                    MAX(CASE WHEN f.indicator_key = 'DXY' THEN f.log_return END) AS DXY_log_return,
                    MAX(CASE WHEN f.indicator_key = 'USDVND' THEN f.raw_value END) AS USDVND_close,
                    MAX(CASE WHEN f.indicator_key = 'USDVND' THEN f.log_return END) AS USDVND_log_return
                FROM fact_timeseries f
                JOIN dim_date d ON f.date_key = d.date_key
                WHERE d.full_date > ?
                GROUP BY d.full_date, d.is_trading_day_vn, d.is_trading_day_us
                ORDER BY d.full_date ASC
                """
                df_extra = self.query(sql_more, [max_s.date() if hasattr(max_s, 'date') else str(max_s)[:10]])
                if not df_extra.empty:
                    df_extra["date"] = pd.to_datetime(df_extra["date"])
                    df = pd.concat([df, df_extra], ignore_index=True)
            except Exception:
                pass

            if only_vn_trading_days and "is_trading_day_vn" in df.columns:
                df = df[df["is_trading_day_vn"] == True]

            if start:
                df = df[df["date"] >= pd.to_datetime(start)]
            if end:
                df = df[df["date"] <= pd.to_datetime(end)]

            if indicator_keys:
                cols = ["date"]
                for k in indicator_keys:
                    k_upper = k.upper().strip()
                    ret_col = f"{k_upper}_log_return"
                    if ret_col in df.columns:
                        cols.append(ret_col)
                    elif f"{k_upper}_close" in df.columns:
                        cols.append(f"{k_upper}_close")
                df = df[[c for c in cols if c in df.columns]]

            return df.sort_values("date").reset_index(drop=True)

        elif freq_upper == "M":
            view_or_file = SILVER_DIR / "aligned_monthly.parquet"
            if not view_or_file.exists():
                raise FileNotFoundError("Chua tim thay aligned_monthly.parquet tai data/02_silver!")
            df = pd.read_parquet(view_or_file)
            df["date"] = pd.to_datetime(df["date"])

            if start:
                df = df[df["date"] >= pd.to_datetime(start)]
            if end:
                df = df[df["date"] <= pd.to_datetime(end)]

            if indicator_keys:
                cols = ["date"]
                for k in indicator_keys:
                    k_clean = k.strip()
                    # Tim cot phu hop (close, log_return hoac bien vi mo thuong)
                    candidates = [
                        f"{k_clean.upper()}_log_return",
                        f"{k_clean.upper()}_close",
                        k_clean.lower(),
                        f"{k_clean.lower()}_yoy",
                        f"{k_clean.lower()}_diff"
                    ]
                    for cand in candidates:
                        if cand in df.columns and cand not in cols:
                            cols.append(cand)
                df = df[[c for c in cols if c in df.columns]]

            return df.sort_values("date").reset_index(drop=True)

        else:
            raise ValueError(f"freq phai la 'D' (Daily) hoac 'M' (Monthly), nhan duoc: {freq}")

    def get_macro(self, start=None, end=None):
        """
        Lay bang so lieu vi mo hang thang (CPI, FEDFUNDS, INDPRO kem bien YoY, MoM).
        """
        macro_file = SILVER_DIR / "macro_monthly.parquet"
        if macro_file.exists():
            df = pd.read_parquet(macro_file)
        else:
            # Fallback truy van tu DuckDB view neu parquet chua san sang
            df = self.query("SELECT * FROM fact_timeseries WHERE indicator_key IN ('CPI', 'FEDFUNDS', 'INDPRO');")

        df["date"] = pd.to_datetime(df["date"])
        if start:
            df = df[df["date"] >= pd.to_datetime(start)]
        if end:
            df = df[df["date"] <= pd.to_datetime(end)]
        return df.sort_values("date").reset_index(drop=True)

    def get_events(self, start=None, end=None, category=None):
        """
        Lay danh sach cac moc su kien kinh te (cho Phan 3, 4 kiem dinh Chow test).
        """
        sql = "SELECT * FROM dim_events WHERE 1=1"
        params = []
        if start:
            sql += " AND event_date >= ?"
            params.append(str(start))
        if end:
            sql += " AND event_date <= ?"
            params.append(str(end))
        if category:
            sql += " AND category = ?"
            params.append(str(category))
        sql += " ORDER BY event_date ASC;"
        return self.query(sql, params)

    def get_summary(self):
        """
        Lay thong ke tong hop so dong, khoang thoi gian va gia tri trung binh cua cac chi so.
        """
        return self.query("SELECT * FROM v_indicator_summary;")

    def get_asof_aligned(self, start=None, end=None):
        """
        Lay du lieu can chinh da tan so qua toan tu ASOF JOIN trong DuckDB (chong Look-ahead bias).
        Ghep chuoi ngay thi truong voi cac dot cong bo vi mo (CPI, Fed Funds) gan nhat trong qua khu.
        """
        sql = "SELECT * FROM v_market_macro_asof WHERE 1=1"
        params = []
        if start:
            sql += " AND full_date >= ?"
            params.append(str(start))
        if end:
            sql += " AND full_date <= ?"
            params.append(str(end))
        sql += " ORDER BY full_date ASC;"
        df = self.query(sql, params)
        if not df.empty and "full_date" in df.columns:
            df["full_date"] = pd.to_datetime(df["full_date"])
        return df

    def get_technical_features(self, indicator_key="VNINDEX", start=None, end=None):
        """
        Lay cac dac trung ky thuat duoc tinh toan day xuong CSDL (Pushdown Window Functions):
        SMA-20, SMA-50, Bien dong truot 20 phien (annualized volatility), va cac do tre return.
        """
        sql = "SELECT * FROM v_technical_window_features WHERE 1=1"
        params = []
        if indicator_key:
            sql += " AND indicator_key = ?"
            params.append(indicator_key.upper().strip())
        if start:
            sql += " AND full_date >= ?"
            params.append(str(start))
        if end:
            sql += " AND full_date <= ?"
            params.append(str(end))
        sql += " ORDER BY full_date ASC;"
        df = self.query(sql, params)
        if not df.empty and "full_date" in df.columns:
            df["full_date"] = pd.to_datetime(df["full_date"])
        return df

    def get_decomposition_series(self, indicator_key="VNINDEX", start=None, end=None):
        """
        Lay chuoi phan ra Robust STL (Observed, Trend, Seasonal, Residual, Seasonally Adjusted)
        tu bang fact_decomposition (Phan 4).
        Phuc vu mo hinh VAR o Phan 5 va truc quan hoa tren Dashboard o Phan 8.
        """
        sql = """
        SELECT
            date_key AS date,
            indicator_key,
            frequency,
            period,
            method,
            robust,
            observed,
            trend_component,
            seasonal_component,
            residual_component,
            seasonally_adjusted,
            reconstruction_error
        FROM fact_decomposition
        WHERE 1=1
        """
        params = []
        if indicator_key:
            sql += " AND indicator_key = ?"
            params.append(indicator_key.upper().strip())
        if start:
            sql += " AND date_key >= ?"
            params.append(str(start))
        if end:
            sql += " AND date_key <= ?"
            params.append(str(end))
        sql += " ORDER BY date_key ASC;"
        df = self.query(sql, params)
        if not df.empty and "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"])
        return df

    def get_chow_test_results(self, indicator_key=None, event_key=None):
        """
        Lay ket qua kiem dinh diem gay cau truc Chow Test tu bang fact_chow_test (Phan 4).
        """
        sql = "SELECT * FROM fact_chow_test WHERE 1=1"
        params = []
        if indicator_key:
            sql += " AND indicator_key = ?"
            params.append(indicator_key.upper().strip())
        if event_key:
            sql += " AND event_key = ?"
            params.append(event_key.strip())
        sql += " ORDER BY event_date ASC, indicator_key ASC;"
        return self.query(sql, params)


    def get_bluechips(self, tickers=None, start=None, end=None):
        """
        Lay chuoi du lieu giao dich OHLCV va loi suat cua 5 ma co phieu Bluechips (VCB, FPT, HPG, VIC, MWG)
        tu bang fact_vn_bluechips. Phuc vu Phan 6 va Phan 8.
        """
        sql = """
        SELECT
            d.full_date AS date,
            b.ticker,
            b.sector_name,
            b.open,
            b.high,
            b.low,
            b.close,
            b.volume,
            b.daily_return,
            b.log_return
        FROM fact_vn_bluechips b
        JOIN dim_date d ON b.date_key = d.date_key
        WHERE 1=1
        """
        params = []
        if tickers:
            t_list = [t.upper().strip() for t in tickers]
            placeholders = ", ".join("?" for _ in t_list)
            sql += f" AND b.ticker IN ({placeholders})"
            params.extend(t_list)
        if start:
            sql += " AND d.full_date >= ?"
            params.append(str(start))
        if end:
            sql += " AND d.full_date <= ?"
            params.append(str(end))
        sql += " ORDER BY b.ticker ASC, d.full_date ASC;"
        df = self.query(sql, params if params else None)
        if not df.empty and "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"])
        return df

    def get_sector_relative_strength(self, tickers=None, start=None, end=None):
        """
        Lay chi so suc manh tuong doi Base 100 va loi suat vuot troi (Excess return vs VN-Index)
        cua 5 nganh Bluechips tu khung nhin v_sector_relative_strength.
        """
        sql = "SELECT * FROM v_sector_relative_strength WHERE 1=1"
        params = []
        if tickers:
            t_list = [t.upper().strip() for t in tickers]
            placeholders = ", ".join("?" for _ in t_list)
            sql += f" AND ticker IN ({placeholders})"
            params.extend(t_list)
        if start:
            sql += " AND full_date >= ?"
            params.append(str(start))
        if end:
            sql += " AND full_date <= ?"
            params.append(str(end))
        sql += " ORDER BY ticker ASC, full_date ASC;"
        df = self.query(sql, params if params else None)
        if not df.empty and "full_date" in df.columns:
            df["full_date"] = pd.to_datetime(df["full_date"])
        return df

    def close(self):
        """Dong ket noi DuckDB."""
        if self._con:
            self._con.close()
            self._con = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


# Chay thu nghiem cac tinh nang cua DataLoader
if __name__ == "__main__":
    print("=" * 65)
    print("KIEM TRA CAC HAM CUA DataLoader (SDK DUNG CHUNG CHO NHOM)")
    print("=" * 65)

    loader = DataLoader()

    # 1. Test lay du lieu VN-INDEX kem OHLCV cho Phan 6 (EDA)
    print("\n[1] Test get_indicator('VNINDEX', start='2020-01-01', end='2024-12-31'):")
    df_vn = loader.get_indicator("VNINDEX", start="2020-01-01", end="2024-12-31")
    print(f"   -> Lay duoc {len(df_vn)} dong, cac cot: {list(df_vn.columns)}")
    print(df_vn.head(2))

    # 2. Test lay ma tran log_return da dong bo theo ngay cho Phan 5 (VAR)
    print("\n[2] Test get_aligned_returns(['VNINDEX', 'SP500', 'OIL_WTI'], freq='D'):")
    df_aligned_d = loader.get_aligned_returns(["VNINDEX", "SP500", "OIL_WTI"], freq="D")
    print(f"   -> Lay duoc {len(df_aligned_d)} ngay giao dich dong bo:")
    print(df_aligned_d.head(2))

    # 3. Test lay du lieu hop nhat thang (kem vi mo) cho mo hinh VAR
    print("\n[3] Test get_aligned_returns(freq='M'):")
    df_aligned_m = loader.get_aligned_returns(freq="M")
    print(f"   -> Lay duoc {len(df_aligned_m)} thang, {len(df_aligned_m.columns)} bien:")
    print(df_aligned_m[["date", "VNINDEX_close", "SP500_close", "cpi", "fedfunds"]].head(2))

    # 4. Test lay su kien kinh te (dim_events) cho Phan 3 Chow test
    print("\n[4] Test get_events():")
    df_events = loader.get_events()
    print(df_events[["event_key", "event_date", "event_name", "impact_level"]])

    # 5. Test chay cau lenh SQL OLAP truc tiep
    print("\n[5] Test query() SQL OLAP truc tiep:")
    sql = """
        SELECT
            d.year,
            ROUND(AVG(f.raw_value), 2) AS gia_dau_trung_binh,
            ROUND(MIN(f.raw_value), 2) AS gia_dau_thap_nhat,
            ROUND(MAX(f.raw_value), 2) AS gia_dau_cao_nhat
        FROM fact_timeseries f
        JOIN dim_date d ON f.date_key = d.date_key
        WHERE f.indicator_key = 'OIL_WTI'
        GROUP BY d.year
        ORDER BY d.year;
    """
    df_custom = loader.query(sql)
    print(df_custom.to_string(index=False))

    loader.close()
    print("\n" + "=" * 65)
    print("TAT CA CAC TINH NANG CUA DataLoader DEU HOAT DONG CHUAN XAC!")
    print("=" * 65)
