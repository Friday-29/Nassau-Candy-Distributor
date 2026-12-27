from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
FULL = ROOT / "data" / "processed" / "nassau_clean.csv"
SECURE = ROOT / "data" / "secure" / "data.enc"
DATA = FULL if FULL.exists() else SECURE
REPORTS = ROOT / "reports"


def load_data():
    if DATA == FULL:
        return pd.read_csv(FULL, parse_dates=["Order Date"])
    from io import BytesIO
    import streamlit as st
    from cryptography.fernet import Fernet
    raw = Fernet(st.secrets["DATA_KEY"]).decrypt(SECURE.read_bytes())
    return pd.read_csv(BytesIO(raw), parse_dates=["Order Date"])


def summarise(df, by):
    out = df.groupby(by, as_index=False)[["Sales", "Units", "Cost", "Gross Profit"]].sum()
    out["Gross Margin %"] = out["Gross Profit"] / out["Sales"] * 100
    out["Profit per Unit"] = out["Gross Profit"] / out["Units"]
    out["Revenue Share %"] = out["Sales"] / out["Sales"].sum() * 100
    out["Profit Share %"] = out["Gross Profit"] / out["Gross Profit"].sum() * 100
    return out.sort_values("Gross Profit", ascending=False).reset_index(drop=True)


def margin_volatility(df):
    monthly = df.groupby(["Product Name", "Order Month"])[["Sales", "Gross Profit"]].sum()
    margin = monthly["Gross Profit"] / monthly["Sales"] * 100
    return margin.groupby("Product Name").std().rename("Margin Volatility")


def product_summary(df):
    out = summarise(df, ["Product Name", "Division", "Factory"])
    out = out.join(margin_volatility(df), on="Product Name")

    overall = out["Gross Profit"].sum() / out["Sales"].sum() * 100
    high_sales = out["Revenue Share %"] >= 5
    low_margin = out["Gross Margin %"] < overall - 5

    out["Segment"] = "Low sales, low profit"
    out.loc[high_sales & ~low_margin, "Segment"] = "High profit, high margin"
    out.loc[high_sales & low_margin, "Segment"] = "High sales, low margin"
    out.loc[~high_sales & low_margin, "Segment"] = "Low sales, low margin"

    out["Action"] = "Keep"
    out.loc[~high_sales & ~low_margin, "Action"] = "Review demand"
    out.loc[high_sales & low_margin, "Action"] = "Reprice"
    out.loc[~high_sales & low_margin, "Action"] = "Renegotiate cost"
    out.loc[out["Gross Margin %"] < 20, "Action"] = "Reprice or discontinue"
    return out


def pareto(summary, column):
    out = summary.sort_values(column, ascending=False)[["Product Name", column]].copy()
    out["Cumulative %"] = out[column].cumsum() / out[column].sum() * 100
    return out.reset_index(drop=True)


def count_for_80(table):
    return int((table["Cumulative %"].shift(fill_value=0) < 80).sum())


if __name__ == "__main__":
    df = load_data()
    products = product_summary(df)
    divisions = summarise(df, "Division")
    REPORTS.mkdir(exist_ok=True)
    products.round(2).to_csv(REPORTS / "product_summary.csv", index=False)
    divisions.round(2).to_csv(REPORTS / "division_summary.csv", index=False)
    print(products.round(2).to_string(index=False))
    print(divisions.round(2).to_string(index=False))