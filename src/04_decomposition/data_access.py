from pathlib import Path
import duckdb
import pandas as pd

# Fallback export ScenarioDataAccessor de tranh xung dot namespace data_access voi Phan 7
try:
    _p7_da_file = Path(__file__).resolve().parents[1] / "07_scenario_sim_viz" / "data_access.py"
    if _p7_da_file.exists():
        import importlib.util
        _spec_p7 = importlib.util.spec_from_file_location("p7_da_accessor", _p7_da_file)
        _mod_p7 = importlib.util.module_from_spec(_spec_p7)
        _spec_p7.loader.exec_module(_mod_p7)
        ScenarioDataAccessor = _mod_p7.ScenarioDataAccessor
except Exception:
    pass


class GoldRepository:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)

    def connect(self, read_only: bool = True):
        return duckdb.connect(str(self.db_path), read_only=read_only)

    def indicators(self) -> pd.DataFrame:
        con = self.connect(read_only=True)
        try:
            return con.execute(
                "SELECT * FROM dim_indicator ORDER BY indicator_key"
            ).df()
        finally:
            con.close()

    def events(self) -> pd.DataFrame:
        con = self.connect(read_only=True)
        try:
            return con.execute(
                "SELECT * FROM dim_events ORDER BY event_date"
            ).df()
        finally:
            con.close()

    def series(self, indicator_key: str) -> pd.DataFrame:
        con = self.connect(read_only=True)
        try:
            return con.execute(
                """
                SELECT d.full_date AS date_key, f.indicator_key, f.raw_value, f.log_value, f.daily_return, f.log_return
                FROM fact_timeseries f
                JOIN dim_date d ON f.date_key = d.date_key
                WHERE f.indicator_key = ?
                ORDER BY d.full_date
                """,
                [indicator_key],
            ).df()
        finally:
            con.close()

    def fetch_decomposition(
        self,
        indicator_key: str,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> pd.DataFrame:
        query = """
            SELECT date_key, indicator_key, frequency, period, method, robust,
                   observed, trend_component, seasonal_component, residual_component,
                   seasonally_adjusted, reconstruction_error
            FROM fact_decomposition
            WHERE indicator_key = ?
        """
        params: list[object] = [indicator_key]
        if start_date:
            query += " AND date_key >= ?"
            params.append(start_date)
        if end_date:
            query += " AND date_key <= ?"
            params.append(end_date)
        query += " ORDER BY date_key ASC"

        con = self.connect(read_only=True)
        try:
            return con.execute(query, params).df()
        finally:
            con.close()

    def fetch_chow_tests(self, indicator_key: str | None = None) -> pd.DataFrame:
        query = """
            SELECT indicator_key, event_key, event_date, target, model,
                   f_stat, p_value, df1, df2, n_before, n_after,
                   significant_05, significant_01
            FROM fact_chow_test
        """
        params: list[object] = []
        if indicator_key:
            query += " WHERE indicator_key = ?"
            params.append(indicator_key)
        query += " ORDER BY indicator_key, event_date"

        con = self.connect(read_only=True)
        try:
            return con.execute(query, params).df()
        finally:
            con.close()

    def execute_ddl(self, sql: str):
        con = self.connect(read_only=False)
        try:
            con.execute(sql)
        finally:
            con.close()

    def get_connection(self, read_only: bool = False):
        return self.connect(read_only=read_only)
