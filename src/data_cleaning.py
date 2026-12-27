# Data cleaning and factory mapping
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "Nassau Candy Distributor.csv"
OUT = ROOT / "data" / "processed" / "nassau_clean.csv"

FACTORY = {
    "Wonka Bar - Nutty Crunch Surprise": "Lot's O' Nuts",
    "Wonka Bar - Fudge Mallows": "Lot's O' Nuts",
    "Wonka Bar - Scrumdiddlyumptious": "Lot's O' Nuts",
    "Wonka Bar - Milk Chocolate": "Wicked Choccy's",
    "Wonka Bar - Triple Dazzle Caramel": "Wicked Choccy's",
    "Laffy Taffy": "Sugar Shack",
    "SweeTARTS": "Sugar Shack",
    "Nerds": "Sugar Shack",
    "Fun Dip": "Sugar Shack",
    "Fizzy Lifting Drinks": "Sugar Shack",
    "Everlasting Gobstopper": "Secret Factory",
    "Lickable Wallpaper": "Secret Factory",
    "Wonka Gum": "Secret Factory",
    "Hair Toffee": "The Other Factory",
    "Kazookles": "The Other Factory",
}


def clean():
    df = pd.read_csv(RAW)
    rows_in = len(df)

    for col in ["Division", "Region", "Product Name"]:
        df[col] = df[col].str.strip()
    df["Product Name"] = df["Product Name"].str.replace(r"\s*-\s*", " - ", regex=True)

    for col in ["Order Date", "Ship Date"]:
        df[col] = pd.to_datetime(df[col], format="%d-%m-%Y")

    df = df.dropna(subset=["Sales", "Units", "Gross Profit", "Cost"])
    df = df[(df["Sales"] > 0) & (df["Units"] > 0) & (df["Cost"] >= 0)]

    mismatch = (df["Sales"] - df["Cost"] - df["Gross Profit"]).abs() > 0.01
    df = df[~mismatch].copy()

    df["Factory"] = df["Product Name"].map(FACTORY)
    df["Gross Margin %"] = df["Gross Profit"] / df["Sales"] * 100
    df["Profit per Unit"] = df["Gross Profit"] / df["Units"]
    df["Order Month"] = df["Order Date"].dt.strftime("%Y-%m")
    df["Ship Days"] = (df["Ship Date"] - df["Order Date"]).dt.days

    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)

    print("Rows in:", rows_in)
    print("Rows out:", len(df))
    print("Profit mismatches removed:", mismatch.sum())
    print("Products without a factory:", df["Factory"].isna().sum())
    print("Total sales:", round(df["Sales"].sum(), 2))
    print("Total gross profit:", round(df["Gross Profit"].sum(), 2))
    print("Saved to:", OUT)


if __name__ == "__main__":
    clean()