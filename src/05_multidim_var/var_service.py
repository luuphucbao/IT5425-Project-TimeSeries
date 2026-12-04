# ==============================================================================
# TỆP: src/05_multidim_var/var_service.py
# PHÂN HỆ: Phần 5 — Mô hình Kinh tế lượng Đa biến VAR/VARX
# PHỤ TRÁCH: Đỗ Hồng Đức (20235040) | Nhóm 8 — IT5425
# VAI TRÒ: Lớp dịch vụ VARAnalyticsService nạp ma trận IRF/FEVD vào RAM phục vụ Tab 3 & Tab 4.
# ==============================================================================
"""SDK dịch vụ phân tích VAR cho Phần 7 (What-if) và Phần 8 (Dashboard).

Đọc kết quả đã lưu trong Gold cho các bảng tra cứu; giữ ma trận phản ứng Theta_h
trong RAM để simulate_shock chạy tức thời mà không cần huấn luyện lại.
"""

from __future__ import annotations

import sys
from pathlib import Path
import numpy as np
import pandas as pd

from config_p5 import DATA_ENGINEERING_DIR, LEVEL_RECONSTRUCTION_MODE, MODEL_FREQUENCY_ALIASES

if str(DATA_ENGINEERING_DIR) not in sys.path:
    sys.path.insert(0, str(DATA_ENGINEERING_DIR))

try:
    from data_loader import DataLoader
except ImportError:
    DataLoader = None


