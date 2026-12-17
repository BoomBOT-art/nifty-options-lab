"""Download any missing NSE F&O bhavcopy files into data/, then load them."""
import io
import sys
import time
import urllib.error
import urllib.request
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import load

DATA = Path(__file__).resolve().parent.parent / "data"
URL = "https://nsearchives.nseindia.com/content/fo/{}.zip"
LOOKBACK_DAYS = 10  # catches up if the laptop was off


def fetch(day):
    """Return True if the file for `day` is present after this call."""
    name = f"BhavCopy_NSE_FO_0_0_0_{day:%Y%m%d}_F_0000.csv"
    target = DATA / name
    if target.exists():
        return True

    request = urllib.request.Request(URL.format(name), headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read()
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            content = archive.read(name)
    except urllib.error.HTTPError as error:
        # 404 is normal for holidays and for days not yet published.
        print(f"{day}: not downloaded (HTTP {error.code})")
        return False
    except (OSError, zipfile.BadZipFile, KeyError) as error:
        print(f"{day}: failed ({error})")
        return False

    temp = target.with_suffix(".part")
    temp.write_bytes(content)
    temp.replace(target)  # never leaves a half-written CSV
    print(f"{day}: downloaded")
    return True


def main():
    DATA.mkdir(exist_ok=True)
    today = datetime.now(timezone(timedelta(hours=5, minutes=30))).date()
    available = 0
    for back in range(LOOKBACK_DAYS, -1, -1):
        day = today - timedelta(days=back)
        if day.weekday() < 5:  # Monday to Friday
            available += fetch(day)
            time.sleep(1)  # be gentle with the server
    if not available:
        sys.exit("No files available. NSE may be blocking the script.")
    load.main()


if __name__ == "__main__":
    main()
