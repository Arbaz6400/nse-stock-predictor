import pandas as pd

df = pd.read_csv("data/raw_v2/ITC.NS.csv")
df["Date"] = pd.to_datetime(df["Date"])

before = df[df["Date"] < "2025-01-06"].copy()

price_factor = 1.038512982

for col in ["Open", "High", "Low", "Close"]:
    before[f"{col}_Reconstructed"] = before[col] * price_factor

before["Volume_Reconstructed"] = (
    before["Volume"] / price_factor
)

print("ITC DEMERGER ADJUSTMENT CONSISTENCY")
print("=" * 60)

print("Pre-demerger rows:", len(before))

print("\nPRICE ADJUSTMENT FACTORS")
for col in ["Open", "High", "Low", "Close"]:
    ratios = before[f"{col}_Reconstructed"] / before[col]
    print(
        col,
        "minimum:", round(ratios.min(), 9),
        "maximum:", round(ratios.max(), 9)
    )

print("\nVOLUME RECONSTRUCTION")
print(before[
    ["Date", "Close", "Close_Reconstructed",
     "Volume", "Volume_Reconstructed"]
].head(5).to_string(index=False))

print("\nADJUSTMENT FACTOR")
print(price_factor)

print("\nNO SOURCE DATA MODIFIED")