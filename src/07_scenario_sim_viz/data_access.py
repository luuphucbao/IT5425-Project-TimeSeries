# data_access.py - Tang truy xuat du lieu DuckDB Gold phuc vu Mo phong & Mang luoi
# Phan 7: Truc quan hoa Mo phong Kich ban Chinh sach (What-if Engine) & Mang luoi Rui ro Lan truyen
# Nhom 7 - Hoc phan IT5425: Quan tri du lieu va Truc quan hoa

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

# Fallback export GoldRepository de tranh xung dot namespace data_access voi Phan 4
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
    Lop truy xuat du lieu tap trung cho Phan 7 tu DuckDB Gold Lakehouse.
    Trich xuat cac bang:
    - fact_granger_causality: Quan he nhan qua Granger
    - fact_fevd: Phan ra phuong sai sai so du bao
    - fact_irf: Phan ung xung luc Cholesky
    - fact_var_forecast: Du bao Fan Chart duong co so
    - fact_chow_test: Diem gay cau truc tuong ung cac su kien lich su
    """

    def __init__(self, db_path: Optional[Union[str, Path]] = None):
        if db_path is None:
            db_path = PROJECT_ROOT / "data" / "03_gold" / "financial_macro.duckdb"
        self.db_path = Path(db_path)
        self._var_service_cache: Dict[str, Any] = {}

    def _get_connection(self) -> duckdb.DuckDBPyConnection:
        if not self.db_path.exists():
            raise FileNotFoundError(f"CSDL DuckDB Gold khong ton tai tai: {self.db_path}")
        return duckdb.connect(str(self.db_path), read_only=True)

    def load_granger_causality(
        self,
        model_frequency: str = "MONTHLY",
        max_p_value: float = 0.05,
    ) -> pd.DataFrame:
        """
        Truy van ma tran quan he nhan qua Granger da kiem dinh tu DuckDB Gold.
        Chuan hoa cot thanh source (cause_key) va target (effect_key).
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
        Truy van ma tran ty le phan ra phuong sai sai so du bao (FEVD) tai ky han horizon.
        Chuan hoa cot thanh source (shock_key) va target (target_key).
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
        """
        Truy van duong phan ung xung luc (IRF) tu DuckDB Gold.
        """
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
        Truy van ket qua kiem dinh Chow test diem gay cau truc lien ket voi dim_historical_events.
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
        Khoi tao va nap san du lieu cho VARAnalyticsService tu CSDL DuckDB Gold.
        Ho tro bo dem RAM de tranh nap lai nhieu lan.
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

    # Cac phuong thuc alias linh hoat
    def get_granger_causality(self, frequency: str = "MONTHLY", p_value_max: float = 0.05, **kwargs) -> pd.DataFrame:
        p_val = kwargs.get("max_p_value", p_value_max)
        return self.load_granger_causality(model_frequency=frequency, max_p_value=p_val)

    def get_fevd(self, frequency: str = "MONTHLY", horizon: int = 12, **kwargs) -> pd.DataFrame:
        return self.load_fevd_matrix(model_frequency=frequency, horizon=horizon)

    def get_chow_tests(self) -> pd.DataFrame:
        return self.load_historical_breaks()

    def get_irf(self, frequency: str = "MONTHLY", response_var: Optional[str] = None, impulse_var: Optional[str] = None) -> pd.DataFrame:
        return self.load_irf_curves(model_frequency=frequency, response_var=response_var, impulse_var=impulse_var)
