# ==============================================================================
# TỆP: src/07_scenario_sim_viz/data_access.py
# PHÂN HỆ: Phần 7 — Giả lập Kịch bản What-if & Mạng lưới Rủi ro
# PHỤ TRÁCH: Trần Quang Huy (20235112) | Nhóm 8 — IT5425
# VAI TRÒ: Đọc bảng kết quả VAR từ DuckDB và nạp cú sốc thực tế 30 phiên từ Speed Layer.
# ==============================================================================
# data_access.py - Tầng truy xuất dữ liệu DuckDB Gold phục vụ Mô phỏng & Mạng lưới
# Phần 7: Trực quan hóa Mô phỏng Kịch bản Chính sách (What-if Engine) & Mạng lưới Rủi ro Lan truyền
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa

import sys
from pathlib import Path
from typing import Optional, Union, Dict, Any, List
import pandas as pd
import duckdb

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DE_DIR = PROJECT_ROOT / "src" / "01_data_engineering"
P05_DIR = PROJECT_ROOT / "src" / "05_multidim_var"

for p in [str(PROJECT_ROOT), str(DE_DIR), str(P05_DIR)]:
    if p not in sys.path:
        sys.path.insert(0, p)

try:
    from data_loader import DataLoader
except ImportError:
    DataLoader = None

try:
    from var_service import VARAnalyticsService
except ImportError:
    from .var_service import VARAnalyticsService

# Dự phòng xuất GoldRepository để tránh xung đột namespace data_access với Phần 4
try:
    _p4_da_file = PROJECT_ROOT / "src" / "04_decomposition" / "data_access.py"
    if _p4_da_file.exists():
        import importlib.util
        _spec_p4 = importlib.util.spec_from_file_location("p4_da_repo", _p4_da_file)
        _mod_p4 = importlib.util.module_from_spec(_spec_p4)
        _spec_p4.loader.exec_module(_mod_p4)
        GoldRepository = _mod_p4.GoldRepository
except Exception:
    pass
except ImportError:
    VARAnalyticsService = None


