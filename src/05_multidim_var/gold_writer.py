"""Quản lý lược đồ và ghi kết quả Phần 5 vào DuckDB Gold.

Ghi idempotent: xóa các dòng của model_key đang chạy rồi chèn lại, không động
tới bảng của các phần khác.
"""

from __future__ import annotations
import sys
import pandas as pd
from config_p5 import DATA_ENGINEERING_DIR

if str(DATA_ENGINEERING_DIR) not in sys.path:
    sys.path.insert(0, str(DATA_ENGINEERING_DIR))

from data_loader import DataLoader

P5_DDL = """
CREATE TABLE IF NOT EXISTS fact_var_forecast (
    model_key VARCHAR NOT NULL,
    indicator_key VARCHAR NOT NULL,
    origin_date DATE NOT NULL,
    horizon INTEGER NOT NULL,
    point_forecast DOUBLE NOT NULL,
    lower_50 DOUBLE, upper_50 DOUBLE,
    lower_80 DOUBLE, upper_80 DOUBLE,
    lower_95 DOUBLE, upper_95 DOUBLE,
    PRIMARY KEY (model_key, indicator_key, horizon)
);

CREATE TABLE IF NOT EXISTS fact_granger_causality (
    model_key VARCHAR NOT NULL,
    cause_key VARCHAR NOT NULL,
    effect_key VARCHAR NOT NULL,
    lag_order INTEGER NOT NULL,
    f_stat DOUBLE,
    p_value DOUBLE,
    df_num INTEGER,
    df_denom INTEGER,
    is_significant BOOLEAN,
    PRIMARY KEY (model_key, cause_key, effect_key)
);

CREATE TABLE IF NOT EXISTS fact_fevd (
    model_key VARCHAR NOT NULL,
    response_key VARCHAR NOT NULL,
    shock_key VARCHAR NOT NULL,
    horizon INTEGER NOT NULL,
    variance_share DOUBLE NOT NULL,
    PRIMARY KEY (model_key, response_key, shock_key, horizon)
);

CREATE TABLE IF NOT EXISTS fact_irf (
    model_key VARCHAR NOT NULL,
    impulse_key VARCHAR NOT NULL,
    response_key VARCHAR NOT NULL,
    horizon INTEGER NOT NULL,
    irf_value DOUBLE NOT NULL,
    lower_ci DOUBLE,
    upper_ci DOUBLE,
    PRIMARY KEY (model_key, impulse_key, response_key, horizon)
);
"""

P5_TABLES = ("fact_var_forecast", "fact_granger_causality", "fact_fevd", "fact_irf")

def ensure_schema(connection) -> None:
    connection.execute(P5_DDL)

def replace_model_rows(connection, table: str, model_key: str, frame: pd.DataFrame) -> int:
    if table not in P5_TABLES:
        raise ValueError(f"Phần 5 không được ghi vào bảng: {table}")
    connection.execute(f"DELETE FROM {table} WHERE model_key = ?", [model_key])
    connection.register("p5_frame", frame)
    try:
        connection.execute(f"INSERT INTO {table} BY NAME SELECT * FROM p5_frame")
    finally:
        connection.unregister("p5_frame")
    return len(frame)

def write_outputs(outputs: dict[str, pd.DataFrame], model_key: str, db_path=None) -> dict[str, int]:
    with DataLoader(db_path=db_path, read_only=False) as loader:
        connection = loader.connection
        connection.execute("BEGIN TRANSACTION")
        try:
            ensure_schema(connection)
            written = {
                table: replace_model_rows(connection, table, model_key, frame)
                for table, frame in outputs.items()
            }
            connection.execute("COMMIT")
        except Exception:
            connection.execute("ROLLBACK")
            raise
    return written