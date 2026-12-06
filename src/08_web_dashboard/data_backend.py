# ==============================================================================
# TỆP: src/08_web_dashboard/data_backend.py
# PHÂN HỆ: Phần 8 — Kiến trúc Web Dashboard Tập trung
# PHỤ TRÁCH: Nguyễn Hữu Dũng (20235052) | Tích hợp Lambda: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Backend DuckDB read-only, Caching theo db_mtime, KPI Pushdown và Model Drift (MAD + KS-test).
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P8-RESET-SANDBOX] Khôi phục Live Sandbox về mốc bất biến 2024 bằng bản gốc Gold
#   - [P8-DRIFT-MAD-KS] Phát hiện Model Drift 2 lớp (Z-MAD > 2.5 & KS-test trượt theo batch_wm)
#   - [P8-KPI-SQL] Truy vấn SQL Pushdown cho 4 thẻ Executive KPI Header
#   - [P8-INTEGRITY-SQL] Đếm khóa mồ côi & ngoại lai thật cho Tab 5 (không gõ cứng)
#   - [P8-CACHE-MTIME] @st.cache_data khóa theo (db_path, mtime) — tự làm mới khi DB đổi
# ==============================================================================
# data_backend.py - Tầng truy xuất dữ liệu tập trung, tối ưu Caching đa tầng và SQL Pushdown DuckDB
# Phần 8: Kiến trúc Web Dashboard Tập trung, Tối ưu Caching & Kể chuyện Dữ liệu (Data Storytelling)
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa

import json
import shutil
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Union
import duckdb
import pandas as pd
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "03_gold"
DOCS_DIR = PROJECT_ROOT / "deliverables" / "docs" / "02_p02"

# Hỗ trợ import Streamlit nếu môi trường đã cài đặt
try:
    import streamlit as st
    HAS_STREAMLIT = True
except ImportError:
    HAS_STREAMLIT = False


def _get_connection(db_path: Path) -> duckdb.DuckDBPyConnection:
    """Khởi tạo kết nối DuckDB an toàn read_only=True với cơ chế thử lại và giải phóng bộ nhớ tự động."""
    if not db_path.exists():
        raise FileNotFoundError(f"CSDL DuckDB Gold khong ton tai tai: {db_path}")
    try:
        return duckdb.connect(str(db_path), read_only=True)
    except duckdb.ConnectionException:
        import gc
        gc.collect()
        return duckdb.connect(str(db_path), read_only=True)


