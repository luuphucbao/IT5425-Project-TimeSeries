# ==============================================================================
# TỆP: src/01_data_engineering/benchmark_olap.py
# PHÂN HỆ: Phần 1 — Kỹ nghệ Dữ liệu & Kiến trúc Lambda
# PHỤ TRÁCH: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Đo hiệu năng truy vấn OLAP trên DuckDB Gold và Parquet phân vùng Hive.
# ==============================================================================
# benchmark_olap.py - đo lường hiệu năng thực nghiệm đa chiều: DuckDB vs SQLite vs Pandas
# Nhóm 8 - IT5425
# Mục đích: Lấy số liệu thực nghiệm và xuất biểu đồ 300 DPI đưa vào Mục 2.1 của Báo cáo

import sys
import time
import tracemalloc
import sqlite3
from pathlib import Path
import pandas as pd
import duckdb
import matplotlib.pyplot as plt
import numpy as np

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

try:
    from .config import (
        PROJECT_ROOT,
        DUCKDB_DATABASE_PATH,
        SILVER_DIR,
        BRONZE_DIR,
        GOLD_DIR,
    )
except (ImportError, ValueError):
    from config import (
        PROJECT_ROOT,
        DUCKDB_DATABASE_PATH,
        SILVER_DIR,
        BRONZE_DIR,
        GOLD_DIR,
    )

FIGURES_DIR = PROJECT_ROOT / "deliverables" / "figures" / "01_data_engineering"
FIGURES_DIR.mkdir(parents=True, exist_ok=True)


def setup_sqlite_benchmark_db(duckdb_con, sqlite_path):
    """Khởi tạo CSDL SQLite đối chứng từ dữ liệu DuckDB Gold và tạo chỉ mục cho bảng Fact."""
    if sqlite_path.exists():
        sqlite_path.unlink()

    sqlite_con = sqlite3.connect(str(sqlite_path))
    cur = sqlite_con.cursor()

    df_date = duckdb_con.execute("SELECT * FROM dim_date;").df()
    df_date.to_sql("dim_date", sqlite_con, index=False, if_exists="replace")

    df_fact = duckdb_con.execute("SELECT * FROM fact_timeseries;").df()
    df_fact.to_sql("fact_timeseries", sqlite_con, index=False, if_exists="replace")

    cur.execute("CREATE INDEX IF NOT EXISTS idx_fact_date ON fact_timeseries(date_key);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_fact_ind ON fact_timeseries(indicator_key);")
    sqlite_con.commit()

    return sqlite_con, df_fact, df_date


def measure_time(func, iterations=10):
    """Đo thời gian thực thi trung bình (ms) của hàm sau một lượt chạy làm nóng (warmup)."""
    func()  # Chạy làm nóng (warmup)
    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        func()
        end = time.perf_counter()
        times.append((end - start) * 1000.0)  # ms
    return sum(times) / len(times)


def measure_memory(func):
    """Đo mức tiêu thụ bộ nhớ RAM đỉnh (Peak MB) của hàm bằng tracemalloc."""
    tracemalloc.start()
    func()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return max(peak / (1024.0 * 1024.0), 0.05)  # RAM đỉnh (MB)


