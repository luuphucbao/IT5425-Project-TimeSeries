"""Biểu đồ Phần 5 (matplotlib, PNG 300 DPI) theo chuẩn Tufte/Wilke: luôn hiển thị bất định."""

from __future__ import annotations
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import TwoSlopeNorm  # noqa: E402

NAVY = "#102C57"
ACCENT = "#D97706"
MUTED = "#94A3B8"
FAN_ALPHAS = {95: 0.15, 80: 0.30, 50: 0.50}
QUALITATIVE = ["#102C57", "#D97706", "#0284C7", "#00A86B", "#D32F2F"]
DPI = 300
LABEL_GAP = 4

def _tufte(ax) -> None:
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(alpha=0.2, linewidth=0.6)
    ax.tick_params(length=0)

def plot_fan_chart(history: pd.Series, forecast: pd.DataFrame, indicator_key: str, unit: str) -> plt.Figure:
    '''Fan chart: lịch sử gần nhất + dự báo điểm và 3 dải 95/80/50% đậm dần vào tâm.'''
    fig, ax = plt.subplots(figsize=(9, 4.5))
    steps = forecast["horizon"].to_numpy()
    hist_x = np.arange(-len(history) + 1, 1)

    ax.plot(hist_x, history.to_numpy(), color=MUTED, linewidth=1)
    for level, alpha in FAN_ALPHAS.items():
        lower = np.r_[history.iloc[-1], forecast[f"lower_{level}"]]
        upper = np.r_[history.iloc[-1], forecast[f"upper_{level}"]]
        ax.fill_between(np.r_[0, steps], lower, upper, color=NAVY, alpha=alpha, linewidth=0)
        ax.text(steps[-1] + 0.3, upper[-1], f"{level}%", va="center", fontsize=8, color=NAVY)
    ax.plot(np.r_[0, steps], np.r_[history.iloc[-1], forecast["point_forecast"]], color=NAVY, linewidth=1.8)

    ax.axvline(0, color=ACCENT, linewidth=1, linestyle="--")
    origin = pd.Timestamp(forecast["origin_date"].iloc[0]).date()
    ax.text(0.2, ax.get_ylim()[1], f"Gốc dự báo {origin}", color=ACCENT, fontsize=8, va="top")
    ax.set_title(f"Fan Chart dự báo {indicator_key}: dải tin cậy 50/80/95%", loc="left", fontsize=11)
    ax.set_xlabel("Số kỳ so với gốc dự báo")
    ax.set_ylabel(unit)
    _tufte(ax)
    fig.tight_layout()
    return fig

'''FEVD và Granger Heatmap'''
def plot_fevd_stacked_area(fevd: pd.DataFrame, response_key: str) -> plt.Figure:
    '''Diện tích xếp chồng 100% theo h, gán nhãn trực tiếp tỷ lệ ở bước cuối'''
    table = fevd[fevd["response_key"] == response_key].pivot(index="horizon", columns="shock_key", values="variance_share")
    shocks = list(dict.fromkeys(fevd["shock_key"]))
    table = table[shocks] * 100

    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.stackplot(table.index, table.T.to_numpy(), colors=QUALITATIVE[: len(shocks)], alpha=0.85, linewidth=0)

    last = table.iloc[-1]
    positions = list(last.cumsum() - last / 2)
    for k in range(1, len(positions)):
        positions[k] = max(positions[k], positions[k - 1] + LABEL_GAP)
    for shock, y in zip(shocks, positions):
        ax.text(table.index[-1] + 0.2, y, f"{shock} {last[shock]:.1f}%", va="center", fontsize=8)

    ax.set_xlim(table.index[0], table.index[-1])
    ax.set_ylim(0, 100)
    ax.set_title(f"FEVD: nguồn gốc biến động dự báo của {response_key}", loc="left", fontsize=11)
    ax.set_xlabel("Chân trời dự báo h")
    ax.set_ylabel("% phương sai sai số dự báo")
    _tufte(ax)
    fig.tight_layout()
    return fig