class DashboardBackend:
    """
    Lớp Backend quản trị truy vấn dữ liệu và Caching đa tầng cho Web Dashboard.
    - @st.cache_resource: Duy trì kết nối DuckDB dùng chung giữa các phiên làm việc.
    - @st.cache_data & SQL Pushdown: Đẩy phép tính tổng hợp xuống engine vector hóa của DuckDB.
    - Dual-Timeline Isolation: Tách biệt tệp bất biến 2015–2024 (Batch) với bản sao thời gian thực (Live DB).
    """

    BASELINE_DB_PATH = DATA_DIR / "financial_macro.duckdb"
    LIVE_DB_PATH = DATA_DIR / "financial_macro_live.duckdb"

    @classmethod
    def ensure_live_db_clone(cls) -> Path:
        """Đảm bảo bản sao CSDL cho Speed Layer luôn tồn tại mà không ảnh hưởng đến CSDL gốc."""
        if not cls.LIVE_DB_PATH.exists() and cls.BASELINE_DB_PATH.exists():
            shutil.copy2(str(cls.BASELINE_DB_PATH), str(cls.LIVE_DB_PATH))
            print(f"[DUAL-DB] Da khoi tao ban sao live database: {cls.LIVE_DB_PATH.name}")
        return cls.LIVE_DB_PATH

    @classmethod
    # [P8-RESET-SANDBOX] Khôi phục Live Sandbox về mốc bất biến 2024 bằng bản gốc Gold
    def reset_live_db_to_baseline(cls) -> Path:
        """Khôi phục CSDL Live Sandbox về nguyên trạng mốc Batch 2015–2024."""
        if cls.BASELINE_DB_PATH.exists():
            shutil.copy2(str(cls.BASELINE_DB_PATH), str(cls.LIVE_DB_PATH))
            print(f"[DUAL-DB] Da khoi phuc Live DB ve Baseline 2015-2024.")
        return cls.LIVE_DB_PATH

    def __init__(self, db_path: Optional[Union[str, Path]] = None, live_mode: bool = False):
        """Khởi tạo đối tượng Backend gắn với tệp DuckDB (Batch hoặc Live) và bộ đệm KPI."""
        self.live_mode = live_mode
        if db_path is not None:
            self.db_path = Path(db_path)
        elif live_mode:
            self.db_path = self.ensure_live_db_clone()
        else:
            self.db_path = self.BASELINE_DB_PATH

        self.report_path = DOCS_DIR / "data_health_report.json"
        self.last_drift_error: Optional[str] = None
        self._kpi_cache: Optional[Dict[str, Any]] = None
        self._kpi_cache_mtime: float = 0.0
        self._kpi_cache_db: str = ""

    def clear_cache(self) -> None:
        """Xóa bộ đệm Cache KPI trên RAM để bắt buộc tính toán lại từ CSDL."""
        self._kpi_cache = None
        self._kpi_cache_mtime = 0.0
        self._kpi_cache_db = ""

    def get_connection(self) -> duckdb.DuckDBPyConnection:
        """Lấy kết nối chỉ đọc tới cơ sở dữ liệu DuckDB hiện hành."""
        return _get_connection(self.db_path)

    def get_dataset_date_bounds(self) -> Tuple[pd.Timestamp, pd.Timestamp]:
        """Truy vấn ngày bắt đầu và ngày kết thúc của toàn bộ tập dữ liệu chuỗi thời gian."""
        con = self.get_connection()
        try:
            query = """
                SELECT 
                    MIN(full_date) AS min_date,
                    MAX(full_date) AS max_date
                FROM dim_date
            """
            df = con.execute(query).df()
            if not df.empty and pd.notna(df["min_date"].iloc[0]) and pd.notna(df["max_date"].iloc[0]):
                min_d = pd.to_datetime(df["min_date"].iloc[0])
                max_d = pd.to_datetime(df["max_date"].iloc[0])
                return min_d, max_d
            return pd.Timestamp("2015-01-01"), pd.Timestamp("2024-12-31")
        finally:
            con.close()

    def get_lambda_status_summary(self) -> Dict[str, Any]:
        """Truy vấn mốc Watermark và số bản ghi vi sai giữa Batch Layer và Speed Layer."""
        con = self.get_connection()
        try:
            bw_res = con.execute("SELECT COALESCE(MAX(origin_date), DATE '2024-12-30') FROM fact_var_forecast").fetchone()
            batch_wm = str(bw_res[0]) if bw_res and bw_res[0] is not None else "2024-12-30"

            sw_res = con.execute("""
                SELECT COALESCE(MAX(d.full_date), DATE '2024-12-31') 
                FROM fact_timeseries f JOIN dim_date d ON f.date_key = d.date_key
                WHERE f.indicator_key = 'VNINDEX'
            """).fetchone()
            speed_wm = str(sw_res[0]) if sw_res and sw_res[0] is not None else "2024-12-31"

            us_res = con.execute("""
                SELECT COALESCE(MAX(d.full_date), DATE '2024-12-31')
                FROM fact_timeseries f JOIN dim_date d ON f.date_key = d.date_key
                WHERE f.indicator_key = 'SP500'
            """).fetchone()
            us_wm = str(us_res[0]) if us_res and us_res[0] is not None else "2024-12-31"

            delta_cnt = con.execute("""
                SELECT COUNT(DISTINCT d.full_date)
                FROM fact_timeseries f JOIN dim_date d ON f.date_key = d.date_key
                WHERE f.indicator_key = 'VNINDEX' AND d.full_date > ?
            """, [batch_wm]).fetchone()[0]

            total_delta_records = con.execute("""
                SELECT COUNT(*)
                FROM fact_timeseries f JOIN dim_date d ON f.date_key = d.date_key
                WHERE d.full_date > ?
            """, [batch_wm]).fetchone()[0]

            return {
                "batch_watermark": batch_wm,
                "speed_watermark": speed_wm,
                "vn_watermark": speed_wm,
                "us_watermark": us_wm,
                "pending_delta_sessions": int(delta_cnt),
                "total_delta_records": int(total_delta_records),
                "is_live": self.live_mode or (self.db_path.name == "financial_macro_live.duckdb"),
                "db_path": str(self.db_path),
            }
        finally:
            con.close()

    @staticmethod
    def _calc_robust_mad_z(baseline_vals: pd.Series, current_val: float) -> float:
        """Tính chỉ số Z chuẩn hóa bền vững theo Trung vị và MAD (1.4826 × MAD) trên tập Baseline."""
        clean = pd.to_numeric(baseline_vals, errors="coerce").dropna()
        if len(clean) < 30:
            return 0.0
        med = float(clean.median())
        mad = float((clean - med).abs().median()) * 1.4826
        scale = max(mad, 1e-6)
        return (float(current_val) - med) / scale

    @staticmethod
    def _calc_ks_drift(baseline_1d: pd.Series, live_1d: pd.Series) -> Tuple[Optional[float], Optional[float]]:
        """Chạy kiểm định KS-test (Kolmogorov-Smirnov) hai mẫu khi luồng Live tích lũy đủ >= 60 phiên."""
        b = pd.to_numeric(baseline_1d, errors="coerce").dropna()
        l = pd.to_numeric(live_1d, errors="coerce").dropna()
        if len(b) < 30 or len(l) < 60:
            return None, None
        from scipy.stats import ks_2samp
        stat, pval = ks_2samp(b.to_numpy(), l.to_numpy())
        return float(stat), float(pval)

    # [P8-DRIFT-MAD-KS] Phát hiện Model Drift 2 lớp (Z-MAD > 2.5 & KS-test trượt theo batch_wm)
    def compute_speed_layer_drift(self) -> List[Dict[str, Any]]:
        """Phát hiện Model Drift theo ngưỡng chuẩn hóa MAD (>2.5× MAD riêng từng mã) và KS-test (>=60 phiên)."""
        con = self.get_connection()
        alerts: List[Dict[str, Any]] = []
        self.last_drift_error = None
        try:
            # Kiểm tra trạng thái Batch Retrain (mô hình đã hấp thụ các phiên mới nhất chưa)
            bw_res = con.execute("SELECT COALESCE(MAX(origin_date), DATE '2024-12-30') FROM fact_var_forecast").fetchone()
            batch_wm = str(bw_res[0]) if bw_res and bw_res[0] is not None else "2024-12-30"

            sw_res = con.execute("""
                SELECT COALESCE(MAX(d.full_date), DATE '2024-12-31') 
                FROM fact_timeseries f JOIN dim_date d ON f.date_key = d.date_key
                WHERE f.indicator_key = 'VNINDEX'
            """).fetchone()
            speed_wm = str(sw_res[0]) if sw_res and sw_res[0] is not None else "2024-12-31"

            delta_cnt = con.execute("""
                SELECT COUNT(DISTINCT d.full_date)
                FROM fact_timeseries f JOIN dim_date d ON f.date_key = d.date_key
                WHERE f.indicator_key = 'VNINDEX' AND d.full_date > ?
            """, [batch_wm]).fetchone()[0]

            is_retrained = (delta_cnt == 0 and speed_wm > "2024-12-31")

            batch_cutoff = pd.Timestamp(batch_wm)

            def _evaluate_series(symbol: str, df_sym: pd.DataFrame, is_bluechip: bool) -> Optional[Dict[str, Any]]:
                """Đánh giá sai lệch MAD và kiểm định KS-test cho một chuỗi giá so với tập Baseline."""
                df_sym = df_sym.sort_values("full_date").reset_index(drop=True)
                if len(df_sym) < 95:
                    return None
                close = df_sym["val"].astype(float)
                ret_1d = close.pct_change() * 100.0
                ret_30d = close.pct_change(29) * 100.0
                roll_max_90 = close.rolling(90, min_periods=90).max()
                dd_90d = ((close - roll_max_90) / roll_max_90.replace(0.0, np.nan)) * 100.0

                base_mask = df_sym["full_date"] <= batch_cutoff
                live_mask = df_sym["full_date"] > batch_cutoff
                live_sessions = int(live_mask.sum())
                if live_sessions == 0:
                    return None

                latest_price = float(close.iloc[-1])
                latest_ret30 = float(ret_30d.iloc[-1]) if pd.notnull(ret_30d.iloc[-1]) else 0.0
                latest_dd90 = float(dd_90d.iloc[-1]) if pd.notnull(dd_90d.iloc[-1]) else 0.0

                mad_z_ret = self._calc_robust_mad_z(ret_30d[base_mask], latest_ret30)
                mad_z_dd = self._calc_robust_mad_z(dd_90d[base_mask], latest_dd90)
                mad_z = mad_z_dd if abs(mad_z_dd) > abs(mad_z_ret) else mad_z_ret

                ks_stat, ks_pval = self._calc_ks_drift(ret_1d[base_mask], ret_1d[live_mask])
                ks_triggered = (ks_pval is not None and ks_pval < 0.01 and ks_stat is not None and ks_stat >= 0.08)
                mad_triggered = (abs(mad_z_ret) > 2.5) or (is_bluechip and mad_z_dd < -2.5)

                if not (mad_triggered or ks_triggered):
                    return None

                if is_retrained:
                    rec = "✓ Đã hấp thụ vào mô hình VAR (Batch Retrained). Khuyến nghị: Kiểm tra dải quạt Fan Chart ở Tab 3 hoặc kịch bản tại Tab 4."
                else:
                    rec = "Đẩy cú sốc vào Tab 4 (What-if Engine) hoặc kích hoạt Batch Retrain tại Tab 5 để học phân phối mới."

                if is_bluechip and (mad_z_dd < -2.5 or mad_z_ret < -2.5):
                    alert_type = "BLUECHIP_DRAWDOWN"
                    severity = "CRITICAL" if min(mad_z_dd, mad_z_ret) < -3.5 else "WARNING"
                    msg = f"Cổ phiếu {symbol} lệch pha mạnh ({mad_z:+.2f}×MAD | Drawdown 90p: {latest_dd90:.1f}%)."
                elif is_bluechip and mad_z_ret > 2.5:
                    alert_type = "BLUECHIP_SURGE"
                    severity = "INFO"
                    msg = f"Cổ phiếu {symbol} tăng đột biến +{latest_ret30:.1f}% qua 30 phiên ({mad_z_ret:+.2f}×MAD)."
                elif symbol == "USDVND" and mad_z_ret > 2.5:
                    alert_type = "FX_PRESSURE"
                    severity = "WARNING"
                    msg = f"Tỷ giá {symbol} tăng áp lực +{latest_ret30:.2f}% qua 30 phiên ({mad_z_ret:+.2f}×MAD)."
                else:
                    alert_type = "DISTRIBUTION_DRIFT" if not mad_triggered else "MARKET_VOLATILITY"
                    severity = "WARNING"
                    if mad_triggered:
                        msg = f"Chỉ số {symbol} biến động {latest_ret30:+.1f}% qua 30 phiên ({mad_z_ret:+.2f}×MAD)."
                    else:
                        msg = f"Phân phối lợi suất {symbol} dịch chuyển có ý nghĩa thống kê (KS p={ks_pval:.4f}, n={live_sessions})."

                return {
                    "symbol": symbol,
                    "type": alert_type,
                    "severity": severity,
                    "return_30d_pct": latest_ret30,
                    "drawdown_90d_pct": latest_dd90,
                    "latest_price": latest_price,
                    "mad_z": mad_z,
                    "ks_stat": ks_stat,
                    "ks_pvalue": ks_pval,
                    "live_sessions": live_sessions,
                    "message": msg,
                    "recommendation": rec,
                    "is_retrained": is_retrained,
                }

            df_bc_all = con.execute("""
                SELECT f.ticker AS symbol, d.full_date, f.close AS val
                FROM fact_vn_bluechips f
                JOIN dim_date d ON f.date_key = d.date_key
                ORDER BY f.ticker, d.full_date
            """).df()
            if not df_bc_all.empty:
                df_bc_all["full_date"] = pd.to_datetime(df_bc_all["full_date"])
                for sym, grp in df_bc_all.groupby("symbol"):
                    res = _evaluate_series(str(sym), grp, is_bluechip=True)
                    if res:
                        alerts.append(res)

            df_ind_all = con.execute("""
                SELECT f.indicator_key AS symbol, d.full_date, f.raw_value AS val
                FROM fact_timeseries f
                JOIN dim_date d ON f.date_key = d.date_key
                WHERE f.indicator_key IN ('VNINDEX', 'USDVND')
                ORDER BY f.indicator_key, d.full_date
            """).df()
            if not df_ind_all.empty:
                df_ind_all["full_date"] = pd.to_datetime(df_ind_all["full_date"])
                for sym, grp in df_ind_all.groupby("symbol"):
                    res = _evaluate_series(str(sym), grp, is_bluechip=False)
                    if res:
                        alerts.append(res)
        except Exception as exc:
            # Không nuốt lỗi im lặng: ghi lại để Tab 5 hiển thị cho kỹ sư dữ liệu
            self.last_drift_error = f"{type(exc).__name__}: {exc}"
        finally:
            con.close()
        return alerts

    # [P8-KPI-SQL] Truy vấn SQL Pushdown cho 4 thẻ Executive KPI Header
    def get_executive_kpis(self) -> Dict[str, Any]:
        """
        Thực thi SQL Pushdown tính 4 nhóm chỉ số KPI then chốt cho thanh tiêu đề Stephen Few:
        VN-Index (giá và biến động 1 phiên), tỷ giá USD/VND (YTD), Top Bluechip 30 phiên và S&P 500.
        """
        db_mtime = self.db_path.stat().st_mtime if self.db_path.exists() else 0.0
        if (
            getattr(self, "_kpi_cache", None) is not None
            and getattr(self, "_kpi_cache_mtime", 0.0) == db_mtime
            and getattr(self, "_kpi_cache_db", "") == str(self.db_path)
        ):
            return self._kpi_cache

        con = self.get_connection()
        kpi_result: Dict[str, Any] = {}

        try:
            # 1. Giá trị gần nhất, chênh lệch 1 phiên và ngày Watermark của VN-Index
            query_vn = """
                WITH ranked AS (
                    SELECT 
                        f.date_key,
                        d.full_date,
                        f.raw_value, 
                        f.log_return,
                        ROW_NUMBER() OVER (ORDER BY f.date_key DESC) as rn
                    FROM fact_timeseries f
                    JOIN dim_date d ON f.date_key = d.date_key
                    WHERE f.indicator_key = 'VNINDEX' AND f.raw_value IS NOT NULL
                )
                SELECT 
                    r1.raw_value AS current_val,
                    r1.full_date AS latest_date,
                    r2.raw_value AS prev_val,
                    (r1.raw_value - r2.raw_value) AS delta_points,
                    ((r1.raw_value - r2.raw_value) / NULLIF(r2.raw_value, 0.0) * 100.0) AS delta_pct
                FROM (SELECT * FROM ranked WHERE rn = 1) r1
                LEFT JOIN (SELECT * FROM ranked WHERE rn = 2) r2 ON 1=1
            """
            df_vn = con.execute(query_vn).df()
            if not df_vn.empty:
                row = df_vn.iloc[0]
                kpi_result["watermark_date"] = str(row["latest_date"])
                kpi_result["vnindex"] = {
                    "current": float(row["current_val"]),
                    "delta_points": float(row["delta_points"]) if pd.notna(row["delta_points"]) else 0.0,
                    "delta_pct": float(row["delta_pct"]) if pd.notna(row["delta_pct"]) else 0.0,
                }
            # Không có dữ liệu thì để trống — giao diện hiện "Không có dữ liệu", không bịa số

            # 2. Giá trị tỷ giá USD/VND gần nhất và biến động từ đầu kỳ (YTD)
            query_fx = """
                WITH fx_series AS (
                    SELECT 
                        date_key, 
                        raw_value,
                        ROW_NUMBER() OVER (ORDER BY date_key DESC) as rn_latest,
                        ROW_NUMBER() OVER (ORDER BY date_key ASC) as rn_first
                    FROM fact_timeseries
                    WHERE indicator_key = 'USDVND' AND raw_value IS NOT NULL
                )
                SELECT 
                    latest.raw_value AS current_fx,
                    first_val.raw_value AS ytd_fx,
                    ((latest.raw_value - first_val.raw_value) / NULLIF(first_val.raw_value, 0.0) * 100.0) AS ytd_pct
                FROM (SELECT raw_value FROM fx_series WHERE rn_latest = 1) latest
                CROSS JOIN (SELECT raw_value FROM fx_series WHERE rn_first = 1) first_val
            """
            df_fx = con.execute(query_fx).df()
            if not df_fx.empty:
                row_fx = df_fx.iloc[0]
                kpi_result["usdvnd"] = {
                    "current": float(row_fx["current_fx"]),
                    "ytd_pct": float(row_fx["ytd_pct"]) if pd.notna(row_fx["ytd_pct"]) else 0.0,
                }

            # 3. Cổ phiếu Bluechip dẫn dắt thị trường (lợi suất 30 phiên cao nhất)
            query_bluechips = """
                WITH recent_bc AS (
                    SELECT 
                        ticker AS symbol,
                        sector_name,
                        date_key,
                        close,
                        ROW_NUMBER() OVER (PARTITION BY ticker ORDER BY date_key DESC) as rn
                    FROM fact_vn_bluechips
                ),
                returns_30d AS (
                    SELECT 
                        t0.symbol,
                        t0.sector_name,
                        t0.close AS current_price,
                        t30.close AS price_30d_ago,
                        ((t0.close - t30.close) / NULLIF(t30.close, 0.0) * 100.0) AS return_30d_pct
                    FROM (SELECT * FROM recent_bc WHERE rn = 1) t0
                    JOIN (SELECT * FROM recent_bc WHERE rn = 30) t30 ON t0.symbol = t30.symbol
                )
                SELECT symbol, sector_name, current_price, return_30d_pct
                FROM returns_30d
                ORDER BY return_30d_pct DESC
                LIMIT 1
            """
            df_bc = con.execute(query_bluechips).df()
            if not df_bc.empty:
                row_bc = df_bc.iloc[0]
                kpi_result["top_bluechip"] = {
                    "symbol": str(row_bc["symbol"]),
                    "sector": str(row_bc["sector_name"]),
                    "current_price": float(row_bc["current_price"]),
                    "return_30d_pct": float(row_bc["return_30d_pct"]),
                }

            # 3B. Cổ phiếu Bluechip giảm sâu nhất (lợi suất 30 phiên thấp nhất)
            query_drawdown = """
                WITH recent_bc AS (
                    SELECT 
                        ticker AS symbol,
                        sector_name,
                        date_key,
                        close,
                        ROW_NUMBER() OVER (PARTITION BY ticker ORDER BY date_key DESC) as rn
                    FROM fact_vn_bluechips
                ),
                returns_30d AS (
                    SELECT 
                        t0.symbol,
                        t0.sector_name,
                        t0.close AS current_price,
                        t30.close AS price_30d_ago,
                        ((t0.close - t30.close) / NULLIF(t30.close, 0.0) * 100.0) AS return_30d_pct
                    FROM (SELECT * FROM recent_bc WHERE rn = 1) t0
                    JOIN (SELECT * FROM recent_bc WHERE rn = 30) t30 ON t0.symbol = t30.symbol
                )
                SELECT symbol, sector_name, current_price, return_30d_pct
                FROM returns_30d
                ORDER BY return_30d_pct ASC
                LIMIT 1
            """
            df_dd = con.execute(query_drawdown).df()
            if not df_dd.empty:
                row_dd = df_dd.iloc[0]
                kpi_result["top_drawdown"] = {
                    "symbol": str(row_dd["symbol"]),
                    "sector": str(row_dd["sector_name"]),
                    "current_price": float(row_dd["current_price"]),
                    "return_30d_pct": float(row_dd["return_30d_pct"]),
                }

            # 4. Chỉ số S&P 500 gần nhất, biến động 1 phiên và ngày cập nhật (chỉ báo vĩ mô toàn cầu)
            query_sp = """
                WITH ranked_sp AS (
                    SELECT 
                        f.date_key,
                        d.full_date,
                        f.raw_value,
                        ROW_NUMBER() OVER (ORDER BY f.date_key DESC) as rn
                    FROM fact_timeseries f
                    JOIN dim_date d ON f.date_key = d.date_key
                    WHERE f.indicator_key = 'SP500' AND f.raw_value IS NOT NULL
                )
                SELECT 
                    r1.raw_value AS current_val,
                    r1.full_date AS latest_date,
                    r2.raw_value AS prev_val,
                    (r1.raw_value - r2.raw_value) AS delta_points,
                    ((r1.raw_value - r2.raw_value) / NULLIF(r2.raw_value, 0.0) * 100.0) AS delta_pct
                FROM (SELECT * FROM ranked_sp WHERE rn = 1) r1
                LEFT JOIN (SELECT * FROM ranked_sp WHERE rn = 2) r2 ON 1=1
            """
            df_sp = con.execute(query_sp).df()
            if not df_sp.empty:
                row_sp = df_sp.iloc[0]
                kpi_result["sp500"] = {
                    "current": float(row_sp["current_val"]),
                    "delta_points": float(row_sp["delta_points"]) if pd.notna(row_sp["delta_points"]) else 0.0,
                    "delta_pct": float(row_sp["delta_pct"]) if pd.notna(row_sp["delta_pct"]) else 0.0,
                    "latest_date": str(row_sp["latest_date"])[:10],
                }

            # 5. Tóm tắt sức khỏe dữ liệu & kiểm định Pandera (giữ để tương thích ngược và kiểm thử)
            health_report = self.get_data_health_summary()
            kpi_result["data_health_pass_pct"] = float(health_report.get("pass_pct", 0.0))
            kpi_result["data_health_status"] = str(health_report.get("status", ""))
            kpi_result["data_total_targets"] = int(health_report.get("total_targets", 0))

        finally:
            con.close()

        self._kpi_cache = kpi_result
        self._kpi_cache_mtime = db_mtime
        self._kpi_cache_db = str(self.db_path)
        return kpi_result

    def get_data_health_summary(self) -> Dict[str, Any]:
        """Đọc báo cáo chất lượng dữ liệu từ deliverables/docs/02_p02/data_health_report.json."""
        if self.report_path.exists():
            try:
                with open(self.report_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                summary = data.get("summary", {})
                total = int(summary.get("total_targets", 0))
                passed = int(summary.get("passed_targets", 0))
                pct = round((passed / total) * 100.0, 1) if total > 0 else 0.0
                return {
                    "available": True,
                    "status": f"{pct:.0f}% Pandera Passed ({passed}/{total})",
                    "pass_pct": pct,
                    "total_targets": total,
                    "passed_targets": passed,
                    "null_rate": summary.get("overall_null_rate", "N/A"),
                    "raw_report": data,
                }
            except Exception as exc:
                return {
                    "available": False,
                    "status": f"Lỗi đọc báo cáo Pandera: {exc}",
                    "pass_pct": 0.0,
                    "total_targets": 0,
                    "passed_targets": 0,
                    "null_rate": "N/A",
                    "raw_report": {},
                }

        # Không có báo cáo thì KHÔNG được mặc định là đạt chuẩn
        return {
            "available": False,
            "status": "Chưa có báo cáo Pandera (chạy quality_check.py của Phần 2)",
            "pass_pct": 0.0,
            "total_targets": 0,
            "passed_targets": 0,
            "null_rate": "N/A",
            "raw_report": {},
        }

    # [P8-INTEGRITY-SQL] Kiểm tra toàn vẹn Star Schema & xử lý ngoại lai trực tiếp trên DuckDB
    def get_governance_integrity(self) -> Dict[str, Any]:
        """
        Tính các chỉ số quản trị cho Tab 5 bằng SQL thay vì gõ cứng:
        - Số khóa ngoại mồ côi (orphaned keys) của fact_timeseries/fact_vn_bluechips so với bảng chiều.
        - Số bản ghi bị gắn cờ ngoại lai và giá trị thấp nhất của dầu WTI (kiểm chứng xử lý giá âm 20/04/2020).
        """
        con = self.get_connection()
        try:
            orphan_ts = con.execute("""
                SELECT COUNT(*) FROM fact_timeseries f
                LEFT JOIN dim_date d ON f.date_key = d.date_key
                LEFT JOIN dim_indicator i ON f.indicator_key = i.indicator_key
                WHERE d.date_key IS NULL OR i.indicator_key IS NULL
            """).fetchone()[0]
            orphan_bc = con.execute("""
                SELECT COUNT(*) FROM fact_vn_bluechips f
                LEFT JOIN dim_date d ON f.date_key = d.date_key
                WHERE d.date_key IS NULL
            """).fetchone()[0]
            total_rows = con.execute("SELECT COUNT(*) FROM fact_timeseries").fetchone()[0]
            outlier_rows = con.execute(
                "SELECT COUNT(*) FROM fact_timeseries WHERE outlier_flag"
            ).fetchone()[0]
            oil_row = con.execute("""
                SELECT f.raw_value, d.full_date
                FROM fact_timeseries f JOIN dim_date d ON f.date_key = d.date_key
                WHERE f.indicator_key = 'OIL_WTI' AND f.raw_value IS NOT NULL
                ORDER BY f.raw_value ASC LIMIT 1
            """).fetchone()
            return {
                "orphan_keys": int(orphan_ts) + int(orphan_bc),
                "fact_rows": int(total_rows),
                "outlier_rows": int(outlier_rows),
                "oil_min_value": float(oil_row[0]) if oil_row else None,
                "oil_min_date": str(oil_row[1])[:10] if oil_row else None,
            }
        finally:
            con.close()

    def get_gold_table_statistics(self) -> pd.DataFrame:
        """
        Thống kê số bản ghi và số cột của các bảng/view trong Gold.
        View có thể đọc Parquet tầng Silver theo đường dẫn tuyệt đối của máy đã build CSDL;
        nếu đường dẫn đó không tồn tại trên máy hiện tại thì ghi rõ trạng thái thay vì làm hỏng cả bảng.
        """
        con = self.get_connection()
        try:
            objects = con.execute("""
                SELECT table_name, table_type
                FROM information_schema.tables
                WHERE table_schema = 'main'
                ORDER BY table_type, table_name
            """).fetchall()
            stats = []
            for name, ttype in objects:
                is_view = (ttype == "VIEW")
                cols_count = con.execute(
                    "SELECT COUNT(*) FROM information_schema.columns WHERE table_schema = 'main' AND table_name = ?",
                    [name],
                ).fetchone()[0]
                try:
                    count_val: Any = con.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
                    status = "OK"
                except duckdb.Error as exc:
                    count_val = None
                    status = "Không đọc được nguồn Parquet" if "No files found" in str(exc) else f"Lỗi: {type(exc).__name__}"
                stats.append({
                    "Tên bảng": name,
                    "Loại": "View" if is_view else "Bảng",
                    "Số lượng bản ghi": count_val,
                    "Số thuộc tính (Cột)": int(cols_count),
                    "Trạng thái": status,
                })
            return pd.DataFrame(stats)
        finally:
            con.close()

    def get_series_data(
        self,
        indicator_key: str,
        start_date: Optional[Union[str, pd.Timestamp]] = None,
        end_date: Optional[Union[str, pd.Timestamp]] = None,
    ) -> pd.DataFrame:
        """Thực thi SQL Pushdown truy vấn chuỗi thời gian theo khoảng ngày chỉ định."""
        con = self.get_connection()
        try:
            clauses = ["indicator_key = ?"]
            params: List[Any] = [indicator_key]

            if start_date:
                clauses.append("date_key >= ?")
                int_date = int(pd.to_datetime(start_date).strftime("%Y%m%d"))
                params.append(int_date)
            if end_date:
                clauses.append("date_key <= ?")
                int_date = int(pd.to_datetime(end_date).strftime("%Y%m%d"))
                params.append(int_date)

            where_str = " AND ".join(clauses)
            query = f"""
                SELECT 
                    date_key,
                    raw_value AS close_value,
                    log_return,
                    volume
                FROM fact_timeseries
                WHERE {where_str}
                ORDER BY date_key ASC
            """
            df = con.execute(query, params).df()
            return df
        finally:
            con.close()


# ==============================================================================
# TẦNG CACHE DỮ LIỆU STREAMLIT (@st.cache_data) GẮN VỚI DẤU THỜI GIAN TỆP DB
# ==============================================================================
# [P8-CACHE-MTIME] Khóa cache = (đường dẫn DB, mtime). Khi Speed Layer nạp phiên mới
# hoặc Retrain VAR ghi lại DB, mtime đổi -> khóa đổi -> tự tính lại, không cần restart.
def db_mtime(db_path: Union[str, Path]) -> float:
    """Dấu thời gian sửa đổi tệp DuckDB, dùng làm một phần khóa cache."""
    p = Path(db_path)
    return p.stat().st_mtime if p.exists() else 0.0


def _kpis_impl(db_path: str, mtime: float) -> Dict[str, Any]:
    return DashboardBackend(db_path=db_path).get_executive_kpis()


def _date_bounds_impl(db_path: str, mtime: float) -> Tuple[pd.Timestamp, pd.Timestamp]:
    return DashboardBackend(db_path=db_path).get_dataset_date_bounds()


def _drift_impl(db_path: str, mtime: float) -> Tuple[List[Dict[str, Any]], Optional[str]]:
    b = DashboardBackend(db_path=db_path)
    alerts = b.compute_speed_layer_drift()
    return alerts, b.last_drift_error


def _lambda_status_impl(db_path: str, mtime: float) -> Dict[str, Any]:
    return DashboardBackend(db_path=db_path).get_lambda_status_summary()


def _integrity_impl(db_path: str, mtime: float) -> Dict[str, Any]:
    return DashboardBackend(db_path=db_path).get_governance_integrity()


def _table_stats_impl(db_path: str, mtime: float) -> pd.DataFrame:
    return DashboardBackend(db_path=db_path).get_gold_table_statistics()


if HAS_STREAMLIT:
    _kpis_cached = st.cache_data(show_spinner=False, max_entries=8)(_kpis_impl)
    _date_bounds_cached = st.cache_data(show_spinner=False, max_entries=8)(_date_bounds_impl)
    _drift_cached = st.cache_data(show_spinner=False, max_entries=8)(_drift_impl)
    _lambda_status_cached = st.cache_data(show_spinner=False, max_entries=8)(_lambda_status_impl)
    _integrity_cached = st.cache_data(show_spinner=False, max_entries=8)(_integrity_impl)
    _table_stats_cached = st.cache_data(show_spinner=False, max_entries=8)(_table_stats_impl)
else:  # Chạy ngoài Streamlit (pytest/CLI): gọi thẳng, không cache
    _kpis_cached, _date_bounds_cached, _drift_cached = _kpis_impl, _date_bounds_impl, _drift_impl
    _lambda_status_cached, _integrity_cached, _table_stats_cached = _lambda_status_impl, _integrity_impl, _table_stats_impl


def cached_executive_kpis(backend: DashboardBackend) -> Dict[str, Any]:
    """4 thẻ KPI qua @st.cache_data."""
    return _kpis_cached(str(backend.db_path), db_mtime(backend.db_path))


def cached_date_bounds(backend: DashboardBackend) -> Tuple[pd.Timestamp, pd.Timestamp]:
    """Biên ngày của tập dữ liệu qua @st.cache_data."""
    return _date_bounds_cached(str(backend.db_path), db_mtime(backend.db_path))


def cached_drift_alerts(backend: DashboardBackend) -> Tuple[List[Dict[str, Any]], Optional[str]]:
    """Cảnh báo Model Drift (MAD + KS-test) qua @st.cache_data; trả kèm lỗi nếu có."""
    return _drift_cached(str(backend.db_path), db_mtime(backend.db_path))


def cached_lambda_status(backend: DashboardBackend) -> Dict[str, Any]:
    """Watermark Batch/Speed qua @st.cache_data."""
    return _lambda_status_cached(str(backend.db_path), db_mtime(backend.db_path))


def cached_governance_integrity(backend: DashboardBackend) -> Dict[str, Any]:
    """Chỉ số toàn vẹn Star Schema qua @st.cache_data."""
    return _integrity_cached(str(backend.db_path), db_mtime(backend.db_path))


def cached_table_statistics(backend: DashboardBackend) -> pd.DataFrame:
    """Thống kê bảng Gold qua @st.cache_data."""
    return _table_stats_cached(str(backend.db_path), db_mtime(backend.db_path))
