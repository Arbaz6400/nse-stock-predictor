
import pandas as pd

file = "BhavCopy_NSE_CM_0_0_0_20250319_F_0000.csv"
df = pd.read_csv(file)

stocks = ["HDFCBANK", "INFY", "ITC", "RELIANCE", "TCS"]

result = df[
    (df["TckrSymb"].isin(stocks)) &
    (df["SctySrs"] == "EQ")
]

columns = [
    "TckrSymb",
    "OpnPric",
    "HghPric",
    "LwPric",
    "ClsPric",
    "TtlTradgVol"
]

print(result[columns].sort_values("TckrSymb").to_string(index=False))
