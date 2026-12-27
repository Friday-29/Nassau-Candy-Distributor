from pathlib import Path
import pandas as pd

raw = Path(__file__).resolve().parent.parent / "data" / "raw"
files = [f for f in raw.iterdir() if f.suffix.lower() in (".csv", ".xlsx")]
if not files:
    raise SystemExit(f"No CSV or Excel file found in {raw}")

path = files[0]
if path.suffix.lower() == ".xlsx":
    df = pd.read_excel(path)
else:
    try:
        df = pd.read_csv(path)
    except UnicodeDecodeError:
        df = pd.read_csv(path, encoding="latin-1")

print("File:", path.name)
print("Rows, columns:", df.shape)
print("Duplicate rows:", df.duplicated().sum())

print("\nTypes and missing values")
print(pd.DataFrame({"type": df.dtypes.astype(str), "missing": df.isna().sum()}).to_string())

print("\nNumbers")
cols = [c for c in ["Sales", "Units", "Gross Profit", "Cost"] if c in df.columns]
print(df[cols].describe().to_string())

print("\nSample dates")
for c in ["Order Date", "Ship Date"]:
    if c in df.columns:
        print(c, df[c].head(5).tolist())

for c in ["Division", "Region", "Product Name"]:
    if c in df.columns:
        print(f"\n{c}")
        print(df[c].value_counts(dropna=False).to_string())