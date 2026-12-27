import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from src.metrics import (DATA, count_for_80, load_data, pareto,
                         product_summary, summarise)

st.set_page_config(page_title="Nassau Candy", page_icon="🍫", layout="wide")

BG, CARD, LINE = "#0B0D0C", "#171A18", "#2A2F2C"            # 60 / 30
GREEN, DIM, ORANGE = "#4ADE80", "#2F6B47", "#FB923C"        # 10
TEXT, MUTED = "#F4F6F5", "#B4BDB8"

st.markdown(f"""
<style>
.stApp {{background: {BG};}}
header[data-testid="stHeader"] {{background: transparent;}}
.block-container {{max-width: 100%; padding: 3rem 2rem 2rem;}}
[class*="st-key-card"], [data-testid="stMetric"] {{background: {CARD};
    border: 1px solid {LINE}; border-radius: 18px; padding: 18px 20px;
    animation: rise .7s ease-out; transition: transform .25s, border-color .25s;}}
[class*="st-key-card"]:hover, [data-testid="stMetric"]:hover {{
    transform: translateY(-4px); border-color: {GREEN};}}
[class*="st-key-card"] strong {{font-size: 1.15rem;}}
[class*="st-key-card_h_race"], [class*="st-key-card_story"] {{min-height: 525px;}}
[data-testid="stMetric"] {{min-height: 190px;}}
[data-testid="stMetricLabel"] p {{font-size: 1rem; color: {MUTED};}}
.brand {{font-size: 2rem; font-weight: 800; color: {TEXT};}}
.ticker {{overflow: hidden; white-space: nowrap; padding: 10px 0;
    border-top: 1px solid {LINE}; border-bottom: 1px solid {LINE};}}
.ticker div {{display: inline-block; padding-left: 100%;
    animation: slide 40s linear infinite;}}
.ticker:hover div {{animation-play-state: paused;}}
.ticker span {{margin-right: 48px; font-size: 1.05rem;}}
.story {{font-size: 1.4rem; line-height: 1.5;}}
.story b {{color: {GREEN};}}
.js-plotly-plot .barlayer .point path {{transform-box: fill-box;
    transform-origin: bottom; animation: growy 1s ease-out;}}
[class*="st-key-card_h"] .barlayer .point path {{transform-origin: left;
    animation-name: growx;}}
.js-plotly-plot .pielayer, .js-plotly-plot .scatterlayer {{animation: fade 1.4s ease-in;}}
[data-testid="stTabs"] [role="tablist"] {{gap: 8px; border: none;}}
[data-testid="stTabs"] [role="tab"] {{background: {CARD}; border: 1px solid {LINE};
    border-radius: 999px; padding: 6px 24px;}}
[data-testid="stTabs"] [role="tab"] p {{font-size: 1rem;}}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {{background: {TEXT};}}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] p {{color: {BG}; font-weight: 700;}}
[data-testid="stTabs"] [role="tabpanel"] {{outline: none !important;
    box-shadow: none !important; border: none !important;}}
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"] {{display: none;}}
@keyframes rise {{from {{opacity: 0; transform: translateY(18px);}}}}
@keyframes growy {{from {{transform: scaleY(0);}}}}
@keyframes growx {{from {{transform: scaleX(0);}}}}
@keyframes fade {{from {{opacity: 0;}}}}
@keyframes slide {{to {{transform: translateX(-100%);}}}}
@media (prefers-reduced-motion: reduce) {{* {{animation: none !important;}}}}
</style>
""", unsafe_allow_html=True)


@st.cache_data
def get_data(modified):
    return load_data()


