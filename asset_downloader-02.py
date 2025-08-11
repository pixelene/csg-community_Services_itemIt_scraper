import time
import json
import base64
import re
import mimetypes
import requests
from collections import defaultdict
from pathlib import Path
from bs4 import BeautifulSoup

# Network-capturing Selenium
from seleniumwire import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from webdriver_manager.chrome import ChromeDriverManager
from subprocess import DEVNULL

# ─── Config ─────────────────────────────────────────────────────────────
ITEM_ID_LIST = r"C:\Development\Repos-work\csg-Community-Services-Itemit-recovery\extracted_item_links\item_links.txt"
HEADERS_FILE = r"C:\Development\Repos-work\csg-Community-Services-Itemit-recovery\headers.json"
OUTPUT_BASE_DIR = Path(r"C:\Development\Repos-work\csg-Community-Services-Itemit-recovery\page\output")

WEB_BASE = "https://web.itemit.com"
API_BASE = "https://api.itemit.com/v1"
ITEM_URL_PREFIX = WEB_BASE + "/items/"

EMAIL = "phil.morgan@csltd.org.uk"
PASSWORD = "Agria9600SwoziAsset1!"

# Keep only best version per filename by default
KEEP_ALL_DUPLICATES = False  # set True to save all versions with (2), (3), ... suffixes

# ─── Load API headers ───────────────────────────────────────────────────
with open(HEADERS_FILE, "r", encoding="utf-8") as f:
    API_HEADERS = json.load(f)
API_HEADERS.update({
    "Accept": "*/*",
    "Origin": WEB_BASE,
    "Referer": WEB_BASE + "/",
})

# ─── Selenium setup ─────────────────────────────────────────────────────
def build_driver():
    # Bound Selenium-Wire memory usage
    seleniumwire_options = {
        'max_entries': 300,
        'capture_headers': False,
        'capture_request_body': False,
        'capture_response_body': True,   # keep bodies; we'll clear them after use
        'suppress_connection_errors': True,
    }

    options = Options()
    options.add_argument("--start-maximized")
    options.add_argument("window-size=1920,1080")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36")
    # options.add_argument("--headless=new")  # optional
    options.add_experimental_option("excludeSwitches", ["enable-logging"])

    service = Service(ChromeDriverManager().install(), log_output=DEVNULL)

    driver = webdriver.Chrome(
        service=service,
        options=options,
        seleniumwire_options=seleniumwire_options
    )

    # NOTE: No driver.scopes yet — we apply it *after* login succeeds.
    # NOTE: No response_interceptor — we don't touch bodies before Chrome sees them.

    return driver

# ─── Helpers ────────────────────────────────────────────────────────────
ATTACHMENTS_EXPAND_SELECTORS = [
    r"#__next > main > div:nth-child(2) > section > div.sc-37fb184d-0.bmzpVD > div.sc-37fb184d-3.lkLDgD > div:nth-child(6) > div > header > div.cursor-pointer.flex.items-center.justify-center.shadow-xs.bg-primary-50.hover\:bg-primary-100.p-1.mb-auto.rounded-lg.transition-transform.duration-200",
    "section div.cursor-pointer.flex.items-center.justify-center.shadow-xs.bg-primary-50",
    "section header div.cursor-pointer.flex.items-center.justify-center",
    "section header div.cursor-pointer",
    "div.cursor-pointer.flex.items-center.justify-center",
]

MAGIC = {
    b"%PDF": ".pdf",
    b"\x89PNG": ".png",
    b"PK\x03\x04": ".zip",
    b"GIF8": ".gif",
    b"\xFF\xD8\xFF": ".jpg",
}

def magic_ext(data: bytes) -> str | None:
    for sig, ext in MAGIC.items():
        if data.startswith(sig):
            return ext
    return None

