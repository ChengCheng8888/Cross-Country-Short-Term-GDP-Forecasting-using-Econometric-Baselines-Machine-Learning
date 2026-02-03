# Use Terminal to run
# Sample command: c:\Users\user\AppData\Local\Programs\Python\Python310\python.exe -m streamlit run GUI.py

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import pycountry

st.set_page_config(
    page_title="Global GDP Forecasting System",
    layout="wide"
)

st.markdown("""
<style>
html, body, [class*="css"]  { font-size: 17px !important; }

h1 { font-size: 40px !important; }
h2 { font-size: 28px !important; }
h3 { font-size: 22px !important; }

.stApp {
    background-color: #0e1117;
    color: #e5e7eb;
}

h1, h2, h3, h4, label {
    color: #f9fafb;
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<h1 style="text-align:center;">🌍 Global GDP Forecasting System</h1>
<p style="text-align:center; color:#9ca3af; font-size:20px;">
Macroeconomic-driven GDP Forecasting & Global Comparison
</p>
""", unsafe_allow_html=True)

st.divider()
@st.cache_data
def load_data():
    gdp = pd.read_csv("combined_gdp_forecast.csv")
    macro = pd.read_csv("macro_forecast.csv")
    gdp = gdp.loc[:, ~gdp.columns.duplicated()]
    macro = macro.loc[:, ~macro.columns.duplicated()]
    return gdp, macro

gdp_df, macro_df = load_data()


if "Type" not in gdp_df.columns:
    gdp_df["Type"] = gdp_df["Year"].apply(
        lambda y: "Actual" if y <= 2023 else "Forecast"
    )

def code_to_name(code):
    try:
        c = pycountry.countries.get(alpha_3=code)
        return c.name if c else code
    except:
        return code

gdp_df["_Country"] = gdp_df["Country Name"].apply(code_to_name)
macro_df["_Country"] = macro_df["Country Name"].apply(code_to_name)

gdp_df = gdp_df.sort_values(["_Country", "Year"])
gdp_df["GDP_Growth_%"] = gdp_df.groupby("_Country")["GDP"].pct_change() * 100


macro_agg = (
    macro_df
    .groupby(["_Country", "Year"], as_index=False)
    .agg({
        "Inflation": "mean",
        "Unemp": "mean",
        "Savings": "mean",
        "Exports": "mean"
    })
)

c1, c2, c3 = st.columns([2, 2, 2])

with c1:
    view_mode = st.radio(
        "Analysis Mode",
        ["Single Country", "Compare Countries"],
        horizontal=True
    )

with c2:
    forecast_year = st.selectbox(
        "Forecast Horizon (Year)",
        sorted(gdp_df[gdp_df["Type"] == "Forecast"]["Year"].unique())
    )

with c3:
    analysis_focus = st.selectbox(
        "Analysis Focus",
        ["GDP Trend", "Growth Rate (%)", "Macroeconomic Context", "Global Ranking"]
    )

st.divider()