class ScenarioDataAccessor:
    """
    Lớp truy xuất dữ liệu tập trung cho Phần 7 từ DuckDB Gold Lakehouse.
    Trích xuất các bảng:
    - fact_granger_causality: Quan hệ nhân quả Granger
    - fact_fevd: Phân rã phương sai sai số dự báo
    - fact_irf: Phản ứng xung lực Cholesky
    - fact_var_forecast: Dự báo Fan Chart đường cơ sở
    - fact_chow_test: Điểm gãy cấu trúc tương ứng các sự kiện lịch sử
    """

    def __init__(self, db_path: Optional[Union[str, Path]] = None):
        """Khởi tạo bộ truy xuất dữ liệu với đường dẫn tệp DuckDB Gold."""
        if db_path is None:
            db_path = PROJECT_ROOT / "data" / "03_gold" / "financial_macro.duckdb"
        self.db_path = Path(db_path)
        self._var_service_cache: Dict[str, Any] = {}

    def _get_connection(self) -> duckdb.DuckDBPyConnection:
        """Mở kết nối chỉ đọc tới cơ sở dữ liệu DuckDB Gold."""
        if not self.db_path.exists():
            raise FileNotFoundError(f"CSDL DuckDB Gold khong ton tai tai: {self.db_path}")
        return duckdb.connect(str(self.db_path), read_only=True)

    def load_granger_causality(
        self,
        model_frequency: str = "MONTHLY",
        max_p_value: float = 0.05,
    ) -> pd.DataFrame:
        """
        Truy vấn ma trận quan hệ nhân quả Granger đã kiểm định từ DuckDB Gold.
        Chuẩn hóa cột thành source (cause_key) và target (effect_key).
        """
        con = self._get_connection()
        try:
            query = """
                SELECT 
                    cause_key AS source,
                    effect_key AS target,
                    lag_order AS lag,
                    f_stat,
                    p_value,
                    is_significant,
                    model_frequency,
                    model_key
                FROM fact_granger_causality
                WHERE UPPER(model_frequency) = ?
                  AND p_value <= ?
                ORDER BY p_value ASC, f_stat DESC
            """
            df = con.execute(query, [model_frequency.upper(), float(max_p_value)]).df()
            return df
        finally:
            con.close()

    def load_fevd_matrix(
        self,
        model_frequency: str = "MONTHLY",
        horizon: int = 12,
    ) -> pd.DataFrame:
        """
        Truy vấn ma trận tỷ lệ phân rã phương sai sai số dự báo (FEVD) tại kỳ hạn horizon.
        Chuẩn hóa cột thành source (shock_key) và target (target_key).
        """
        con = self._get_connection()
        try:
            query = """
                SELECT 
                    horizon,
                    target_key AS target,
                    shock_key AS source,
                    variance_share,
                    model_frequency,
                    model_key
                FROM fact_fevd
                WHERE UPPER(model_frequency) = ?
                  AND horizon = ?
                ORDER BY target_key, variance_share DESC
            """
            df = con.execute(query, [model_frequency.upper(), int(horizon)]).df()
            return df
        finally:
            con.close()

    def load_irf_curves(
        self,
        model_frequency: str = "MONTHLY",
        response_var: Optional[str] = None,
        impulse_var: Optional[str] = None,
    ) -> pd.DataFrame:
        """Truy vấn đường phản ứng xung lực (IRF) từ DuckDB Gold."""
        con = self._get_connection()
        try:
            clauses = ["UPPER(model_frequency) = ?"]
            params = [model_frequency.upper()]

            if response_var:
                clauses.append("response_key = ?")
                params.append(response_var)
            if impulse_var:
                clauses.append("impulse_key = ?")
                params.append(impulse_var)

            where_str = " AND ".join(clauses)
            query = f"""
                SELECT 
                    horizon,
                    response_key AS response_var,
                    impulse_key AS impulse_var,
                    irf_value,
                    lower_ci AS lower_95,
                    upper_ci AS upper_95,
                    model_frequency,
                    model_key
                FROM fact_irf
                WHERE {where_str}
                ORDER BY response_key, impulse_key, horizon ASC
            """
            df = con.execute(query, params).df()
            return df
        finally:
            con.close()

    def load_historical_breaks(self) -> pd.DataFrame:
        """
        Truy vấn kết quả kiểm định Chow test điểm gãy cấu trúc liên kết với dim_historical_events.
        """
        con = self._get_connection()
        try:
            query = """
                SELECT 
                    c.indicator_key AS indicator,
                    c.event_key,
                    c.event_date AS break_date,
                    c.f_stat,
                    c.p_value,
                    c.significant_05 AS is_structural_break,
                    e.event_name,
                    e.impact_level
                FROM fact_chow_test c
                LEFT JOIN dim_historical_events e ON c.event_key = e.event_key
                ORDER BY c.event_key, c.f_stat DESC
            """
            df = con.execute(query).df()
            return df
        except Exception:
            try:
                df = con.execute("SELECT * FROM fact_chow_test").df()
                return df
            except Exception:
                return pd.DataFrame()
        finally:
            con.close()

    def get_var_service(self, model_key: str = "monthly_macro", frequency: Optional[str] = None) -> Any:
        """
        Khởi tạo và nạp sẵn dữ liệu cho VARAnalyticsService từ CSDL DuckDB Gold.
        Hỗ trợ bộ đệm Cache trên RAM để tránh nạp lại nhiều lần.
        """
        if frequency is not None:
            model_key = frequency
        normalized_key = "monthly_macro" if "MONTH" in model_key.upper() else "daily_market"
        if normalized_key in self._var_service_cache:
            return self._var_service_cache[normalized_key]

        if VARAnalyticsService is None:
            raise RuntimeError("Khong the import VARAnalyticsService tu src/05_multidim_var/var_service.py")

        service = VARAnalyticsService(model_key=normalized_key, db_path=self.db_path)
        self._var_service_cache[normalized_key] = service
        return service

    # Các phương thức bí danh (alias) linh hoạt
    def get_granger_causality(self, frequency: str = "MONTHLY", p_value_max: float = 0.05, **kwargs) -> pd.DataFrame:
        """Phương thức bí danh truy vấn bảng quan hệ nhân quả Granger."""
        p_val = kwargs.get("max_p_value", p_value_max)
        return self.load_granger_causality(model_frequency=frequency, max_p_value=p_val)

    def get_fevd(self, frequency: str = "MONTHLY", horizon: int = 12, **kwargs) -> pd.DataFrame:
        """Phương thức bí danh truy vấn ma trận phân rã phương sai FEVD."""
        return self.load_fevd_matrix(model_frequency=frequency, horizon=horizon)

    def get_chow_tests(self) -> pd.DataFrame:
        """Phương thức bí danh truy vấn bảng điểm gãy cấu trúc Chow test."""
        return self.load_historical_breaks()

    def get_irf(self, frequency: str = "MONTHLY", response_var: Optional[str] = None, impulse_var: Optional[str] = None) -> pd.DataFrame:
        """Phương thức bí danh truy vấn đường phản ứng xung lực IRF."""
        return self.load_irf_curves(model_frequency=frequency, response_var=response_var, impulse_var=impulse_var)
