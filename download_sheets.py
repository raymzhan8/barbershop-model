import os
import requests
import xml.etree.ElementTree as ET
from urllib.parse import urlparse

BASE_URL = "http://www.barbershoptags.com/api.php"

SHEETS_DIR = "./tags-sheets"
os.makedirs(SHEETS_DIR, exist_ok=True)

PAGE_SIZE = 100   # how many tags per page
start_index = 1   # 'start' is 1-based in the API


def sanitize_title(title: str) -> str:
    """Make a filesystem-safe title."""
    return "".join(c if c.isalnum() or c in " _-" else "_" for c in title)


# ---------------------------------
# 1. Find which tag IDs we already have sheet music for
# ---------------------------------
existing_ids = set()

for fname in os.listdir(SHEETS_DIR):
    # We only care about typical sheet extensions here
    if not fname.lower().endswith((".pdf", ".png", ".jpg", ".jpeg", ".gif")):
        continue

    prefix = fname.split("_", 1)[0]
    if prefix.isdigit():
        existing_ids.add(int(prefix))

print(f"Already have sheet music for {len(existing_ids)} tag IDs.")


# ---------------------------------
# 2. Page through tags with SheetMusic=Yes
# ---------------------------------
while True:
    print(f"\n=== Fetching tags with sheet music starting at index {start_index} ===")

    params = {
        "SheetMusic": "Yes",
        "start": start_index,
        "n": PAGE_SIZE,
        "fldlist": "id,Title,SheetMusic",
        # "client": "RaymondSheetsScript",  # optional
    }

    try:
        resp = requests.get(BASE_URL, params=params, timeout=30)
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"  ! HTTP error when start={start_index}: {e}")
        break

    try:
        root = ET.fromstring(resp.text)
    except ET.ParseError as e:
        print(f"  ! XML parse error when start={start_index}: {e}")
        break

    tags = root.findall("tag")
    if not tags:
        print("No more tags returned — done.")
        break

    print(f"  -> Got {len(tags)} tags in this page")

    for tag_el in tags:
        tag_id_text = tag_el.findtext("id")
        if tag_id_text is None or not tag_id_text.isdigit():
            print("  ! Tag without numeric <id>, skipping")
            continue

        tag_id = int(tag_id_text)

        # Skip if we already have ANY sheet file for this tag
        if tag_id in existing_ids:
            print(f"  -> Already have sheet for tag_id={tag_id}, skipping")
            continue

        title = tag_el.findtext("Title", default=f"tag_{tag_id}") or f"tag_{tag_id}"
        title = title.strip() or f"tag_{tag_id}"

        sheet_el = tag_el.find("SheetMusic")
        if sheet_el is None or not (sheet_el.text and sheet_el.text.strip()):
            print(f"  ! Tag {tag_id} ('{title}') has no SheetMusic URL, skipping")
            continue

        url = sheet_el.text.strip()
        file_type = (sheet_el.get("type") or "").lower()

        # Decide extension
        if file_type in ("pdf", "png", "jpg", "jpeg", "gif"):
            ext = "." + file_type
        else:
            # Fallback: derive from URL path, or default to .bin
            path = urlparse(url).path
            _, ext = os.path.splitext(path)
            if not ext:
                ext = ".bin"

        safe_title = sanitize_title(title)
        filename = f"{tag_id:05d}_{safe_title}{ext}"
        out_path = os.path.join(SHEETS_DIR, filename)

        if os.path.exists(out_path):
            print(f"  -> File already exists at {out_path}, skipping download")
            existing_ids.add(tag_id)
            continue

        print(f"  -> Downloading sheet for tag {tag_id}: '{title}' as {ext} from {url}")

        try:
            file_resp = requests.get(url, stream=True, timeout=60)
            file_resp.raise_for_status()
        except requests.RequestException as e:
            print(f"  ! Error downloading sheet for tag {tag_id}: {e}")
            continue

        with open(out_path, "wb") as f:
            for chunk in file_resp.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)

        print(f"     Saved sheet music to {out_path}")
        existing_ids.add(tag_id)  # mark as done for this tag

    # move to the next page
    start_index += len(tags)

print("Finished downloading all remaining sheet music files.")