def card(key, title, fig, height=380, bottom=0):
    fig.update_layout(height=height, template="plotly_dark", paper_bgcolor=CARD,
                      plot_bgcolor=CARD, font=dict(color=TEXT, size=14),
                      margin=dict(l=0, r=0, t=10, b=bottom), legend_title_text="",
                      legend=dict(orientation="h", y=1.12), barcornerradius=8,
                      hoverlabel=dict(bgcolor=BG, bordercolor=GREEN,
                                      font=dict(color=TEXT, size=16)))
    with st.container(key=f"card_{key}"):
        st.markdown(f"**{title}**")
        st.plotly_chart(fig, width="stretch", theme=None, key=f"chart_{key}",
                        config={"displayModeBar": False})


def short(names):
    return names.str.replace("Wonka Bar - ", "", regex=False)


def bars(frame, column, fmt, threshold):
    ranked = frame.sort_values(column)
    colors = [ORANGE if m < threshold else GREEN for m in ranked["Gross Margin %"]]
    fig = go.Figure(go.Bar(x=ranked[column], y=short(ranked["Product Name"]),
                           orientation="h", marker_color=colors,
                           texttemplate=fmt, textposition="outside",
                           cliponaxis=False))
    fig.update_xaxes(visible=False, range=[0, ranked[column].max() * 1.2])
    return fig


def sales_profit(x, frame, mode):
    fig = go.Figure()
    fig.add_bar(x=x, y=frame["Sales"], name="Sales", marker_color=DIM)
    fig.add_bar(x=x, y=frame["Gross Profit"], name="Gross profit", marker_color=GREEN)
    fig.update_layout(barmode=mode)
    return fig


if not DATA.exists():
    st.error("Cleaned data not found. Run src/data_cleaning.py first.")
    st.stop()

df = get_data(DATA.stat().st_mtime)

st.markdown('<div class="brand">Nassau Candy</div>', unsafe_allow_html=True)
f1, f2, f3, f4 = st.columns([1.2, 1.4, 1.2, 1])
first, last = df["Order Date"].min().date(), df["Order Date"].max().date()
dates = f1.date_input("Order date", (first, last), min_value=first, max_value=last)
options = sorted(df["Division"].unique())
divisions = f2.pills("Division", options, default=options, selection_mode="multi")
threshold = f3.slider("Flag margins below (%)", 0, 100, 60)
product_list = sorted(df.loc[df["Division"].isin(divisions), "Product Name"].unique())
search = f4.selectbox("Search product", product_list, index=None,
                      placeholder="All products")

if len(dates) != 2:
    st.info("Pick both a start date and an end date.")
    st.stop()

data = df[df["Order Date"].between(pd.Timestamp(dates[0]), pd.Timestamp(dates[1]))
          & df["Division"].isin(divisions)]
if data.empty:
    st.info("No orders match. Widen the date range or add a division.")
    st.stop()

products = product_summary(data)
by_division = summarise(data, "Division")
view = products[products["Product Name"] == search] if search else products
monthly = data.groupby("Order Month")[["Sales", "Gross Profit", "Units"]].sum()
monthly["Margin"] = monthly["Gross Profit"] / monthly["Sales"] * 100
sales, profit = data["Sales"].sum(), data["Gross Profit"].sum()
below = int((products["Gross Margin %"] < threshold).sum())


def change(column, points=False):
    if len(monthly) < 2:
        return None
    now, before = monthly[column].iloc[-1], monthly[column].iloc[-2]
    if points:
        return f"{now - before:+.1f} pts vs last month"
    return f"{now / before - 1:+.1%} vs last month"


items = "".join(
    f'<span>{name} <b style="color:{ORANGE if m < threshold else GREEN}">{m:.1f}%</b></span>'
    for name, m in zip(short(products["Product Name"]), products["Gross Margin %"]))
st.markdown(f'<div class="ticker"><div>{items}</div></div>', unsafe_allow_html=True)

if search and not view.empty:
    p = view.iloc[0]
    with st.container(key="card_pick"):
        st.markdown(
            f"**{search}**: sales \\${p['Sales']:,.0f}, gross profit "
            f"\\${p['Gross Profit']:,.0f}, margin {p['Gross Margin %']:.1f}%, "
            f"action: {p['Action']}")