def save_response_binary(resp: requests.Response, dest_path: Path) -> bool:
    """Avoid saving error HTML/JSON as binary; log a tiny preview if so."""
    ct = (resp.headers.get("Content-Type") or "").lower()
    cd = resp.headers.get("Content-Disposition", "")
    cl = resp.headers.get("Content-Length")
    print(f"   ↳ HTTP {resp.status_code} | Content-Type={ct!r} | Length={cl} | CD={cd!r}")
    head = resp.content[:256]

    if "application/json" in ct or "text/html" in ct or ct.startswith("text/"):
        try:
            preview = resp.text[:500]
        except Exception:
            preview = repr(head[:200])
        err_path = dest_path.with_suffix(dest_path.suffix + ".error.txt")
        err_path.write_text(preview if isinstance(preview, str) else str(preview), encoding="utf-8", errors="ignore")
        print(f"   ❌ Not a binary file. Wrote error preview: {err_path}")
        return False

    if dest_path.suffix == "":
        ext = magic_ext(head) or (mimetypes.guess_extension(ct) or "")
        if ext:
            dest_path = dest_path.with_suffix(ext)

    with open(dest_path, "wb") as f:
        for chunk in resp.iter_content(8192):
            if chunk:
                f.write(chunk)
    print(f"   ✅ Saved: {dest_path}")
    return True


def click_attachments_expand(driver, timeout=10):
    last_err = None
    for sel in ATTACHMENTS_EXPAND_SELECTORS:
        try:
            el = WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, sel))
            )
            snippet = el.get_attribute("outerHTML")[:200].replace("\n", " ")
            print(f"➡️ Using selector: {sel}\n   element: {snippet}...")
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
            time.sleep(0.25)
            driver.execute_script("arguments[0].click();", el)
            return True
        except Exception as e:
            last_err = e
            continue
    print(f"⚠️ Could not expand attachments (last error: {last_err})")
    return False

def wait_for_any_attachment_rows(driver, timeout=12):
    def rows_present(_):
        table_rows = driver.find_elements(By.CSS_SELECTOR, "tr.uploaded-files-table-row")
        list_rows  = driver.find_elements(By.CSS_SELECTOR, "ul li.sc-b0197682-1, ul li.hnuczj, ul li[class*='uploaded']")
        return (table_rows, list_rows) if (table_rows or list_rows) else None

    start = time.time()
    while time.time() - start < timeout:
        result = rows_present(driver)
        if result:
            table_rows, list_rows = result
            if table_rows:
                return table_rows, "table"
            if list_rows:
                return list_rows, "list"
        time.sleep(0.2)
    return [], None

def safe_filename(name: str) -> str:
    name = name.strip().replace('"', '')
    name = name.replace('/', '').replace('\\', '')
    return re.sub(r'[<>:"/\\|?*]', "_", name)

# Recursive JSON scanner to find file-like dicts
NAME_KEYS = ("originalFileName", "fileName", "name", "title")
UUID_KEYS = ("uuid", "fileId", "id", "fileUUID")

def iter_filelike_dicts(obj):
    """Yield dicts that look like file records: has a name key and a uuid/id key."""
    try:
        if isinstance(obj, dict):
            keys = obj.keys()
            if any(k in obj and isinstance(obj[k], str) and obj[k].strip() for k in NAME_KEYS) and \
               any(k in obj and isinstance(obj[k], str) and obj[k].strip() for k in UUID_KEYS):
                yield obj
            for v in obj.values():
                yield from iter_filelike_dicts(v)
        elif isinstance(obj, list):
            for it in obj:
                yield from iter_filelike_dicts(it)
    except Exception:
        return

