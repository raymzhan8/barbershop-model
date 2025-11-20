import requests
import xml.etree.ElementTree as ET

BASE_URL = "http://www.barbershoptags.com/api.php"

def get_tag_by_id(tag_id: int):
    params = {
        "id": tag_id,
        "fldlist": "id,Title,AllParts,Recording,Quartet,Rating,Downloaded",
        # "client": "YourScriptName",  # optional
    }
    resp = requests.get(BASE_URL, params=params, timeout=30)
    resp.raise_for_status()

    root = ET.fromstring(resp.text)
    tag_el = root.find("tag")
    if tag_el is None:
        raise ValueError(f"No <tag> element found for id={tag_id}")
    return tag_el

# Example usage:
tag_id = 66
tag_el = get_tag_by_id(tag_id)

tag_id_text = tag_el.findtext("id")
title       = tag_el.findtext("Title")
allparts    = tag_el.findtext("AllParts")
recording   = tag_el.findtext("Recording")
quartet     = tag_el.findtext("Quartet")
rating      = tag_el.findtext("Rating")
downloaded  = tag_el.findtext("Downloaded")

print(f"id:         {tag_id_text}")
print(f"title:      {title}")
print(f"AllParts:   {allparts}")
print(f"Recording:  {recording}")
print(f"Quartet:    {quartet}")
print(f"Rating:     {rating}")
print(f"Downloaded: {downloaded}")