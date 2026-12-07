import urllib.request
import zipfile
from pathlib import Path

URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
LANDING = Path("data/landing")

def main() -> None:
    LANDING.mkdir(parents=True, exist_ok=True)
    if list(LANDING.glob("*xlsx")):
        print("already downloaded")
        return

    zip_path = LANDING / "online_retail_ii.zip"
    print(f"downloading {URL}")
    urllib.request.urlretrieve(URL, zip_path)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(LANDING)

    for f in LANDING.glob("*xlsx"):
        print(f"{f.name}: {f.stat().st_size / 1e6:.1f} MB")

if __name__ == "__main__":
    main()