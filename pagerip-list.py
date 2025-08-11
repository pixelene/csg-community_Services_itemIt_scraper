import os
import re
import requests
from bs4 import BeautifulSoup
from pathlib import Path

# ===== CONFIG =====
HTML_FILE_PATH = Path("page/list.html")
OUTPUT_DIR = Path("downloaded_assets")
API_BASE_URL = "https://api.itemit.com/v1/files"
API_KEY = "kIz4y1nzBVjQrM77HPLt8ljAYnOF0jPbYAVhgp2f"

HEADERS = {
    "x-api-key": API_KEY
}

# ===== SETUP =====
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

with open(HTML_FILE_PATH, encoding="utf-8") as f:
    soup = BeautifulSoup(f, "html.parser")

# ===== PARSE ENTRIES =====
section = soup.find("section", class_="igxGiH")
if not section:
    raise ValueError("Could not find <section class='igxGiH'>")

file_entries = section.find_all("li", class_="hnuczj")
if not file_entries:
    raise ValueError("No <li class='hnuczj'> found")

for i, entry in enumerate(file_entries, start=1):
    # Get filename
    name_tag = entry.find("span", class_="leading-tight")
    if not name_tag:
        print(f"[{i}] ?? No filename found in entry.")
        continue

    filename = name_tag.get_text(strip=True)
    if not filename:
        print(f"[{i}] ?? Filename is empty.")
        continue

    # Try to find UUIDs (they're sometimes in `data-*` attributes or hidden links)
    uuid_match = re.search(r'/v1/files/([a-f0-9-]+)/content', str(entry))
    if not uuid_match:
        print(f"[{i}] ?? No UUID found in entry for '{filename}'")
        continue

    file_uuid = uuid_match.group(1)
    file_url = f"{API_BASE_URL}/{file_uuid}/content"
    local_path = OUTPUT_DIR / filename

    print(f"[{i}] ?? Downloading '{filename}' from {file_url}")

    # Download the file
    try:
        r = requests.get(file_url, headers=HEADERS)
        r.raise_for_status()
        with open(local_path, "wb") as f:
            f.write(r.content)
        print(f"[{i}] ? Saved to {local_path}")
    except Exception as e:
        print(f"[{i}] ? Error downloading '{filename}': {e}")