def plot_granger_heatmap(granger_matrix: pd.DataFrame, alpha: float = 0.05) -> plt.Figure:
    '''Heatmap p-value (hàng = cause, cột = effect), Coolwarm phân kỳ quanh alpha, sao * / **'''
    values = granger_matrix.to_numpy(dtype=float)
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    norm = TwoSlopeNorm(vmin=0.0, vcenter=alpha, vmax=1.0)
    image = ax.imshow(np.ma.masked_invalid(values), cmap="coolwarm_r", norm=norm)

    for i in range(values.shape[0]):
        for j in range(values.shape[1]):
            if np.isnan(values[i, j]):
                continue
            stars = "**" if values[i, j] < 0.01 else "*" if values[i, j] < alpha else ""
            ax.text(j, i, f"{values[i, j]:.3f}{stars}", ha="center", va="center", fontsize=8)

    ax.set_xticks(range(len(granger_matrix.columns)), granger_matrix.columns, rotation=30)
    ax.set_yticks(range(len(granger_matrix.index)), granger_matrix.index)
    ax.set_xlabel("Biến bị tác động (effect)")
    ax.set_ylabel("Biến nguyên nhân (cause)")
    ax.set_title("Ma trận p-value nhân quả Granger (* p<0.05, ** p<0.01)", loc="left", fontsize=11)
    ax.spines[:].set_visible(False)
    fig.colorbar(image, ax=ax, shrink=0.8, label="p-value")
    fig.tight_layout()
    return fig

'''IRF, unit circle và lưu ảnh'''
def plot_irf_grid(irf: pd.DataFrame, response_key: str) -> plt.Figure:
    '''Phản ứng của response_key trước cú sốc 1 độ lệch chuẩn từ từng biến: chung trục hoành, đường 0, dải ±1.96SE.'''
    impulses = list(dict.fromkeys(irf["impulse_key"]))
    fig, axes = plt.subplots(1, len(impulses), figsize=(3 * len(impulses), 3.2), sharex=True)
    for ax, impulse in zip(axes, impulses):
        data = irf[(irf["impulse_key"] == impulse) & (irf["response_key"] == response_key)].sort_values("horizon")
        ax.fill_between(data["horizon"], data["lower_ci"], data["upper_ci"], color=NAVY, alpha=0.2, linewidth=0)
        ax.plot(data["horizon"], data["irf_value"], color=NAVY, linewidth=1.6)
        ax.axhline(0, color=ACCENT, linewidth=0.8)
        ax.set_title(f"Sốc {impulse}", fontsize=9)
        _tufte(ax)
    axes[0].set_ylabel(f"Phản ứng của {response_key}")
    fig.supxlabel("Số kỳ sau cú sốc h", fontsize=9)
    fig.suptitle(f"Hàm phản ứng xung lực trực giao (Cholesky) của {response_key}", x=0.01, ha="left", fontsize=11)
    fig.tight_layout()
    return fig


def plot_unit_circle(eigenvalues: np.ndarray) -> plt.Figure:
    '''Trị riêng ma trận đồng hành trên mặt phẳng phức; ổn định khi tất cả nằm trong vòng tròn đơn vị.'''
    fig, ax = plt.subplots(figsize=(5, 5))
    theta = np.linspace(0, 2 * np.pi, 400)
    ax.plot(np.cos(theta), np.sin(theta), color=MUTED, linewidth=1)
    ax.scatter(eigenvalues.real, eigenvalues.imag, color=NAVY, s=25, zorder=3)
    ax.axhline(0, color=MUTED, linewidth=0.5)
    ax.axvline(0, color=MUTED, linewidth=0.5)
    ax.set_aspect("equal")
    ax.set_xlim(-1.15, 1.15)
    ax.set_ylim(-1.15, 1.15)
    ax.set_xlabel("Phần thực")
    ax.set_ylabel("Phần ảo")
    ax.set_title(f"Unit Circle: max |λ| = {np.abs(eigenvalues).max():.3f}", loc="left", fontsize=11)
    _tufte(ax)
    fig.tight_layout()
    return fig


def save_png(fig: plt.Figure, out_dir: Path, filename: str) -> Path:
    '''Lưu PNG 300 DPI vào thư mục figures của Phần 5 rồi giải phóng bộ nhớ.'''
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / filename
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    return path