class VARAnalyticsService:
    """Dịch vụ nạp kết quả VAR từ DuckDB Gold và mô phỏng cú sốc IRF tức thời trong RAM."""

    def __init__(self, model_key: str = "daily_market", db_path=None):
        """Khởi tạo dịch vụ, nạp 4 bảng kết quả VAR vào RAM và dựng khối ma trận IRF."""
        self.raw_key = model_key
        self.model_key = MODEL_FREQUENCY_ALIASES.get(model_key, model_key)
        self.model_frequency = "DAILY" if "daily" in self.model_key.lower() else "MONTHLY"

        if DataLoader is None:
            raise RuntimeError("DataLoader không khả dụng")

        with DataLoader(db_path=db_path) as loader:
            self.forecast = self._load(loader, "fact_var_forecast")
            self.granger = self._load(loader, "fact_granger_causality")
            self.fevd = self._load(loader, "fact_fevd")
            self.irf = self._load(loader, "fact_irf")

        if self.irf.empty:
            raise ValueError(f"Chưa có kết quả cho model_key = {model_key}; hãy chạy run_pipeline.py")

        self.variables = list(dict.fromkeys(self.irf["impulse_key"]))
        self.max_horizon = int(self.irf["horizon"].max())
        self._irf_cube = self._build_irf_cube()

    def _load(self, loader: DataLoader, table: str) -> pd.DataFrame:
        """Truy vấn bảng Gold theo model_key chuẩn hóa, raw_key hoặc model_frequency."""
        sql = f"SELECT * FROM {table} WHERE model_key = ? OR model_key = ? OR model_frequency = ?"
        params = [self.model_key, self.raw_key, self.raw_key.upper()]
        df = loader.query(sql, params)
        if df.empty and self.raw_key != self.model_key:
            df = loader.query(f"SELECT * FROM {table} WHERE model_key = ?", [self.raw_key])
        return df

    def _build_irf_cube(self) -> np.ndarray:
        """Mảng Theta[h, response, impulse] của IRF trực giao (Theta_h = Psi_h · P)"""
        cube = np.zeros((self.max_horizon + 1, len(self.variables), len(self.variables)))
        position = {key: i for i, key in enumerate(self.variables)}
        for row in self.irf.itertuples(index=False):
            cube[row.horizon, position[row.response_key], position[row.impulse_key]] = row.irf_value
        return cube

    def get_forecast_table(self, indicator_key: str | None = None) -> pd.DataFrame:
        """Dự báo h bước kèm dải 50/80/95% trên thang chuỗi dừng và mức điểm chỉ số"""
        frame = self.forecast.copy()
        if indicator_key:
            frame = frame[frame["indicator_key"] == indicator_key]
        return frame.sort_values(["indicator_key", "horizon"]).reset_index(drop=True)

    def get_granger_matrix(self, as_matrix: bool = False) -> pd.DataFrame:
        """Bảng Granger dạng long, hoặc ma trận p-value (hàng = cause, cột = effect) cho heatmap/mạng lưới"""
        if not as_matrix:
            return self.granger.copy()
        return self.granger.pivot(index="cause_key", columns="effect_key", values="p_value").reindex(
            index=self.variables, columns=self.variables
        )

    def get_fevd_table(self, response_key: str | None = None) -> pd.DataFrame:
        """Tỷ lệ phân rã phương sai sai số dự báo theo h"""
        frame = self.fevd.copy()
        target_col = "response_key" if "response_key" in frame.columns else "target_key"
        if response_key:
            frame = frame[frame[target_col] == response_key]
        return frame.sort_values([target_col, "horizon", "shock_key"]).reset_index(drop=True)

    def reconstruct_index_level(
        self,
        forecast_returns: pd.Series | np.ndarray | pd.DataFrame,
        baseline_level: float,
        indicator_key: str = "VNINDEX",
        cum_std: np.ndarray | None = None,
        ci_levels: tuple[float, ...] = (0.50, 0.80, 0.95),
    ) -> pd.DataFrame:
        """Quy đổi chuỗi lợi suất dự báo ngược về mức điểm chỉ số kèm dải tin cậy."""
        from scipy.stats import norm

        mode = LEVEL_RECONSTRUCTION_MODE.get(indicator_key, "log_return")
        if isinstance(forecast_returns, pd.DataFrame):
            rets = forecast_returns["point_forecast"].to_numpy()
            horizons = forecast_returns["horizon"].to_numpy()
        elif isinstance(forecast_returns, pd.Series):
            rets = forecast_returns.to_numpy()
            horizons = np.arange(1, len(rets) + 1)
        else:
            rets = np.asarray(forecast_returns)
            horizons = np.arange(1, len(rets) + 1)

        cum_r = np.cumsum(rets)
        if mode == "log_return":
            point_level = baseline_level * np.exp(cum_r)
        else:
            point_level = baseline_level + cum_r

        out = pd.DataFrame({
            "horizon": horizons,
            "forecast_return": rets,
            "cumulative_return": cum_r,
            "forecast_level": point_level,
        })

        if cum_std is not None and len(cum_std) >= len(rets):
            for level in ci_levels:
                pct = round(level * 100)
                z = norm.ppf(0.5 + level / 2)
                margin = z * cum_std[: len(rets)]
                if mode == "log_return":
                    out[f"lower_level_{pct}"] = baseline_level * np.exp(cum_r - margin)
                    out[f"upper_level_{pct}"] = baseline_level * np.exp(cum_r + margin)
                else:
                    out[f"lower_level_{pct}"] = point_level - margin
                    out[f"upper_level_{pct}"] = point_level + margin

        return out

    def simulate_shock(
        self,
        shock_variable: str,
        delta_shock: float,
        horizon: int = 12,
        input_unit: str = "stationary",
        baseline_levels: dict[str, float] | None = None,
    ) -> pd.DataFrame:
        """Phản ứng của mọi biến trước cú sốc làm shock_variable thay đổi delta_shock ngay kỳ 0.

        Response_h = Theta_h[:, j] · delta_shock / Theta_0[j, j]
        Nếu input_unit='percent', tự động quy đổi delta_shock sang log-return ln(1 + delta).
        """
        if shock_variable not in self.variables:
            raise ValueError(f"{shock_variable} không có trong mô hình {self.model_key}: {self.variables}")
        if not 0 <= horizon <= self.max_horizon:
            raise ValueError(f"horizon phải trong [0, {self.max_horizon}]")

        # Quy đổi phần trăm sang log-return nếu người dùng truyền input_unit="percent"
        actual_delta = delta_shock
        if input_unit == "percent":
            actual_delta = np.log(1.0 + float(delta_shock))

        j = self.variables.index(shock_variable)
        scale = actual_delta / self._irf_cube[0, j, j]
        responses = self._irf_cube[: horizon + 1, :, j] * scale
        frame = pd.DataFrame(responses, columns=self.variables)
        frame.insert(0, "horizon", range(horizon + 1))
        df_long = frame.melt(id_vars="horizon", var_name="indicator_key", value_name="response")

        # Tính phản ứng tích lũy (cumulative response)
        df_long["cumulative_response"] = df_long.groupby("indicator_key")["response"].cumsum()

        # Nếu có baseline_levels, tính quỹ đạo mức giá chỉ số sau cú sốc
        if baseline_levels:
            shocked_levels = []
            for row in df_long.itertuples(index=False):
                base = baseline_levels.get(row.indicator_key, 100.0)
                m = LEVEL_RECONSTRUCTION_MODE.get(row.indicator_key, "log_return")
                if m == "log_return":
                    shocked_levels.append(base * np.exp(row.cumulative_response))
                else:
                    shocked_levels.append(base + row.cumulative_response)
            df_long["shocked_level"] = shocked_levels

        return df_long
