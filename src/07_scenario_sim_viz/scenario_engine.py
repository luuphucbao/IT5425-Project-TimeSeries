"""Động cơ mô phỏng kịch bản What-if trên kết quả VAR của Phần 5.

Không huấn luyện lại mô hình khi người dùng kéo thanh trượt: nạp sẵn khối IRF trực giao
Theta[h, response, impulse] (= Psi_h · P) từ fact_irf một lần, mỗi lần mô phỏng chỉ là
một phép nhân ma trận trong RAM.

Cú sốc nhiều biến cùng lúc: tìm véc-tơ cú sốc cấu trúc eps sao cho tại kỳ 0 mỗi biến
được chọn thay đổi đúng bằng giá trị trên thanh trượt (Theta_0[S, S] · eps_S = target_S).
Vì Theta_0 là ma trận tam giác dưới (Cholesky), khối con Theta_0[S, S] cũng tam giác
dưới và khả nghịch. Với một biến, công thức trùng với VARAnalyticsService.simulate_shock.

Kịch bản Fed: FEDFUNDS là biến ngoại sinh của mô hình tháng nên không có trong IRF.
FedPathSimulator ước lượng lại đúng mô hình tháng bằng hàm của Phần 5 rồi truyền đường
đi ΔFEDFUNDS vào exog_future; tác động = dự báo có kịch bản − dự báo cơ sở (ΔFEDFUNDS = 0).
"""

from __future__ import annotations
import sys
import numpy as np
import pandas as pd
from config_p7 import (
    DATA_ENGINEERING_DIR,
    FAN_CI_LEVELS,
    FED_PATH_SLIDER,
    SHOCK_SLIDERS,
    TARGET_INDICATOR,
    VAR_DIR,
)

for _path in (DATA_ENGINEERING_DIR, VAR_DIR):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from var_service import VARAnalyticsService  # noqa: E402


P5_TABLES = ("fact_irf", "fact_var_forecast", "fact_granger_causality", "fact_fevd")


def missing_p5_tables(db_path=None) -> list[str]:
    '''Các bảng kết quả của Phần 5 chưa có trong Gold (rỗng nghĩa là đủ điều kiện chạy Phần 7)'''
    from data_loader import DataLoader

    with DataLoader(db_path=db_path) as loader:
        tables = set(loader.query("SELECT table_name FROM information_schema.tables")["table_name"])
    return [table for table in P5_TABLES if table not in tables]


def to_model_units(value: float, unit: str) -> float:
    '''Đổi giá trị người dùng nhập trên thanh trượt sang đơn vị chuỗi dừng của Phần 3'''
    if unit == "pct":
        if value <= -100:
            raise ValueError("Mức giảm giá phải lớn hơn -100%")
        return float(np.log1p(value / 100))
    if unit == "log_pp":
        return value / 100
    if unit in ("pp", "points"):
        return float(value)
    raise ValueError(f"Đơn vị không hỗ trợ: {unit}")


def cumulative_pct(log_returns: np.ndarray) -> np.ndarray:
    '''Tác động lũy kế lên mức giá (%) từ chuỗi log return từng kỳ'''
    return np.expm1(np.cumsum(log_returns, axis=0)) * 100


def absorption_horizon(responses: np.ndarray, horizons=None, tolerance: float = 0.05) -> int | None:
    '''Kỳ đầu tiên mà từ đó trở đi |phản ứng| luôn dưới tolerance × đỉnh: thời gian hấp thụ cú sốc.
    horizons là nhãn kỳ tương ứng với responses (mặc định 0, 1, 2, ...; kịch bản Fed bắt đầu từ 1).
    None khi phản ứng bằng 0 hoặc chưa tắt trong khung dự báo.'''
    magnitude = np.abs(np.asarray(responses, dtype=float))
    labels = np.arange(magnitude.size) if horizons is None else np.asarray(horizons)
    peak = magnitude.max() if magnitude.size else 0.0
    if peak == 0:
        return None
    above = np.nonzero(magnitude >= tolerance * peak)[0]
    last = int(above[-1])
    return int(labels[last + 1]) if last + 1 < magnitude.size else None


def build_irf_cube(irf: pd.DataFrame, variables: list[str]) -> np.ndarray:
    '''Khối Theta[h, response, impulse] từ bảng fact_irf dạng long'''
    position = {key: i for i, key in enumerate(variables)}
    max_horizon = int(irf["horizon"].max())
    cube = np.zeros((max_horizon + 1, len(variables), len(variables)))
    for row in irf.itertuples(index=False):
        cube[row.horizon, position[row.response_key], position[row.impulse_key]] = row.irf_value
    return cube


