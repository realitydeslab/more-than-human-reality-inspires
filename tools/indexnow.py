#!/usr/bin/env python3
"""Tell Bing, Yandex, Seznam, Naver (IndexNow) about every URL in the live sitemap.

Run after a publish has gone live:  python3 tools/indexnow.py [https://host]
The key file /<KEY>.txt at the site root proves ownership; the key is public by design.
"""
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
from urllib.parse import urlparse

KEY = "3270cca7e9ed6df965bbdca2cbdec689"
SITE = (sys.argv[1] if len(sys.argv) > 1 else "https://more-than-human.reality.design").rstrip("/")


def main() -> None:
    host = urlparse(SITE).netloc
    with urllib.request.urlopen(f"{SITE}/sitemap.xml", timeout=30) as r:
        root = ET.fromstring(r.read())
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    urls = [loc.text.strip() for loc in root.iter(f"{ns}loc") if loc.text]
    body = json.dumps({"host": host, "key": KEY, "keyLocation": f"https://{host}/{KEY}.txt", "urlList": urls}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body, method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            status = r.status
    except urllib.error.HTTPError as e:
        status = e.code
    print(f"IndexNow: HTTP {status}, {len(urls)} URLs sent for {host}")
    sys.exit(0 if status in (200, 202) else 1)


if __name__ == "__main__":
    main()
