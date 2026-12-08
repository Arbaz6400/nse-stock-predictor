
from pathlib import Path
from datetime import date
import io
import zipfile
import requests
import pandas as pd


SOURCE = Path("reports/full_daily_data_anomalies.csv")
MANIFEST = Path("reports/volume_audit_manifest.csv")
NSE_DIR = Path("data/nse_bhavcopy")

NSE_DIR.mkdir(parents=True, exist_ok=True)

# ------------------------------------------------------------
# LOAD ALL VOLUME ANOMALIES
# ------------------------------------------------------------

df = pd.read_csv(SOURCE)
df["Date"] = pd.to_datetime(df["Date"]).dt.date

spikes = df["Volume_Ratio_20D"] >= 5.0
collapses = df["Volume_Ratio_20D"] <= 0.20

manifest = df[spikes | collapses].copy()

manifest["Volume_Anomaly_Type"] = "SPIKE"
manifest.loc[collapses[spikes | collapses], "Volume_Anomaly_Type"] = "COLLAPSE"

manifest = manifest.sort_values(["Date", "Ticker"])

manifest.to_csv(MANIFEST, index=False)

unique_dates = sorted(manifest["Date"].unique())

print("=" * 70)
print("VOLUME ANOMALY NSE BATCH PREPARATION")
print("=" * 70)
print(f"Observations : {len(manifest)}")
print(f"Unique dates : {len(unique_dates)}")
print(f"Spikes       : {spikes.sum()}")
print(f"Collapses    : {collapses.sum()}")
print(f"Manifest     : {MANIFEST}")


# ------------------------------------------------------------
# FIND EXISTING NSE FILES
# ------------------------------------------------------------

def expected_filename(dt):
    if dt < date(2024, 7, 8):
        month = dt.strftime("%b").upper()
        return f"cm{dt.day:02d}{month}{dt.year}bhav.csv"

    return (
        f"BhavCopy_NSE_CM_0_0_0_"
        f"{dt.strftime('%Y%m%d')}_F_0000.csv"
    )


def find_existing_file(name):
    for directory in [NSE_DIR, Path(".")]:
        if not directory.exists():
            continue

        for path in directory.iterdir():
            if path.is_file() and path.name.lower() == name.lower():
                return path

    return None


# ------------------------------------------------------------
# NSE ARCHIVE URL
# ------------------------------------------------------------

def archive_url(dt):
    if dt < date(2024, 7, 8):
        month = dt.strftime("%b").upper()
        filename = f"cm{dt.day:02d}{month}{dt.year}bhav.csv.zip"

        return (
            "https://nsearchives.nseindia.com/content/"
            f"historical/EQUITIES/{dt.year}/{month}/{filename}"
        )

    filename = (
        f"BhavCopy_NSE_CM_0_0_0_"
        f"{dt.strftime('%Y%m%d')}_F_0000.csv.zip"
    )

    return (
        "https://nsearchives.nseindia.com/content/cm/"
        f"{filename}"
    )


# ------------------------------------------------------------
# DOWNLOAD MISSING NSE REPORTS
# ------------------------------------------------------------

session = requests.Session()

session.headers.update({
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) "
        "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
    ),
    "Accept": "*/*",
    "Referer": "https://www.nseindia.com/",
})

downloaded = 0
already_available = 0
failed = []

for dt in unique_dates:

    name = expected_filename(dt)
    existing = find_existing_file(name)

    if existing:
        already_available += 1
        print(f"AVAILABLE  {dt}  {existing}")
        continue

    url = archive_url(dt)

    try:
        response = session.get(url, timeout=45)
        response.raise_for_status()

        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            csv_files = [
                item for item in archive.namelist()
                if item.lower().endswith(".csv")
            ]

            if not csv_files:
                raise ValueError("ZIP contains no CSV file")

            content = archive.read(csv_files[0])

        output_path = NSE_DIR / name
        output_path.write_bytes(content)

        # Basic CSV validation
        check = pd.read_csv(output_path, nrows=2)

        if check.empty or len(check.columns) < 5:
            raise ValueError("Downloaded CSV appears invalid")

        downloaded += 1
        print(f"DOWNLOADED {dt}  {output_path}")

    except Exception as exc:
        failed.append((dt, str(exc)))
        print(f"FAILED     {dt}  {exc}")


# ------------------------------------------------------------
# FINAL SUMMARY
# ------------------------------------------------------------

print("\n" + "=" * 70)
print("DOWNLOAD SUMMARY")
print("=" * 70)

print(f"Unique dates       : {len(unique_dates)}")
print(f"Already available  : {already_available}")
print(f"Downloaded         : {downloaded}")
print(f"Failed             : {len(failed)}")
print(f"Missing reports    : {len(failed)}")

if failed:
    print("\nDATES NEEDING ATTENTION:")
    for dt, reason in failed:
        print(f"{dt}: {reason}")

print("\nManifest saved:", MANIFEST)
print("NSE directory:", NSE_DIR)
print("Source market data modified: NO")
print("Training data modified: NO")
