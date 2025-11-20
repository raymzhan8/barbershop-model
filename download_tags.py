import os
import requests
import xml.etree.ElementTree as ET

BASE_URL = "http://www.barbershoptags.com/api.php"

TAGS_DIR = "./tags"
os.makedirs(TAGS_DIR, exist_ok=True)

PAGE_SIZE = 100   # how many tags per API call
start_index = 1   # tags are 1-based in this API


def sanitize_title(title: str) -> str:
    """Make a filesystem-safe title."""
    return "".join(c if c.isalnum() or c in " _-" else "_" for c in title)


while True:
    print(f"\n=== Fetching tags starting at index {start_index} ===")

    # Use start/n pagination instead of id
    params = {
        "start": start_index,
        "n": PAGE_SIZE,
        "fldlist": "id,Title,AllParts",
        # optional: "client": "RaymondScript",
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
        tag_id = tag_el.findtext("id")
        if tag_id is None:
            print("  ! Tag without <id>, skipping")
            continue

        title = tag_el.findtext("Title", default=f"tag_{tag_id}") or f"tag_{tag_id}"
        title = title.strip() or f"tag_{tag_id}"

        allparts_el = tag_el.find("AllParts")
        if allparts_el is None or not (allparts_el.text and allparts_el.text.strip()):
            print(f"  ! Tag {tag_id} ('{title}') has no AllParts audio, skipping")
            continue

        audio_url = allparts_el.text.strip()
        print(f"  -> Tag {tag_id}: '{title}' | AllParts URL: {audio_url}")

        safe_title = sanitize_title(title)
        audio_filename = os.path.join(
            TAGS_DIR,
            f"{int(tag_id):05d}_{safe_title}_AllParts.mp3",  # zero-padded ID
        )

        if os.path.isfile(audio_filename):
            print(f"     Audio already exists at {audio_filename}, skipping download")
            continue

        # Download MP3
        try:
            audio_resp = requests.get(audio_url, stream=True, timeout=30)
            audio_resp.raise_for_status()
        except requests.RequestException as e:
            print(f"  ! Error downloading audio for tag {tag_id}: {e}")
            continue

        with open(audio_filename, "wb") as f:
            for chunk in audio_resp.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)

        print(f"     Saved audio to {audio_filename}")

    # Move to the next page
    start_index += len(tags)

print("Finished downloading all available tags with AllParts audio.")