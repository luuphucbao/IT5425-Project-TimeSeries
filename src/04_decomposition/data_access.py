from pathlib import Path
import duckdb
import pandas as pd

class GoldRepository:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)

    def connect(self):
        return duckdb.connect(str(self.db_path))

    def indicators(self) -> pd.DataFrame:
        with self.connect() as con:
            return con.execute(
                "SELECT * FROM dim_indicator ORDER BY indicator_key"
            ).df()

    def events(self) -> pd.DataFrame:
        with self.connect() as con:
            return con.execute(
                "SELECT * FROM dim_events ORDER BY event_date"
            ).df()

    def series(self, indicator_key: str) -> pd.DataFrame:
        with self.connect() as con:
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

    def execute_ddl(self, sql: str):
        with self.connect() as con:
            con.execute(sql)

    def get_connection(self):
        return self.connect()
