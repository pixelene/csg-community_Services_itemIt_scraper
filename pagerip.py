import os
import re
import base64
import logging
from pathlib import Path
from bs4 import BeautifulSoup

# ─── Configure Logging ─────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# ─── Constants ────────────────────────────────────────────────────────────────
HTML_FILE_PATH = Path("page/sample-02.html")
OUTPUT_BASE_DIR = Path("C:/Development/Repos-work/csg-Community-Services-Itemit-recovery/page/output")
DEFAULT_FOLDER_NAME = "MyNewFolder"


# ─── Functions ────────────────────────────────────────────────────────────────
def extract_serial(html_file: Path) -> str | None:
    if not html_file.exists():
        logging.error(f"❌ File not found: {html_file}")
        return None

    html_content = html_file.read_text(encoding="utf-8", errors="ignore")
    soup = BeautifulSoup(html_content, "lxml")
    matches = soup.select("body span.fGjTBo span")

    if not matches:
        logging.warning("❌ No matching items found.")
        return None
    elif len(matches) == 1:
        logging.info("✅ Found 1 item.")
    else:
        logging.warning(f"⚠️ Found {len(matches)} items. Using the first one.")

    serial_text = (
        matches[0].get_text(strip=True)
        .replace('"', '')
        .replace('/', '')
        .replace('\n', '')
    )
    return serial_text


def sanitize_folder_name(name: str) -> str:
    return re.sub(r'[<>:"/\\|?*]', '_', name)


def create_output_folder(base_path: Path, folder_name: str) -> Path:
    sanitized_name = sanitize_folder_name(folder_name or DEFAULT_FOLDER_NAME)
    folder_path = base_path / sanitized_name
    try:
        folder_path.mkdir(parents=True, exist_ok=True)
        logging.info(f"📁 Folder created or already exists: {folder_path}")
    except Exception as e:
        logging.error(f"❌ Failed to create folder: {e}")
        raise
    return folder_path


def extract_and_save_image(html_file: Path, output_dir: Path, image_name: str) -> bool:
    """
    Extracts a base64-encoded image from the HTML file and saves it as a PNG.

    Args:
        html_file (Path): Path to the HTML file.
        output_dir (Path): Directory where image will be saved.
        image_name (str): Image filename (without extension).

    Returns:
        bool: True if image was saved, False otherwise.
    """
    logging.info("🔍 Attempting to extract embedded base64 image...")
    if not html_file.exists():
        logging.error(f"❌ HTML file not found: {html_file}")
        return False

    html_content = html_file.read_text(encoding="utf-8", errors="ignore")
    soup = BeautifulSoup(html_content, "lxml")

    img_tag = soup.select_one('img[alt="avatar"][src^="data:image/"]')

    if not img_tag:
        logging.warning("❌ No base64 image found in HTML.")
        return False

    src = img_tag.get("src")
    match = re.match(r"data:image/(?P<ext>\w+);base64,(?P<data>.+)", src)

    if not match:
        logging.error("❌ Failed to parse base64 image data.")
        return False

    ext = match.group("ext")
    image_data = match.group("data")

    try:
        image_bytes = base64.b64decode(image_data)
        output_path = output_dir / f"{sanitize_folder_name(image_name)}.{ext}"

        with open(output_path, "wb") as f:
            f.write(image_bytes)
            logging.info(f"🖼️ Image saved to: {output_path}")
        return True
    except Exception as e:
        logging.error(f"❌ Failed to save image: {e}")
        return False


# ─── Main Execution ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    serial = extract_serial(HTML_FILE_PATH)

    if serial:
        logging.info(f"🔑 Extracted Serial: {serial}")
        folder_name = serial
    else:
        logging.warning("⚠️ Using default folder name.")
        folder_name = DEFAULT_FOLDER_NAME

    output_folder = create_output_folder(OUTPUT_BASE_DIR, folder_name)

    # Attempt to extract and save image
    extract_and_save_image(HTML_FILE_PATH, output_folder, folder_name)