if view_mode == "Single Country":

    country = st.selectbox(
        "🌍 Select Country",
        sorted(gdp_df["_Country"].unique())
    )

    df_c = gdp_df[gdp_df["_Country"] == country]
    actual = df_c[df_c["Type"] == "Actual"]
    forecast = df_c[(df_c["Type"] == "Forecast") & (df_c["Year"] <= forecast_year)]

    rank_df = (
        gdp_df[
            (gdp_df["Year"] == forecast_year) &
            (gdp_df["Type"] == "Forecast")
        ]
        .groupby("_Country", as_index=False)["GDP"]
        .max()
        .sort_values("GDP", ascending=False)
        .reset_index(drop=True)
    )


    if analysis_focus == "GDP Trend":

        hist_std = actual["GDP"].rolling(5).std().mean()
        upper = forecast["GDP"] + hist_std
        lower = forecast["GDP"] - hist_std

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=actual["Year"], y=actual["GDP"],
            mode="lines", name="Actual GDP"
        ))
        fig.add_trace(go.Scatter(
            x=forecast["Year"], y=forecast["GDP"],
            mode="lines", name="Forecast GDP", line=dict(dash="dash")
        ))
        fig.add_trace(go.Scatter(
            x=forecast["Year"], y=upper, line=dict(width=0), showlegend=False
        ))
        fig.add_trace(go.Scatter(
            x=forecast["Year"], y=lower,
            fill="tonexty", name="Forecast Uncertainty", opacity=0.25
        ))

        fig.update_layout(
            height=600,
            title=f"GDP Trend with Forecast Uncertainty — {country}",
            xaxis_title="Year",
            yaxis_title="GDP (USD)",
            template="plotly_white"
        )

        st.plotly_chart(fig, use_container_width=True)

 
    elif analysis_focus == "Growth Rate (%)":

        gr = df_c[df_c["GDP_Growth_%"].notna()]
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=gr["Year"], y=gr["GDP_Growth_%"]
        ))

        fig.update_layout(
            height=500,
            title=f"GDP Growth Rate (%) — {country}",
            xaxis_title="Year",
            yaxis_title="Growth Rate (%)",
            template="plotly_white"
        )

        st.plotly_chart(fig, use_container_width=True)

    elif analysis_focus == "Macroeconomic Context":

        st.markdown("## 📋 Recent Macroeconomic Indicators")
        st.dataframe(
            macro_agg[macro_agg["_Country"] == country]
            .sort_values("Year", ascending=False)
            .head(5),
            use_container_width=True
        )

        st.markdown("## 📈 Macroeconomic Trends (Normalized)")

        trend_df = (
            macro_agg[macro_agg["_Country"] == country]
            .sort_values("Year")
            .tail(10)
        )

        norm_cols = ["Inflation", "Unemp", "Savings", "Exports"]
        for col in norm_cols:
            trend_df[col] = (
                (trend_df[col] - trend_df[col].mean()) /
                trend_df[col].std()
            )

        fig_macro = go.Figure()
        for col in norm_cols:
            fig_macro.add_trace(go.Scatter(
                x=trend_df["Year"],
                y=trend_df[col],
                mode="lines+markers",
                name=col
            ))

        fig_macro.update_layout(
            height=420,
            title="Macroeconomic Trends (Standardized)",
            template="plotly_white"
        )

        st.plotly_chart(fig_macro, use_container_width=True)


    else:
        rank = rank_df[rank_df["_Country"] == country].index[0] + 1
        st.metric("Global GDP Rank", f"#{rank}")

        top10 = rank_df.head(10).iloc[::-1]
        fig_rank = go.Figure()
        fig_rank.add_trace(go.Bar(
            x=top10["GDP"] / 1e12,
            y=top10["_Country"],
            orientation="h",
            text=[f"{v/1e12:.1f}T" for v in top10["GDP"]],
            textposition="outside"
        ))

        fig_rank.update_layout(
            height=520,
            title=f"Top 10 Economies by Forecast GDP ({forecast_year})",
            xaxis_title="GDP (Trillion USD)",
            template="plotly_white",
            margin=dict(l=220)
        )

        st.plotly_chart(fig_rank, use_container_width=True)

else:
    st.markdown("## 🌍 GDP Comparison Across Countries")

    compare_countries = st.multiselect(
        "Select Countries",
        sorted(gdp_df["_Country"].unique()),
        default=["United States", "China"]
    )

    if compare_countries:

        fig = go.Figure()
        for c in compare_countries:
            df_c = gdp_df[
                (gdp_df["_Country"] == c) &
                (gdp_df["Year"] <= forecast_year)
            ]
            fig.add_trace(go.Scatter(
                x=df_c["Year"], y=df_c["GDP"],
                mode="lines", name=c
            ))

        fig.update_layout(
            height=600,
            title="GDP Comparison (Historical + Forecast)",
            xaxis_title="Year",
            yaxis_title="GDP (USD)",
            template="plotly_white"
        )

        st.plotly_chart(fig, use_container_width=True)


        st.markdown("## 🏆 Top 5 Economies by GDP")

        top5 = (
            gdp_df[
                (gdp_df["Year"] == forecast_year) &
                (gdp_df["Type"] == "Forecast")
            ]
            .groupby("_Country", as_index=False)["GDP"]
            .max()
            .sort_values("GDP", ascending=False)
            .head(5)
            .iloc[::-1]
        )

        fig_top5 = go.Figure()
        fig_top5.add_trace(go.Bar(
            x=top5["GDP"] / 1e12,
            y=top5["_Country"],
            orientation="h",
            text=[f"{v/1e12:.1f}T" for v in top5["GDP"]],
            textposition="outside"
        ))

        fig_top5.update_layout(
            height=420,
            title=f"Top 5 Economies by GDP ({forecast_year})",
            xaxis_title="GDP (Trillion USD)",
            template="plotly_white",
            margin=dict(l=200)
        )

        st.plotly_chart(fig_top5, use_container_width=True)

st.markdown("""
<hr>
<p style="text-align:center; font-size:16px; color:#9ca3af;">
Final Year Project • Global GDP Forecasting System
</p>
""", unsafe_allow_html=True)
