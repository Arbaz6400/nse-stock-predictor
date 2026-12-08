import pandas as pd

df = pd.read_csv("data/clean_v4/ITC.NS.csv")
df["Date"] = pd.to_datetime(df["Date"])
df = df.sort_values("Date").reset_index(drop=True)

event_date = pd.Timestamp("2025-01-06")
horizon = 5

df["Future_Date"] = df["Date"].shift(-horizon)

df["Crosses_Demerger"] = (
    (df["Date"] < event_date)
    & (df["Future_Date"] >= event_date)
)

affected = df[df["Crosses_Demerger"]].copy()

print("ITC DEMERGER TARGET WINDOW AUDIT")
print("=" * 60)

print("Total observations:", len(df))
print("Affected five-session windows:", len(affected))

print("\nAFFECTED WINDOWS")
print(
    affected[["Date", "Future_Date"]]
    .to_string(index=False)
)

print("\nBOUNDARY OBSERVATIONS")

boundary = df[
    (df["Date"] >= "2024-12-20")
    & (df["Date"] <= "2025-01-15")
]

print(
    boundary[["Date", "Close", "Adj Close"]]
    .to_string(index=False)
)

print("\nSOURCE DATA NOT MODIFIED")