def build_filename_entries_for_item(driver, item_id: str):
    """
    Scan ALL JSON responses captured so far, but only keep entries whose URL mentions this item_id.
    Returns {filename: [ {uuid, size, created}, ... ]}
    """
    mapping = defaultdict(list)
    total_checked = 0
    for req in getattr(driver, "requests", []):
        if not req.response:
            continue
        url = req.url
        if item_id not in url:
            continue
        ctype = (req.response.headers or {}).get("Content-Type", "").lower()
        if "application/json" not in ctype:
            continue
        body = getattr(req.response, "body", b"") or b""
        if not body:
            continue
        total_checked += 1
        try:
            data = json.loads(body.decode("utf-8", "ignore"))
        except Exception:
            continue
        found_this = 0
        for rec in iter_filelike_dicts(data):
            name = None
            for nk in NAME_KEYS:
                if rec.get(nk):
                    name = rec[nk].strip()
                    break
            uid = None
            for uk in UUID_KEYS:
                if rec.get(uk):
                    uid = rec[uk].strip()
                    break
            if not name or not uid:
                continue
            size = rec.get("size") or rec.get("fileSize") or rec.get("contentLength")
            try:
                size = int(size)
            except Exception:
                size = None
            created = rec.get("createdAt") or rec.get("updatedAt") or rec.get("uploadedAt")
            entry = {"uuid": uid, "size": size, "created": created, "source": url}
            if entry not in mapping[name]:
                mapping[name].append(entry)
                found_this += 1
        if found_this:
            print(f"🔗 {found_this} file refs found in: {url}")
    print(f"🔎 JSON responses scanned (for {item_id}): {total_checked} | total filenames mapped: {len(mapping)}")
    return mapping

def pick_best_entry(entries):
    """Prefer largest size; fallback to newest created; then first."""
    def key(e):
        sz = e.get("size")
        sz = sz if isinstance(sz, int) else -1
        ts = e.get("created") or ""
        return (sz, ts)
    return sorted(entries, key=key, reverse=True)[0]

# Light Chrome cleanup to curb bloat (cache only; do not clear cookies)
def light_cleanup(driver):
    try:
        driver.execute_cdp_cmd("Network.clearBrowserCache", {})
    except Exception:
        pass

# ─── Main ───────────────────────────────────────────────────────────────