def export_figures(results_df, storage_df, memory_data, pruning_data):
    """Xuất 2 biểu đồ thực nghiệm 300 DPI theo chuẩn học thuật (Wilke / Tufte style)."""
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.size": 10,
        "axes.edgecolor": "#cccccc",
        "axes.linewidth": 0.8,
        "grid.color": "#ebebeb",
        "grid.linestyle": "--",
    })

    # =========================================================================
    # HÌNH 1: BENCHMARK 3 PANEL (THỜI GIAN TRUY VẤN, DUNG LƯỢNG, RAM ĐỈNH)
    # =========================================================================
    fig, axes = plt.subplots(1, 3, figsize=(16, 5), dpi=300)

    # Panel 1: Query Time (ms)
    queries = ["Q1: Aggregation", "Q2: Star Join", "Q3: Monthly Filter"]
    duck_times = results_df["DuckDB (ms)"].values
    sqlite_times = results_df["SQLite (ms)"].values
    pandas_times = results_df["Pandas in-mem (ms)"].values

    x = np.arange(len(queries))
    width = 0.25

    rects1 = axes[0].bar(x - width, duck_times, width, label="DuckDB OLAP", color="#1f77b4")
    rects2 = axes[0].bar(x, sqlite_times, width, label="SQLite", color="#ff7f0e")
    rects3 = axes[0].bar(x + width, pandas_times, width, label="Pandas (in-mem)", color="#2ca02c")

    axes[0].set_ylabel("Thoi gian thuc thi (ms)")
    axes[0].set_title("A. Thoi Gian Truy Van (Execution Time)", fontweight="bold", pad=12)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(queries, rotation=15, ha="right")
    axes[0].legend(frameon=True, facecolor="white", edgecolor="#e0e0e0")
    axes[0].grid(axis="y", alpha=0.7)
    axes[0].spines["top"].set_visible(False)
    axes[0].spines["right"].set_visible(False)

    for rect in rects1:
        h = rect.get_height()
        axes[0].annotate(f"{h:.1f}", xy=(rect.get_x() + rect.get_width() / 2, h),
                         xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=8)

    # Panel 2: Storage Size (KB)
    formats = storage_df["Dinh dang / He thong"].values
    sizes = storage_df["Dung luong (KB)"].values
    colors_storage = ["#7f7f7f", "#ff7f0e", "#2ca02c", "#1f77b4"]

    bars2 = axes[1].bar(range(len(formats)), sizes, color=colors_storage, width=0.55)
    axes[1].set_ylabel("Dung luong tep tren dia (KB)")
    axes[1].set_title("B. Dung Luong Luu Tru (Storage Footprint)", fontweight="bold", pad=12)
    axes[1].set_xticks(range(len(formats)))
    axes[1].set_xticklabels(formats, rotation=20, ha="right")
    axes[1].grid(axis="y", alpha=0.7)
    axes[1].spines["top"].set_visible(False)
    axes[1].spines["right"].set_visible(False)

    for bar in bars2:
        h = bar.get_height()
        axes[1].annotate(f"{h:.0f} KB", xy=(bar.get_x() + bar.get_width() / 2, h),
                         xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=8)

    # Panel 3: Memory Footprint (MB)
    mem_engines = list(memory_data.keys())
    mem_values = list(memory_data.values())
    colors_mem = ["#1f77b4", "#ff7f0e", "#2ca02c"]

    bars3 = axes[2].bar(range(len(mem_engines)), mem_values, color=colors_mem, width=0.5)
    axes[2].set_ylabel("Bo nho RAM dinh (MB)")
    axes[2].set_title("C. Muc Tieu Thu Bo Nho (Peak RAM Allocation)", fontweight="bold", pad=12)
    axes[2].set_xticks(range(len(mem_engines)))
    axes[2].set_xticklabels(mem_engines, rotation=15, ha="right")
    axes[2].grid(axis="y", alpha=0.7)
    axes[2].spines["top"].set_visible(False)
    axes[2].spines["right"].set_visible(False)

    for bar in bars3:
        h = bar.get_height()
        axes[2].annotate(f"{h:.2f} MB", xy=(bar.get_x() + bar.get_width() / 2, h),
                         xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=8)

    fig.tight_layout()
    out_fig1 = FIGURES_DIR / "p01_olap_benchmark_3metrics.png"
    fig.savefig(out_fig1, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"   [XUAT HINH] Da luu bieu do 300 DPI: {out_fig1.name}")

    # =========================================================================
    # HÌNH 2: BENCHMARK PARTITION PRUNING & ASOF JOIN
    # =========================================================================
    fig2, (ax_p, ax_a) = plt.subplots(1, 2, figsize=(11, 4.5), dpi=300)

    # Subplot 1: Partition Pruning
    prune_labels = ["Scan Toan Bo (110 Partitions)", "Partition Pruning (1 Year)"]
    prune_times = [pruning_data["t_full_scan"], pruning_data["t_pruned"]]
    colors_prune = ["#d62728", "#2ca02c"]

    bars_p = ax_p.bar(prune_labels, prune_times, color=colors_prune, width=0.45)
    ax_p.set_ylabel("Thoi gian quet I/O (ms)")
    ax_p.set_title("A. Hieu Qua Partition Pruning (Hive Parquet)", fontweight="bold", pad=10)
    ax_p.grid(axis="y", alpha=0.7)
    ax_p.spines["top"].set_visible(False)
    ax_p.spines["right"].set_visible(False)

    for bar in bars_p:
        h = bar.get_height()
        ax_p.annotate(f"{h:.2f} ms", xy=(bar.get_x() + bar.get_width() / 2, h),
                      xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=9, fontweight="bold")

    pct_saved = ((pruning_data["t_full_scan"] - pruning_data["t_pruned"]) / max(pruning_data["t_full_scan"], 0.001)) * 100
    ax_p.text(0.5, 0.85, f"Tiet kiem ~{pct_saved:.1f}% I/O", transform=ax_p.transAxes,
              ha="center", bbox=dict(boxstyle="round,pad=0.3", fc="#d4edda", ec="#c3e6cb"), fontsize=9)

    # Subplot 2: ASOF JOIN: Pipeline đầy đủ khớp 5 chuỗi vĩ mô
    asof_labels = ["DuckDB Vectorized ASOF\n(5 Joins + Views)", "Pandas merge_asof\n(5 Joins Loop)"]
    asof_times = [pruning_data["t_duck_asof"], pruning_data["t_pd_asof"]]
    colors_asof = ["#1f77b4", "#ff7f0e"]

    bars_a = ax_a.bar(asof_labels, asof_times, color=colors_asof, width=0.45)
    ax_a.set_ylabel("Thoi gian khop da tan so (ms)")
    ax_a.set_title("B. Khop Noi Da Tan So (5 Chuoi Vi Mo)", fontweight="bold", pad=10)
    ax_a.grid(axis="y", alpha=0.7)
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)

    for bar in bars_a:
        h = bar.get_height()
        ax_a.annotate(f"{h:.2f} ms", xy=(bar.get_x() + bar.get_width() / 2, h),
                      xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=9, fontweight="bold")

    speedup = pruning_data["t_pd_asof"] / max(pruning_data["t_duck_asof"], 0.001)
    if speedup >= 1.0:
        box_text = f"DuckDB nhanh hon {speedup:.1f}x"
        box_fc, box_ec = "#cce5ff", "#b8daff"
    else:
        box_text = f"Pandas nhanh hon {(1.0/speedup):.1f}x (du lieu nho in-mem)"
        box_fc, box_ec = "#fff3cd", "#ffeeba"

    ax_a.text(0.5, 0.85, box_text, transform=ax_a.transAxes,
              ha="center", bbox=dict(boxstyle="round,pad=0.3", fc=box_fc, ec=box_ec), fontsize=9)

    fig2.tight_layout()
    out_fig2 = FIGURES_DIR / "p01_partition_pruning_asof.png"
    fig2.savefig(out_fig2, dpi=300, bbox_inches="tight")
    plt.close(fig2)
    print(f"   [XUAT HINH] Da luu bieu do 300 DPI: {out_fig2.name}")


