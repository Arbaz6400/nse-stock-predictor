
import pandas as pd

nse_file = "BhavCopy_NSE_CM_0_0_0_20250319_F_0000.csv"

nse = pd.read_csv(nse_file)
nse = nse[nse["SctySrs"] == "EQ"].set_index("TckrSymb")

stocks = ["HDFCBANK", "INFY", "ITC", "RELIANCE", "TCS"]

for stock in stocks:
    yahoo_file = f"data/raw_v2/{stock}.NS.csv"
    yahoo = pd.read_csv(yahoo_file)

    yahoo["Date"] = pd.to_datetime(yahoo["Date"]).dt.strftime("%Y-%m-%d")
    row = yahoo[yahoo["Date"] == "2025-03-19"].iloc[0]
    official = nse.loc[stock]

    print(f"\n{'=' * 55}")
    print(stock)

    for nse_col, yahoo_col in [
        ("OpnPric", "Open"),
        ("HghPric", "High"),
        ("LwPric", "Low"),
        ("ClsPric", "Close"),
        ("TtlTradgVol", "Volume")
    ]:
        nse_value = official[nse_col]
        yahoo_value = row[yahoo_col]

        print(
            f"{nse_col:15} NSE: {nse_value:12,.2f} "
            f"Yahoo: {yahoo_value:12,.2f} "
            f"NSE/Yahoo: {nse_value / yahoo_value:.6f}"
        )