class ScenarioEngine:
    '''Mô phỏng cú sốc trên một mô hình VAR của Phần 5 (daily_market hoặc monthly_macro)'''

    def __init__(self, model_key: str = "daily_market", db_path=None, service=None, history=None):
        self.service = service if service is not None else VARAnalyticsService(model_key, db_path)
        self.model_key = self.service.model_key
        self.variables = list(self.service.variables)
        self.max_horizon = int(self.service.max_horizon)
        self.theta = build_irf_cube(self.service.irf, self.variables)
        self.forecast = self.service.forecast
        self.sliders = SHOCK_SLIDERS.get(self.model_key, {})
        self._db_path = db_path
        self._history = history

    # Đầu vào

    def to_model_shocks(self, shocks: dict[str, float]) -> dict[str, float]:
        '''Đổi {biến: giá trị thanh trượt} sang đơn vị mô hình, bỏ các biến bằng 0'''
        converted = {}
        for key, value in shocks.items():
            if key not in self.variables:
                raise ValueError(f"{key} không có trong mô hình {self.model_key}: {self.variables}")
            if value == 0:
                continue
            unit = self.sliders.get(key, {}).get("unit", "pct")
            converted[key] = to_model_units(value, unit)
        return converted

    def structural_shocks(self, model_shocks: dict[str, float]) -> np.ndarray:
        '''Véc-tơ cú sốc cấu trúc eps để tác động tức thời lên các biến được chọn đúng bằng mục tiêu'''
        eps = np.zeros(len(self.variables))
        if not model_shocks:
            return eps
        idx = sorted(self.variables.index(key) for key in model_shocks)
        target = np.array([model_shocks[self.variables[i]] for i in idx])
        block = self.theta[0][np.ix_(idx, idx)]
        eps[idx] = np.linalg.solve(block, target)
        return eps

    # Mô phỏng

    def simulate(self, shocks: dict[str, float], horizon: int | None = None, in_model_units: bool = False) -> pd.DataFrame:
        '''Phản ứng của mọi biến theo h = 0..horizon.
        Cột: horizon, indicator_key, response (đơn vị chuỗi dừng), cumulative (tổng dồn),
        cumulative_pct (tác động lũy kế lên mức giá, chỉ có nghĩa với chuỗi log return)'''
        horizon = self.max_horizon if horizon is None else horizon
        if not 0 <= horizon <= self.max_horizon:
            raise ValueError(f"horizon phải trong [0, {self.max_horizon}]")
        model_shocks = dict(shocks) if in_model_units else self.to_model_shocks(shocks)
        for key in model_shocks:
            if key not in self.variables:
                raise ValueError(f"{key} không có trong mô hình {self.model_key}: {self.variables}")
        eps = self.structural_shocks(model_shocks)
        responses = self.theta[: horizon + 1] @ eps
        wide = pd.DataFrame(responses, columns=self.variables)
        frames = []
        for key in self.variables:
            values = wide[key].to_numpy()
            frames.append(pd.DataFrame({
                "horizon": np.arange(horizon + 1),
                "indicator_key": key,
                "response": values,
                "cumulative": np.cumsum(values),
                "cumulative_pct": cumulative_pct(values),
            }))
        return pd.concat(frames, ignore_index=True)

    def scenario_forecast(self, shocks: dict[str, float], indicator_key: str = TARGET_INDICATOR) -> pd.DataFrame:
        '''Fan Chart động: dự báo cơ sở của Phần 5 cộng phản ứng cú sốc.
        Cú sốc xảy ra ở kỳ dự báo đầu tiên, nên kỳ dự báo h nhận phản ứng IRF tại h - 1.
        Mô hình tuyến tính nên cú sốc xác định chỉ dịch chuyển dải tin cậy, không đổi độ rộng.'''
        base = self.forecast[self.forecast["indicator_key"] == indicator_key].sort_values("horizon")
        if base.empty:
            raise ValueError(f"Không có dự báo cho {indicator_key} trong {self.model_key}")
        response = self.simulate(shocks)
        response = response[response["indicator_key"] == indicator_key].set_index("horizon")["response"]
        shift = response.reindex(base["horizon"].to_numpy() - 1, fill_value=0.0).to_numpy()

        frame = pd.DataFrame({
            "horizon": base["horizon"].to_numpy(),
            "baseline": base["point_forecast"].to_numpy(),
            "scenario": base["point_forecast"].to_numpy() + shift,
            "shift": shift,
        })
        for level in FAN_CI_LEVELS:
            pct = round(level * 100)
            frame[f"lower_{pct}"] = base[f"lower_{pct}"].to_numpy() + shift
            frame[f"upper_{pct}"] = base[f"upper_{pct}"].to_numpy() + shift
        return frame

    def compare_scenarios(self, scenarios: dict[str, dict], indicator_key: str = TARGET_INDICATOR) -> pd.DataFrame:
        '''Tác động lũy kế lên indicator_key của nhiều kịch bản: scenario, label, horizon, cumulative_pct'''
        frames = []
        for key, spec in scenarios.items():
            result = self.simulate(spec["shocks"])
            result = result[result["indicator_key"] == indicator_key]
            frames.append(pd.DataFrame({
                "scenario": key,
                "label": spec.get("label", key),
                "horizon": result["horizon"].to_numpy(),
                "cumulative_pct": result["cumulative_pct"].to_numpy(),
            }))
        return pd.concat(frames, ignore_index=True)

    # Cảnh báo ngoài vùng lịch sử

    def historical_range(self) -> pd.DataFrame:
        '''Độ lệch nhỏ nhất / lớn nhất so với trung bình của mỗi biến trong đúng ma trận ước lượng của Phần 5.
        Cú sốc là độ lệch khỏi đường cơ sở, nên so với độ lệch khỏi trung bình chứ không với giá trị của chuỗi:
        với chuỗi lợi suất (trung bình ~0) hai cách gần như trùng nhau, còn INDPRO được Phần 3 giữ ở mức gốc
        (~85-104 điểm) thì chỉ có so độ lệch mới đúng.'''
        if self._history is None:
            from data_loader import DataLoader
            from data_prep import build_model_input

            with DataLoader(db_path=self._db_path) as loader:
                endog = build_model_input(self.model_key, loader)["endog"]
            deviation = endog - endog.mean()
            self._history = pd.DataFrame({"min": deviation.min(), "max": deviation.max()})
        return self._history

    def out_of_history(self, shocks: dict[str, float]) -> list[str]:
        '''Các biến có cú sốc vượt mọi biến động một kỳ từng quan sát (mô hình tuyến tính kém tin cậy ở đó)'''
        history = self.historical_range()
        flagged = []
        for key, value in self.to_model_shocks(shocks).items():
            if not history.loc[key, "min"] <= value <= history.loc[key, "max"]:
                flagged.append(key)
        return flagged