def main():
    OUTPUT_BASE_DIR.mkdir(parents=True, exist_ok=True)
    driver = build_driver()
    # Reuse a single HTTP session for downloads
    session = requests.Session()
    session.headers.update(API_HEADERS)
    try:
        # Login (original flow)
        driver.get(WEB_BASE + "/login")
        WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.ID, "login-email")))
        driver.find_element(By.ID, "login-email").send_keys(EMAIL)
        WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, "//button[normalize-space(text())='Log in']"))).click()
        WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.NAME, "password")))
        driver.find_element(By.NAME, "password").send_keys(PASSWORD)
        driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
        WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.TAG_NAME, "header")))
        print("✅ Login successful.")

        # AFTER login: limit capture to API only to reduce memory
        if hasattr(driver, "scopes"):
            driver.scopes = [
                r".*api\.itemit\.com/.*",
                r".*web\.itemit\.com/.*",
            ]
        with open(ITEM_ID_LIST, "r", encoding="utf-8") as fh:
            for line in fh:
                item_id = line.strip()
                if not item_id:
                    continue

                item_url = f"{ITEM_URL_PREFIX}{item_id}"
                print(f"\n🔗 {item_url}")
                if hasattr(driver, "requests"):
                    driver.requests.clear()

                driver.get(item_url)
                try:
                    WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.ID, "item_profile_name")))
                except TimeoutException:
                    print("⚠️ Item page load timeout, skipping.")
                    continue

                # Grab serial for folder
                soup = BeautifulSoup(driver.page_source, "lxml")
                matches = soup.select("body span.fGjTBo span")
                if not matches:
                    print("❌ No serial found, skipping.")
                    continue
                serial = matches[0].get_text(strip=True).replace('"', '').replace('/', '').replace('\\', '').replace('\n', '')
                folder = OUTPUT_BASE_DIR / re.sub(r'[<>:"/\\|?*]', "_", serial)
                folder.mkdir(parents=True, exist_ok=True)
                print(f"📁 Folder: {folder}")

                # Save avatar 
                try:
                    el = WebDriverWait(driver, 5).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, 'div.bdQJlW > figure > img[src^="data:image/"]'))
                    )
                    src = el.get_attribute("src") or ""
                    if src.startswith("data:image/"):
                        m = re.match(r"data:image/(?P<ext>\w+);base64,(?P<data>.+)", src)
                        if m:
                            ext = m.group("ext")
                            out_img = folder / f"{re.sub(r'[<>:\"/\\\\|?*]', '_', serial)}.{ext}"
                            out_img.write_bytes(base64.b64decode(m.group("data")))
                            print(f"🖼️ Avatar saved: {out_img}")
                        else:
                            print("⚠️ Avatar data URI format didn’t match expected pattern.")

                except Exception:
                    print("ℹ️ No avatar element or couldn’t fetch it.")

                # Expand attachments panel
                if not click_attachments_expand(driver):
                    print("⚠️ Could not expand attachments panel.")
                    continue

                # Wait for UI rows (for logging); mapping comes from JSON scan
                rows, mode = wait_for_any_attachment_rows(driver, timeout=12)
                visible_files = []
                if rows:
                    if mode == "table":
                        for row in rows:
                            try:
                                td = row.find_element(By.CSS_SELECTOR, "td.delimiter")
                                name = (td.get_attribute("title") or td.find_element(By.CSS_SELECTOR, "button").text).strip()
                                if name:
                                    visible_files.append(name)
                            except Exception:
                                pass
                    else:
                        for li in rows:
                            try:
                                name = li.get_attribute("title")
                                if not name:
                                    btns = li.find_elements(By.TAG_NAME, "button")
                                    if btns:
                                        name = btns[0].text.strip()
                                if not name:
                                    txt = li.text.strip().splitlines()
                                    name = txt[0] if txt else None
                                if name:
                                    visible_files.append(name)
                            except Exception:
                                pass
                print(f"📄 Visible attachments ({mode or 'unknown'}): {len(visible_files)}")
                print("📝 Files listed:", visible_files)

                # Give time for XHRs to settle, then scan all JSON for file refs (scoped to item_id)
                time.sleep(1.2)
                name_to_entries = build_filename_entries_for_item(driver, item_id)

                # Download each file; dedupe unless KEEP_ALL_DUPLICATES=True
                for filename in visible_files:
                    entries = name_to_entries.get(filename) or []
                    if not entries:
                        # case-insensitive fallback
                        for k, v in name_to_entries.items():
                            if k.casefold() == filename.casefold():
                                entries = v
                                break
                    if not entries:
                        print(f"❌ No UUIDs discovered for '{filename}' — skipping")
                        continue

                    if not KEEP_ALL_DUPLICATES and len(entries) > 1:
                        entries = [pick_best_entry(entries)]

                    for idx, info in enumerate(entries, start=1):
                        uid = info.get("uuid")
                        if not uid:
                            continue
                        suffix = "" if idx == 1 else f" ({idx})"
                        out_name = f"{filename}{suffix}"
                        out_path = folder / re.sub(r'[<>:"/\\|?*]', "_", out_name)
                        url = f"{API_BASE}/files/{uid}/content"
                        print(f"⬇️ {out_name}  ←  {url}")
                        try:
                            with session.get(url, stream=True, timeout=30) as r:
                                if r.status_code == 200:
                                    if not save_response_binary(r, out_path):
                                        print(f"   ❌ Non-binary for {out_name}; see .error.txt")
                                else:
                                    print(f"   ❌ HTTP {r.status_code} for {out_name}")
                        except Exception as e:
                            print(f"   ❌ Download error for {out_name}: {e}")

                # Free captured network data to avoid gradual slowdown
                try:
                    for req in list(getattr(driver, "requests", [])):
                        try:
                            if req.response is not None:
                                req.response.body = None
                        except Exception:
                            pass
                    if hasattr(driver, "requests"):
                        driver.requests.clear()
                except Exception:
                    pass

                # Light Chrome cleanup per item (cache only)
                light_cleanup(driver)

    finally:
        try:
            driver.quit()
        except Exception:
            pass
        print("🚪 Browser closed.")

if __name__ == "__main__":
    main()
