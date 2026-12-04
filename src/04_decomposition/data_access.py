# ==============================================================================
# TỆP: src/04_decomposition/data_access.py
# PHÂN HỆ: Phần 4 — Phân rã Xu thế, Mùa vụ & Điểm gãy
# PHỤ TRÁCH: Nguyễn Minh Tuấn (20232356) | Nhóm 8 — IT5425
# VAI TRÒ: Truy xuất chuỗi thời gian từ DuckDB Gold phục vụ phân rã STL và Chow Test.
# ==============================================================================
from pathlib import Path
import duckdb
import pandas as pd

# Dự phòng xuất ScenarioDataAccessor để tránh xung đột không gian tên data_access với Phần 7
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
    """Lớp truy xuất và ghi dữ liệu DuckDB tầng Gold cho phân hệ Phần 4."""

    def __init__(self, db_path: Path):
        """Khởi tạo đối tượng kho dữ liệu với đường dẫn tệp DuckDB."""
        self.db_path = Path(db_path)

    def connect(self, read_only: bool = True):
        """Mở kết nối tới cơ sở dữ liệu DuckDB theo chế độ chỉ đọc hoặc ghi."""
        return duckdb.connect(str(self.db_path), read_only=read_only)

    def indicators(self) -> pd.DataFrame:
        """Lấy danh mục toàn bộ chỉ số từ bảng dim_indicator sắp xếp theo mã chỉ số."""
        con = self.connect(read_only=True)
        try:
            return con.execute(
                "SELECT * FROM dim_indicator ORDER BY indicator_key"
            ).df()
        finally:
            con.close()

    def events(self) -> pd.DataFrame:
        """Lấy danh sách các sự kiện lịch sử từ bảng dim_events theo thứ tự thời gian."""
        con = self.connect(read_only=True)
        try:
            return con.execute(
                "SELECT * FROM dim_events ORDER BY event_date"
            ).df()
        finally:
            con.close()

    def series(self, indicator_key: str) -> pd.DataFrame:
        """Truy vấn chuỗi thời gian giá trị gốc, log và lợi suất cho một chỉ số cụ thể."""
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
        """Truy vấn kết quả phân rã STL từ bảng fact_decomposition theo chỉ số và khoảng ngày tùy chọn."""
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
        """Truy vấn kết quả kiểm định Chow Test từ bảng fact_chow_test cho toàn bộ hoặc một chỉ số."""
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
        """Thực thi câu lệnh DDL trên cơ sở dữ liệu DuckDB ở chế độ ghi."""
        con = self.connect(read_only=False)
        try:
            con.execute(sql)
        finally:
            con.close()

    def get_connection(self, read_only: bool = False):
        """Trả về kết nối DuckDB phục vụ thao tác đọc hoặc ghi trực tiếp."""
        return self.connect(read_only=read_only)
