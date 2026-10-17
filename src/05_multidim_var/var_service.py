"""SDK dịch vụ phân tích VAR cho Phần 7 (What-if) và Phần 8 (Dashboard).

Đọc kết quả đã lưu trong Gold cho các bảng tra cứu; giữ ma trận phản ứng Psi_h
trong RAM để simulate_shock chạy tức thời mà không cần huấn luyện lại.
"""

from __future__ import annotations
import sys
import numpy as np
import pandas as pd
from config_p5 import DATA_ENGINEERING_DIR

if str(DATA_ENGINEERING_DIR) not in sys.path:
    sys.path.insert(0, str(DATA_ENGINEERING_DIR))

from data_loader import DataLoader  # noqa: E402

class VARAnalyticsService:
    def __init__(self, model_key: str = "daily_market", db_path=None):
        self.model_key = model_key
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
        return loader.query(f"SELECT * FROM {table} WHERE model_key = ?", [self.model_key])

    def _build_irf_cube(self) -> np.ndarray:
        '''Mảng Theta[h, response, impulse] của IRF trực giao (Theta_h = Psi_h · P)'''
        cube = np.zeros((self.max_horizon + 1, len(self.variables), len(self.variables)))
        position = {key: i for i, key in enumerate(self.variables)}
        for row in self.irf.itertuples(index = False):
            cube[row.horizon, position[row.response_key], position[row.impulse_key]] = row.irf_value
        return cube

    def get_forecast_table(self, indicator_key: str | None = None) -> pd.DataFrame:
        '''Dự báo h bước kèm dải 50/80/95%'''
        frame = self.forecast
        if indicator_key:
            frame = frame[frame["indicator_key"] == indicator_key]
        return frame.sort_values(["indicator_key", "horizon"]).reset_index(drop=True)

    def get_granger_matrix(self, as_matrix: bool = False) -> pd.DataFrame:
        '''Bảng Granger dạng long, hoặc ma trận p-value (hàng = cause, cột = effect) cho heatmap/mạng lưới'''
        if not as_matrix:
            return self.granger.copy()
        return self.granger.pivot(index="cause_key", columns="effect_key", values="p_value").reindex(
            index = self.variables, columns=self.variables
        )

    def get_fevd_table(self, response_key: str | None = None) -> pd.DataFrame:
        '''Tỷ lệ phân rã phương sai sai số dự báo theo h'''
        frame = self.fevd
        if response_key:
            frame = frame[frame["response_key"] == response_key]
        return frame.sort_values(["response_key", "horizon", "shock_key"]).reset_index(drop=True)

    def simulate_shock(self, shock_variable: str, delta_shock: float, horizon: int = 12) -> pd.DataFrame:
        '''Phản ứng của mọi biến trước cú sốc làm shock_variable thay đổi delta_shock ngay kỳ 0.
        Response_h = Theta_h[:, j] · delta_shock / Theta_0[j, j] (cú sốc Cholesky thứ j được co giãn để tác động tức thời lên chính biến j đúng bằng delta_shock).'''
        if shock_variable not in self.variables:
            raise ValueError(f"{shock_variable} không có trong mô hình {self.model_key}: {self.variables}")
        if not 0 <= horizon <= self.max_horizon:
            raise ValueError(f"horizon phải trong [0, {self.max_horizon}]")
        j = self.variables.index(shock_variable)
        scale = delta_shock/self._irf_cube[0,j,j]
        responses = self._irf_cube[:horizon + 1, :, j] * scale
        frame = pd.DataFrame(responses, columns=self.variables)
        frame.insert(0, "horizon", range(horizon + 1))
        return frame.melt(id_vars="horizon", var_name="indicator_key", value_name="response")
    


    