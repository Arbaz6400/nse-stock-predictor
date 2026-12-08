import pandas as pd

path = "data/raw_v2/ITC.NS.csv"

df = pd.read_csv(path)
df["Date"] = pd.to_datetime(df["Date"])

factor = 481.60 / 463.739990

print("ITC DEMERGER ADJUSTMENT AUDIT")
print("=" * 65)

print(f"Reference adjustment factor: {factor:.9f}")

before = df[df["Date"] < "2025-01-06"].copy()
after = df[df["Date"] >= "2025-01-06"].copy()

print(f"\nRows before 6 Jan 2025: {len(before)}")
print(f"Rows from 6 Jan 2025:   {len(after)}")

print("\nPRE-DEMERGER PRICE REVERSAL CHECK")

for col in ["Open", "High", "Low", "Close"]:
    before[f"{col}_Reversed"] = before[col] * factor

print(
    before[
        ["Date", "Close", "Close_Reversed", "Volume"]
    ].tail(10).to_string(index=False)
)

print("\nPOST-DEMERGER SAMPLE")

print(
    after[
        ["Date", "Open", "High", "Low", "Close", "Volume"]
    ].head(5).to_string(index=False)
)

print("\nAUDIT COMPLETE — NO DATA MODIFIED")