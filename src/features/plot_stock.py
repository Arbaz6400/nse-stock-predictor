
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parents[2]

file_path = PROJECT_ROOT / "data" / "raw" / "RELIANCE.NS.csv"

df = pd.read_csv(file_path)

# Convert Date from text into datetime
df["Date"] = pd.to_datetime(df["Date"])

# Sort dates
df = df.sort_values("Date")

# Plot closing price
plt.figure(figsize=(12, 6))

plt.plot(
    df["Date"],
    df["Close"],
    label="Reliance Closing Price"
)

plt.title("Reliance Industries - Historical Stock Price")
plt.xlabel("Date")
plt.ylabel("Price (INR)")
plt.legend()
plt.grid(True)

plt.tight_layout()
plt.savefig(PROJECT_ROOT / "reports" / "reliance_stock_chart.png")

print("Chart saved successfully!")
print("Date column type:", df["Date"].dtype)

plt.show()