overview, prod_tab, div_tab, cost_tab, pareto_tab = st.tabs(
    ["Overview", "Products", "Divisions", "Cost and margin", "Concentration"])

with overview:
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Gross profit", f"${profit:,.0f}", change("Gross Profit"),
              chart_data=monthly["Gross Profit"].tolist(), chart_type="area")
    k2.metric("Sales", f"${sales:,.0f}", change("Sales"),
              chart_data=monthly["Sales"].tolist(), chart_type="area")
    k3.metric("Gross margin", f"{profit / sales:.1%}", change("Margin", True),
              chart_data=monthly["Margin"].tolist(), chart_type="line")
    k4.metric("Units sold", f"{data['Units'].sum():,}", change("Units"),
              chart_data=monthly["Units"].tolist(), chart_type="bar")
    k5.metric("Low-margin products", f"{below} of {len(products)}")

    a, b = st.columns([2.2, 1])
    with a:
        months = pd.to_datetime(monthly.index).strftime("%b %y")
        card("month", "Sales and profit by month",
             sales_profit(months, monthly, "overlay"))
    with b:
        lead = by_division.iloc[0]
        labels = [f"{d} {s:.1f}%" for d, s in
                  zip(by_division["Division"], by_division["Profit Share %"])]
        fig = go.Figure(go.Pie(labels=labels, values=by_division["Gross Profit"],
                               hole=.72, sort=False, textinfo="none",
                               hovertemplate="<b>%{label}</b><br>"
                                             "Gross profit $%{value:,.0f}<extra></extra>",
                               marker=dict(colors=[GREEN, ORANGE, TEXT],
                                           line=dict(color=CARD, width=3))))
        fig.add_annotation(x=.5, y=.5, showarrow=False, font=dict(size=30),
                           text=f"<b>{lead['Profit Share %']:.0f}%</b><br>{lead['Division']}")
        card("donut", "Profit by division", fig)

    a, b = st.columns([2.2, 1])
    with a:
        top = products.head(8)["Product Name"]
        steps = (data[data["Product Name"].isin(top)]
                 .pivot_table(index="Order Month", columns="Product Name",
                              values="Gross Profit", aggfunc="sum")
                 .fillna(0).cumsum())
        race = steps.reset_index().melt("Order Month", var_name="Product",
                                        value_name="Profit")
        race["Product"] = short(race["Product"])
        fig = px.bar(race, x="Profit", y="Product", orientation="h",
                     animation_frame="Order Month",
                     range_x=[0, race["Profit"].max() * 1.15],
                     color_discrete_sequence=[GREEN])
        style = dict(texttemplate="$%{x:,.0f}", textposition="outside", cliponaxis=False)
        fig.update_traces(**style)
        for frame in fig.frames:
            frame.data[0].update(style)
        fig.data[0].x = fig.frames[-1].data[0].x
        fig.data[0].y = fig.frames[-1].data[0].y
        fig.layout.sliders[0].active = len(fig.frames) - 1
        fig.layout.updatemenus[0].buttons[0].args[1]["frame"]["duration"] = 350
        fig.layout.updatemenus[0].update(bgcolor=GREEN, font=dict(color=BG))
        fig.update_yaxes(categoryorder="array", title=None,
                         categoryarray=short(top).tolist()[::-1])
        fig.update_xaxes(visible=False)
        card("h_race", "Profit race: press play to watch it build", fig, 440, 90)
    with b, st.container(key="card_story"):
        worst = products.loc[products["Gross Margin %"].idxmin()]
        share = products["Profit Share %"].head(5).sum()
        st.markdown("**What to know**")
        st.markdown(
            f'<div class="story">The top {min(5, len(products))} products bring in '
            f'<b>{share:.0f}%</b> of profit.<br><br>'
            f'{worst["Product Name"]} has the weakest margin at '
            f'<b>{worst["Gross Margin %"]:.1f}%</b>.<br><br>'
            f'<b>{below}</b> products are below your {threshold}% limit.</div><br>',
            unsafe_allow_html=True)
        st.download_button("Download product report",
                           products.round(2).to_csv(index=False),
                           "product_summary.csv", "text/csv")