def run_benchmark():
    """
    Chạy toàn bộ kịch bản benchmark OLAP giữa DuckDB, SQLite và Pandas.
    Đo dung lượng lưu trữ, thời gian truy vấn, RAM đỉnh, Partition Pruning, ASOF JOIN và xuất biểu đồ.
    """
    print("=" * 70)
    print("CHUONG TRINH BENCHMARK THUC NGHIEM DA CHIEU: DUCKDB vs SQLITE vs PANDAS")
    print("Nhóm 8 - IT5425 | Xuat bieu do 300 DPI dua vao Muc 2.1 Bao cao")
    print("=" * 70)

    if not DUCKDB_DATABASE_PATH.exists():
        print(f"[Loi] Chua tim thay CSDL DuckDB tai: {DUCKDB_DATABASE_PATH}")
        print("Vui long chay 'python src/01_data_engineering/build_lakehouse.py' truoc!")
        return

    duck_con = duckdb.connect(str(DUCKDB_DATABASE_PATH), read_only=True)
    sqlite_path = GOLD_DIR / "benchmark_temp.sqlite"
    print("\n-> Dang khoi tao CSDL SQLite doi chung...")
    sqlite_con, df_fact, df_date = setup_sqlite_benchmark_db(duck_con, sqlite_path)
    print("   [OK] Da nap du lieu vao SQLite benchmark_temp.sqlite")

    df_merged = df_fact.merge(df_date, on="date_key", how="inner")

    # 1. DUNG LƯỢNG LƯU TRỮ
    print("\n" + "-" * 70)
    print("PHAN 1: SO SANH DUNG LUONG LUU TRU & TY LE NEN")
    print("-" * 70)

    bronze_files = list(BRONZE_DIR.glob("*.csv"))
    csv_size_kb = sum(f.stat().st_size for f in bronze_files) / 1024.0
    sqlite_size_kb = sqlite_path.stat().st_size / 1024.0
    silver_files = list(SILVER_DIR.glob("*.parquet"))
    parquet_size_kb = sum(f.stat().st_size for f in silver_files) / 1024.0
    duckdb_size_kb = DUCKDB_DATABASE_PATH.stat().st_size / 1024.0

    storage_df = pd.DataFrame([
        {"Dinh dang / He thong": "CSV Raw (Bronze)", "Dung luong (KB)": round(csv_size_kb, 1), "Ty le so voi CSV": "100.0%"},
        {"Dinh dang / He thong": "SQLite Database", "Dung luong (KB)": round(sqlite_size_kb, 1), "Ty le so voi CSV": f"{sqlite_size_kb / csv_size_kb * 100:.1f}%"},
        {"Dinh dang / He thong": "Apache Parquet (Silver)", "Dung luong (KB)": round(parquet_size_kb, 1), "Ty le so voi CSV": f"{parquet_size_kb / csv_size_kb * 100:.1f}%"},
        {"Dinh dang / He thong": "DuckDB Database (Gold)", "Dung luong (KB)": round(duckdb_size_kb, 1), "Ty le so voi CSV": f"{duckdb_size_kb / csv_size_kb * 100:.1f}%"}
    ])
    print(storage_df.to_string(index=False))

    # 2. TỐC ĐỘ TRUY VẤN
    print("\n" + "-" * 70)
    print("PHAN 2: SO SANH TOC DO TRUY VAN PHAN TICH (Thoi gian tinh bang ms)")
    print("-" * 70)

    sql_q1 = """
        SELECT indicator_key, COUNT(*) AS n, AVG(raw_value) AS avg_val, MIN(raw_value) AS min_val, MAX(raw_value) AS max_val
        FROM fact_timeseries
        GROUP BY indicator_key;
    """
    def pd_q1():
        """Truy vấn đối chứng Q1 (tổng hợp toàn bảng Fact) trên Pandas."""
        return df_fact.groupby("indicator_key").agg(
            n=("raw_value", "count"),
            avg_val=("raw_value", "mean"),
            min_val=("raw_value", "min"),
            max_val=("raw_value", "max")
        )

    t_duck_q1 = measure_time(lambda: duck_con.execute(sql_q1).fetchall())
    t_sql_q1 = measure_time(lambda: sqlite_con.execute(sql_q1).fetchall())
    t_pd_q1 = measure_time(pd_q1)

    sql_q2 = """
        SELECT d.year, f.indicator_key, AVG(f.raw_value) AS mean_price, AVG(f.daily_return) AS mean_ret
        FROM fact_timeseries f
        JOIN dim_date d ON f.date_key = d.date_key
        GROUP BY d.year, f.indicator_key
        ORDER BY d.year, f.indicator_key;
    """
    def pd_q2():
        """Truy vấn đối chứng Q2 (Star Schema Join) trên Pandas."""
        return df_merged.groupby(["year", "indicator_key"]).agg(
            mean_price=("raw_value", "mean"),
            mean_ret=("daily_return", "mean")
        ).reset_index()

    t_duck_q2 = measure_time(lambda: duck_con.execute(sql_q2).fetchall())
    t_sql_q2 = measure_time(lambda: sqlite_con.execute(sql_q2).fetchall())
    t_pd_q2 = measure_time(pd_q2)

    sql_q3 = """
        SELECT d.year, d.month, AVG(f.raw_value) AS avg_close, SUM(f.volume) AS total_vol
        FROM fact_timeseries f
        JOIN dim_date d ON f.date_key = d.date_key
        WHERE f.indicator_key = 'VNINDEX' AND d.year >= 2020
        GROUP BY d.year, d.month
        ORDER BY d.year, d.month;
    """
    def pd_q3():
        """Truy vấn đối chứng Q3 (lọc VNINDEX theo tháng từ năm 2020) trên Pandas."""
        sub = df_merged[(df_merged["indicator_key"] == "VNINDEX") & (df_merged["year"] >= 2020)]
        return sub.groupby(["year", "month"]).agg(
            avg_close=("raw_value", "mean"),
            total_vol=("volume", "sum")
        ).reset_index()

    t_duck_q3 = measure_time(lambda: duck_con.execute(sql_q3).fetchall())
    t_sql_q3 = measure_time(lambda: sqlite_con.execute(sql_q3).fetchall())
    t_pd_q3 = measure_time(pd_q3)

    results_df = pd.DataFrame([
        {
            "Tac vu truy van (Query)": "Q1: Aggregation tren toan bo bang Fact",
            "DuckDB (ms)": round(t_duck_q1, 3),
            "SQLite (ms)": round(t_sql_q1, 3),
            "Pandas in-mem (ms)": round(t_pd_q1, 3),
            "DuckDB vs SQLite": f"{t_sql_q1 / max(t_duck_q1, 0.001):.1f}x nhanh hon",
            "DuckDB vs Pandas": f"{t_pd_q1 / max(t_duck_q1, 0.001):.1f}x nhanh hon"
        },
        {
            "Tac vu truy van (Query)": "Q2: Star Schema Join (Fact x Dim_Date)",
            "DuckDB (ms)": round(t_duck_q2, 3),
            "SQLite (ms)": round(t_sql_q2, 3),
            "Pandas in-mem (ms)": round(t_pd_q2, 3),
            "DuckDB vs SQLite": f"{t_sql_q2 / max(t_duck_q2, 0.001):.1f}x nhanh hon",
            "DuckDB vs Pandas": f"{t_pd_q2 / max(t_duck_q2, 0.001):.1f}x nhanh hon"
        },
        {
            "Tac vu truy van (Query)": "Q3: Loc VNINDEX + Tinh theo thang (2020-2024)",
            "DuckDB (ms)": round(t_duck_q3, 3),
            "SQLite (ms)": round(t_sql_q3, 3),
            "Pandas in-mem (ms)": round(t_pd_q3, 3),
            "DuckDB vs SQLite": f"{t_sql_q3 / max(t_duck_q3, 0.001):.1f}x nhanh hon",
            "DuckDB vs Pandas": f"{t_pd_q3 / max(t_duck_q3, 0.001):.1f}x nhanh hon"
        }
    ])
    print(results_df.to_string(index=False))

    # 3. MỨC TIÊU THỤ BỘ NHỚ (PEAK RAM)
    print("\n" + "-" * 70)
    print("PHAN 3: SO SANH MUC TIEU THU BO NHO RAM (Peak Memory Footprint)")
    print("-" * 70)
    mem_duck = measure_memory(lambda: duck_con.execute("SELECT * FROM fact_timeseries;").arrow())
    mem_sqlite = measure_memory(lambda: sqlite_con.execute("SELECT * FROM fact_timeseries;").fetchall())
    mem_pandas = measure_memory(lambda: pd.read_parquet(SILVER_DIR / "market_daily.parquet"))
    memory_data = {
        "DuckDB (Zero-copy Arrow)": round(mem_duck, 2),
        "SQLite (Row fetch)": round(mem_sqlite, 2),
        "Pandas (In-memory DF)": round(mem_pandas, 2),
    }
    for eng, val in memory_data.items():
        print(f" -> {eng:30}: {val:6.2f} MB")

    # 4. PARTITION PRUNING & ASOF JOIN
    print("\n" + "-" * 70)
    print("PHAN 4: THUC NGHIEM PARTITION PRUNING & ASOF JOIN")
    print("-" * 70)
    part_glob = (SILVER_DIR / "partitioned" / "*" / "*" / "*.parquet").as_posix()
    sql_pruned = f"SELECT COUNT(*) FROM read_parquet('{part_glob}', hive_partitioning=true) WHERE year = 2024;"
    sql_full_scan = f"SELECT COUNT(*) FROM read_parquet('{part_glob}', hive_partitioning=true);"
    t_pruned = measure_time(lambda: duck_con.execute(sql_pruned).fetchall())
    t_full_scan = measure_time(lambda: duck_con.execute(sql_full_scan).fetchall())
    print(f" -> Scan toan bo (110 phan vung): {t_full_scan:.3f} ms")
    print(f" -> Quet co Partition Pruning (year=2024): {t_pruned:.3f} ms")

    # Chuẩn bị pipeline tương đương cho Pandas: 5 phép merge_asof với 5 chuỗi vĩ mô có cộng bù độ trễ công bố
    df_m = df_fact[df_fact["indicator_key"] == "VNINDEX"].merge(df_date[["date_key", "full_date"]], on="date_key").sort_values("full_date")
    df_m["full_date"] = pd.to_datetime(df_m["full_date"])

    def pd_full_asof():
        """Khớp nối đa tần số 5 chuỗi vĩ mô bằng chuỗi phép merge_asof trên Pandas."""
        m = df_m[["full_date", "raw_value"]].rename(columns={"raw_value": "vnindex"}).copy()
        for ind, lag in [("CPI", 15), ("FEDFUNDS", 1), ("INDPRO", 16), ("VN_CPI", 5), ("VN_RATE", 1)]:
            c = df_fact[df_fact["indicator_key"] == ind].merge(df_date[["date_key", "full_date"]], on="date_key").sort_values("full_date")
            c["full_date"] = pd.to_datetime(c["full_date"]) + pd.Timedelta(days=lag)
            c = c[["full_date", "raw_value"]].rename(columns={"raw_value": ind.lower()})
            m = pd.merge_asof(m, c, on="full_date", direction="backward")
        return m

    t_duck_asof = measure_time(lambda: duck_con.execute("SELECT * FROM v_market_macro_asof;").fetchall())
    t_pd_asof = measure_time(pd_full_asof)
    print(f" -> DuckDB Vectorized ASOF JOIN (5 chuoi vi mo): {t_duck_asof:.3f} ms")
    print(f" -> Pandas merge_asof (5 chuoi vi mo): {t_pd_asof:.3f} ms")

    pruning_data = {
        "t_pruned": t_pruned,
        "t_full_scan": t_full_scan,
        "t_duck_asof": t_duck_asof,
        "t_pd_asof": t_pd_asof
    }

    # 5. XUẤT BIỂU ĐỒ HỌC THUẬT 300 DPI
    print("\n" + "-" * 70)
    print("PHAN 5: XUAT BIEU DO THUC NGHIEM 300 DPI (WILKE / TUFTE STYLE)")
    print("-" * 70)
    export_figures(results_df, storage_df, memory_data, pruning_data)

    sqlite_con.close()
    duck_con.close()
    if sqlite_path.exists():
        try:
            sqlite_path.unlink()
        except Exception:
            pass

    print("\n" + "=" * 70)
    print("HOAN THANH BENCHMARK VA XUAT HINH ANH THANH CONG!")
    print("=" * 70)


if __name__ == "__main__":
    run_benchmark()
