
from pathlib import Path
from datetime import datetime, date
import subprocess
import zipfile
import pandas as pd

MANIFEST = Path("reports/remaining_jump_audit_manifest.csv")
OUTPUT = Path("data/nse_bhavcopy")
OUTPUT.mkdir(parents=True, exist_ok=True)

# NSE switched from legacy CM bhavcopy to UDiFF on 8 July 2024.
UDIFF_START = date(2024, 7, 8)

df = pd.read_csv(MANIFEST)
df["Date"] = pd.to_datetime(df["Date"]).dt.strftime("%Y-%m-%d")
dates = sorted(df["Date"].unique())

downloaded = []
reused = []
failed = []

def download_and_extract(url, zip_path, expected_csv):
    result = subprocess.run([
        "curl", "-fL", "--retry", "3",
        "-A", "Mozilla/5.0",
        url, "-o", str(zip_path)
    ])

    if result.returncode != 0:
        raise RuntimeError("Download failed")

    with zipfile.ZipFile(zip_path) as archive:
        bad_file = archive.testzip()
        if bad_file:
            raise RuntimeError(f"Corrupt ZIP member: {bad_file}")

        names = archive.namelist()
        matching = [n for n in names if Path(n).name == expected_csv]

        if len(matching) != 1:
            raise RuntimeError(
                f"Expected {expected_csv} in ZIP; found {matching}"
            )

        # Extract only the expected CSV into the common output folder.
        with archive.open(matching[0]) as source:
            destination = OUTPUT / expected_csv
            destination.write_bytes(source.read())

    if not (OUTPUT / expected_csv).exists():
        raise RuntimeError("Expected CSV was not extracted")

for date_text in dates:
    dt = datetime.strptime(date_text, "%Y-%m-%d").date()
    ymd = dt.strftime("%Y%m%d")

    if dt < UDIFF_START:
        csv_name = f"cm{dt.strftime('%d%b%Y').upper()}bhav.csv"
        zip_name = f"{csv_name}.zip"

        url = (
            "https://nsearchives.nseindia.com/content/"
            f"historical/EQUITIES/{dt.year}/"
            f"{dt.strftime('%b').upper()}/{zip_name}"
        )
    else:
        csv_name = f"BhavCopy_NSE_CM_0_0_0_{ymd}_F_0000.csv"
        zip_name = f"{csv_name}.zip"

        url = (
            "https://nsearchives.nseindia.com/content/cm/"
            f"{zip_name}"
        )

    # Check the common output folder and project root.
    candidates = [
        OUTPUT / csv_name,
        Path(csv_name),
    ]

    if any(path.exists() for path in candidates):
        reused.append(date_text)
        print(f"REUSE      {date_text}  {csv_name}")
        continue

    zip_path = OUTPUT / zip_name

    print(f"\nDOWNLOAD   {date_text}  {csv_name}")

    try:
        download_and_extract(url, zip_path, csv_name)
        downloaded.append(date_text)
        print(f"EXTRACTED  {OUTPUT / csv_name}")

    except Exception as exc:
        failed.append((date_text, str(exc)))
        print(f"FAILED     {date_text}: {exc}")

print("\n" + "=" * 75)
print("CORRECTED NSE BATCH DOWNLOAD SUMMARY")
print("=" * 75)
print(f"Unique dates in manifest : {len(dates)}")
print(f"Downloaded successfully  : {len(downloaded)}")
print(f"Already available        : {len(reused)}")
print(f"Failed                   : {len(failed)}")

if failed:
    print("\nFAILED DATES:")
    for date_text, reason in failed:
        print(f"{date_text}: {reason}")

# Verify every manifest date has its expected CSV.
missing = []

for date_text in dates:
    dt = datetime.strptime(date_text, "%Y-%m-%d").date()

    if dt < UDIFF_START:
        name = f"cm{dt.strftime('%d%b%Y').upper()}bhav.csv"
    else:
        name = f"BhavCopy_NSE_CM_0_0_0_{dt.strftime('%Y%m%d')}_F_0000.csv"

    if not (OUTPUT / name).exists() and not Path(name).exists():
        missing.append((date_text, name))

print(f"\nReports still missing     : {len(missing)}")

for date_text, name in missing:
    print(f"MISSING    {date_text}  {name}")

print("\nManifest retained:")
print(MANIFEST)
print("\nSource data and training data were not modified.")