class FedPathSimulator:
    '''Kịch bản Fed thay đổi lãi suất trên mô hình tháng (ΔFEDFUNDS là biến ngoại sinh)'''

    EXOG_KEY = "FEDFUNDS"

    def __init__(self, db_path=None, model_input=None):
        from data_loader import DataLoader
        from data_prep import build_model_input
        from var_model import fit_best_var

        if model_input is None:
            with DataLoader(db_path=db_path) as loader:
                model_input = build_model_input("monthly_macro", loader)
        exog = model_input["exog"]
        if exog is None or self.EXOG_KEY not in exog.columns:
            raise ValueError("Mô hình tháng không có biến ngoại sinh FEDFUNDS")
        self.results, self.lag_info = fit_best_var(model_input["endog"], model_input["config"]["maxlags"], exog)
        self.exog_columns = list(exog.columns)
        self.variables = list(self.results.names)
        self.max_horizon = int(model_input["config"]["horizon"])

    def fed_path(self, total_pp: float, months: int = FED_PATH_SLIDER["months"], horizon: int | None = None) -> np.ndarray:
        '''Đường đi ΔFEDFUNDS: chia đều total_pp cho `months` tháng đầu, sau đó giữ nguyên'''
        horizon = self.max_horizon if horizon is None else horizon
        if months < 1:
            raise ValueError("Số tháng điều chỉnh phải >= 1")
        path = np.zeros(horizon)
        path[: min(months, horizon)] = total_pp / months
        return path

    def simulate(self, total_pp: float, months: int = FED_PATH_SLIDER["months"], horizon: int | None = None) -> pd.DataFrame:
        '''Tác động của kịch bản lên mọi biến nội sinh theo tháng h = 1..horizon (cùng cột với ScenarioEngine.simulate)'''
        horizon = self.max_horizon if horizon is None else horizon
        last_obs = self.results.endog[-self.results.k_ar:]
        base_exog = np.zeros((horizon, len(self.exog_columns)))
        shock_exog = base_exog.copy()
        shock_exog[:, self.exog_columns.index(self.EXOG_KEY)] = self.fed_path(total_pp, months, horizon)
        effect = (self.results.forecast(last_obs, steps=horizon, exog_future=shock_exog)
                  - self.results.forecast(last_obs, steps=horizon, exog_future=base_exog))
        frames = []
        for i, key in enumerate(self.variables):
            values = effect[:, i]
            frames.append(pd.DataFrame({
                "horizon": np.arange(1, horizon + 1),
                "indicator_key": key,
                "response": values,
                "cumulative": np.cumsum(values),
                "cumulative_pct": cumulative_pct(values),
            }))
        return pd.concat(frames, ignore_index=True)
