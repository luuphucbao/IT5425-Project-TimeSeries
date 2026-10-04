from plotly.subplots import make_subplots
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd


def plot_stl_4panel(df, indicator_key):
    fig = make_subplots(
        rows=4,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.025,
        subplot_titles=["Observed", "Trend", "Seasonal", "Residual"],
    )

    series = [
        ("raw_value", 1),
        ("trend_component", 2),
        ("seasonal_component", 3),
        ("residual_component", 4),
    ]

    for col, row in series:
        fig.add_trace(
            go.Scatter(
                x=df["date_key"],
                y=df[col],
                mode="lines",
                name=col,
            ),
            row=row,
            col=1,
        )

    fig.update_layout(
        title=f"Robust STL Decomposition - {indicator_key}",
        height=1000,
        template="plotly_white",
        hovermode="x unified",
    )

    return fig

def plot_seasonal_subseries(df, indicator_key, period):
    work = df.copy()
    work["date_key"] = pd.to_datetime(work["date_key"])
    if period == 252 or period == 12:
        work["month"] = work["date_key"].dt.month
        work["year"] = work["date_key"].dt.year
        monthly = (
            work.groupby(["year", "month"], as_index=False)["seasonal_component"]
            .mean()
        )
        fig = px.line(
            monthly,
            x="year",
            y="seasonal_component",
            facet_col="month",
            facet_col_wrap=4,
            markers=True,
            title=f"Seasonal Subseries (Monthly view) - {indicator_key}",
        )
    else:
        work["season"] = work.index % period
        fig = px.line(work, x="date_key", y="seasonal_component", facet_col="season", facet_col_wrap=4, title=f"Seasonal Subseries (Period={period}) - {indicator_key}")
    fig.update_layout(height=800, template="plotly_white")
    return fig

def plot_cycle_plot(df, indicator_key, period):
    work = df.copy()
    work["date_key"] = pd.to_datetime(work["date_key"])
    if period == 252 or period == 12:
        work["month"] = work["date_key"].dt.month
        work["year"] = work["date_key"].dt.year
        monthly = (
            work.groupby(["year", "month"], as_index=False)["seasonal_component"]
            .mean()
        )
        monthly["year"] = monthly["year"].astype(str)
        fig = px.line(
            monthly,
            x="month",
            y="seasonal_component",
            color="year",
            markers=True,
            title=f"Cycle Plot - {indicator_key}",
        )
    else:
        work["season"] = work.index % period
        work["cycle"] = work.index // period
        fig = px.line(work, x="season", y="seasonal_component", color="cycle", title=f"Cycle Plot - {indicator_key}")
    fig.update_layout(template="plotly_white")
    return fig

def plot_trend_events(df, indicator_key, events_df, chow_results):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["date_key"], y=df["raw_value"], name="Observed", line=dict(color="lightgray")))
    fig.add_trace(go.Scatter(x=df["date_key"], y=df["trend_component"], name="Trend", line=dict(color="blue")))

    for _, event in events_df.iterrows():
        ev_date = pd.to_datetime(event["event_date"])
        if df["date_key"].min() <= ev_date <= df["date_key"].max():
            fig.add_vline(x=ev_date, line_dash="dash", line_color="red")

            # Find chow result
            c_res = next(
                (
                    c
                    for c in chow_results
                    if pd.Timestamp(c["event_date"]) == pd.Timestamp(event["event_date"])
                ),
                None,
            )
            annot_text = f"Candidate event: {event['event_name']}"
            if c_res:
                annot_text += f"<br>Chow p = {c_res['p_value']:.4f}"

            fig.add_annotation(x=ev_date, y=df["trend_component"].max(), text=annot_text, showarrow=True, arrowhead=1)

    fig.update_layout(
        title=f"Trend and Events - {indicator_key}",
        template="plotly_white",
        hovermode="x unified",
    )
    return fig