with prod_tab:
    if view.empty:
        st.info("No orders for this product in the selected dates.")
    else:
        a, b = st.columns(2)
        with a:
            card("h_p1", "Profit by product",
                 bars(view, "Gross Profit", "$%{x:,.0f}", threshold), 500)
        with b:
            card("h_p2", "Margin by product",
                 bars(view, "Gross Margin %", "%{x:.1f}%", threshold), 500)
        st.caption(f"Orange bars are below {threshold}% margin.")
        money = st.column_config.NumberColumn(format="$%.2f")
        number = st.column_config.NumberColumn(format="%.2f")
        st.dataframe(
            view[["Product Name", "Sales", "Gross Profit", "Gross Margin %",
                  "Profit per Unit", "Revenue Share %", "Profit Share %",
                  "Margin Volatility"]],
            width="stretch", hide_index=True,
            column_config={
                "Sales": money, "Gross Profit": money, "Profit per Unit": money,
                "Revenue Share %": number, "Profit Share %": number,
                "Margin Volatility": number,
                "Gross Margin %": st.column_config.ProgressColumn(
                    format="%.1f%%", min_value=0, max_value=100)})

with div_tab:
    a, b = st.columns(2)
    with a:
        card("d1", "Revenue vs profit",
             sales_profit(by_division["Division"], by_division, "group"), 420)
    with b:
        fig = px.box(products, x="Division", y="Gross Margin %", points="all",
                     hover_name="Product Name", color_discrete_sequence=[GREEN])
        card("d2", "Spread of product margins", fig, 420)

with cost_tab:
    if view.empty:
        st.info("No orders for this product in the selected dates.")
    else:
        status = view["Gross Margin %"].lt(threshold).map({True: "At risk", False: "OK"})
        fig = px.scatter(view.assign(Status=status), x="Sales", y="Cost",
                         color="Status", hover_name="Product Name",
                         log_x=True, log_y=True,
                         color_discrete_map={"At risk": ORANGE, "OK": GREEN})
        fig.update_traces(marker_size=16)
        card("c1", "Cost vs sales (log scale)", fig, 440)
        st.markdown("**Products to act on**")
        risky = view[view["Gross Margin %"] < threshold]
        if risky.empty:
            st.caption(f"Nothing below the {threshold}% margin limit.")
        else:
            st.dataframe(risky[["Product Name", "Division", "Factory",
                                "Gross Margin %", "Action"]].round(2),
                         width="stretch", hide_index=True)

with pareto_tab:
    measure = st.segmented_control("Measure", ["Gross Profit", "Sales"],
                                   default="Gross Profit") or "Gross Profit"
    ranked = pareto(products, measure)
    total = ranked[measure].sum()
    a, b, c = st.columns(3)
    a.metric("Products making 80%", f"{count_for_80(ranked)} of {len(ranked)}")
    b.metric("Largest product share", f"{ranked[measure].max() / total:.1%}")
    c.metric("Top 5 share", f"{ranked[measure].head(5).sum() / total:.1%}")
    names = short(ranked["Product Name"])
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_bar(x=names, y=ranked[measure], name=measure, marker_color=GREEN)
    fig.add_trace(go.Scatter(x=names, y=ranked["Cumulative %"], name="Cumulative %",
                             line_color=TEXT), secondary_y=True)
    fig.add_hline(y=80, line_dash="dash", line_color=ORANGE, secondary_y=True)
    fig.update_yaxes(range=[0, 105], showgrid=False, secondary_y=True)
    card("pareto", f"Pareto of {measure.lower()}", fig, 440)