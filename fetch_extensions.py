#!/usr/bin/env python3
"""
Joomla Free Extensions Monitor - Fetcher
Fetches newly listed AND recently-updated free Joomla extensions from extensions.joomla.org
Now includes full descriptions from extension detail pages.
"""

import requests
from bs4 import BeautifulSoup
import json
import os
import sys
import time

BASE_URL = "https://extensions.joomla.org"
NEW_URL = f"{BASE_URL}/browse/new/"
UPDATED_URL = f"{BASE_URL}/browse/recently-updated/"
SEEN_FILE = "data/seen.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
}


def load_seen():
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE, "r") as f:
            return set(json.load(f))
    return set()


def save_seen(seen):
    os.makedirs(os.path.dirname(SEEN_FILE), exist_ok=True)
    with open(SEEN_FILE, "w") as f:
        json.dump(list(seen), f)


def fetch_page(url):
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return resp.text


def fetch_detail_description(ext_url):
    """Fetch full description from extension detail page."""
    try:
        time.sleep(1)  # Rate limiting
        html = fetch_page(ext_url)
        soup = BeautifulSoup(html, "html.parser")

        # Strategy 1: Get Introduction text
        intro = ""
        content_div = soup.select_one(".extension-content")
        if content_div:
            text = content_div.get_text(separator="\n", strip=True)
            # Extract text between "Introduction" and "Favourite" or "Full description"
            if "Introduction" in text:
                start = text.index("Introduction") + len("Introduction")
                end_markers = ["Favourite", "Full description", "Reviews"]
                end = len(text)
                for marker in end_markers:
                    if marker in text[start:]:
                        pos = start + text[start:].index(marker)
                        if pos < end:
                            end = pos
                intro = text[start:end].strip()

        # Strategy 2: Get Full Description from #description or .tab-pane
        full_desc = ""
        for sel in ["#description", ".tab-pane.active", ".core-body"]:
            el = soup.select_one(sel)
            if el:
                full_desc = el.get_text(separator=" ", strip=True)
                if full_desc:
                    break

        # Strategy 3: Get from .extension-description on listing (fallback)
        listing_desc = ""
        desc_el = soup.select_one(".extension-description")
        if desc_el:
            listing_desc = desc_el.get_text(strip=True)

        # Prefer Introduction (concise), then Full Description, then listing
        if intro and len(intro) > 30:
            # Limit Introduction to reasonable length
            return intro[:800]
        elif full_desc and len(full_desc) > 30:
            # Limit Full Description to reasonable length for translation
            return full_desc[:800]
        elif listing_desc:
            return listing_desc
        else:
            return ""

    except Exception as e:
        print(f"  Warning: Could not fetch detail for {ext_url}: {e}", file=sys.stderr)
        return ""


def parse_extensions(html, source="new"):
    soup = BeautifulSoup(html, "html.parser")
    extensions = []

    for ext_div in soup.select(".extension"):
        title_el = ext_div.select_one(".extension-title")
        if not title_el:
            continue
        name = title_el.get_text(strip=True)

        link_el = ext_div.select_one("a.extension-link")
        link = ""
        if link_el and link_el.get("href"):
            href = link_el["href"]
            link = BASE_URL + href if href.startswith("/") else href

        img_el = ext_div.select_one(".extension-image img")
        image_url = ""
        if img_el and img_el.get("src"):
            src = img_el["src"]
            image_url = BASE_URL + src if src.startswith("/") else src

        # Price badge moved to .extension-type .badge (site redesign)
        badge_el = ext_div.select_one(".extension-type .badge")
        price_type = badge_el.get_text(strip=True) if badge_el else "Unknown"

        cat_el = ext_div.select_one(".extension-category")
        category = cat_el.get_text(strip=True) if cat_el else ""

        # Get listing description as fallback
        desc_el = ext_div.select_one(".extension-description")
        listing_desc = desc_el.get_text(strip=True)[:500] if desc_el else ""

        extensions.append(
            {
                "name": name,
                "link": link,
                "image_url": image_url,
                "price_type": price_type,
                "category": category,
                "description": listing_desc,
                "source": source,
            }
        )

    return extensions


def enrich_with_details(extensions):
    """Fetch full descriptions from detail pages."""
    print(f"Fetching detail pages for {len(extensions)} extensions...", file=sys.stderr)
    for i, ext in enumerate(extensions):
        if ext.get("link"):
            print(f"  [{i+1}/{len(extensions)}] {ext['name']}...", file=sys.stderr)
            detail = fetch_detail_description(ext["link"])
            if detail and len(detail) > len(ext.get("description", "")):
                ext["description"] = detail
    return extensions


def get_emoji(name, category):
    name_lower = name.lower()
    cat_lower = category.lower()
    if "security" in name_lower or "security" in cat_lower:
        return "\U0001f512"
    elif "contact" in cat_lower or "call" in name_lower:
        return "\U0001f4de"
    elif "sitemap" in name_lower or "map" in cat_lower:
        return "\U0001f5fa\ufe0f"
    elif "auth" in name_lower or "login" in name_lower:
        return "\U0001f510"
    elif "health" in name_lower or "monitor" in name_lower:
        return "\U0001f493"
    elif "signature" in name_lower:
        return "\u270d\ufe0f"
    elif "notify" in name_lower or "notification" in cat_lower:
        return "\U0001f514"
    elif "goal" in name_lower or "progress" in name_lower:
        return "\U0001f3af"
    elif "team" in name_lower or "project" in cat_lower:
        return "\U0001f465"
    elif "score" in name_lower or "football" in name_lower:
        return "\u26bd"
    elif "article" in cat_lower or "content" in cat_lower:
        return "\U0001f4f0"
    elif "scan" in name_lower:
        return "\U0001f50d"
    else:
        return "\U0001f195"


PERSIAN_CATEGORIES = {
    "Scores & Results": "\u0646\u062a\u0627\u06cc\u062c \u0648 \u0627\u0645\u062a\u06cc\u0627\u0632\u0627\u062a",
    "Contact forms": "\u0641\u0631\u0645\u200c\u0647\u0627\u06cc \u062a\u0645\u0627\u0633",
    "Site Map": "\u0646\u0642\u0634\u0637\u0647 \u0633\u0627\u06cc\u062a",
    "Access & Security": "\u0627\u0645\u0646\u06cc\u062a \u0648 \u062f\u0633\u062a\u0631\u0633\u06cc",
    "Project & Task Management": "\u0645\u062f\u06cc\u0631\u06cc\u062a \u067e\u0631\u0648\u0698\u0647",
    "Contacts & Feedback": "\u0627\u0631\u062a\u0628\u0627\u0637\u0627\u062a \u0648 \u0628\u0627\u0632\u062e\u0648\u0631\u062f",
    "Articles Display": "\u0646\u0645\u0627\u06cc\u0634 \u0645\u0642\u0627\u0644\u0627\u062a",
    "Admin Reports": "\u06af\u0632\u0627\u0631\u0634\u200c\u0647\u0627\u06cc \u0645\u062f\u06cc\u0631\u06cc\u062a",
    "Miscellaneous": "\u0645\u062a\u0631\u0641\u0642\u0647",
    "Donations": "\u06a9\u0645\u06a9\u200c\u0647\u0627\u06cc \u0645\u0627\u0644\u06cc",
    "Security Tools": "\u0627\u0628\u0632\u0627\u0631\u0647\u0627\u06cc \u0627\u0645\u0646\u06cc\u062a\u06cc",
}


def main():
    seen = load_seen()
    print(f"Seen list loaded: {len(seen)} entries", file=sys.stderr)
    all_extensions = []

    # Fetch from "new" page
    try:
        print("Fetching new extensions...", file=sys.stderr)
        html = fetch_page(NEW_URL)
        extensions = parse_extensions(html, source="new")
        free_extensions = [ext for ext in extensions if "free" in ext["price_type"].lower()]
        all_extensions.extend(free_extensions)
        print(f"  Found {len(free_extensions)} free extensions from 'new' page", file=sys.stderr)
    except Exception as e:
        print(f"Error fetching new extensions: {e}", file=sys.stderr)

    # Fetch from "recently-updated" page
    try:
        print("Fetching recently-updated extensions...", file=sys.stderr)
        html = fetch_page(UPDATED_URL)
        extensions = parse_extensions(html, source="recently-updated")
        free_extensions = [ext for ext in extensions if "free" in ext["price_type"].lower()]
        all_extensions.extend(free_extensions)
        print(f"  Found {len(free_extensions)} free extensions from 'recently-updated' page", file=sys.stderr)
    except Exception as e:
        print(f"Error fetching recently-updated extensions: {e}", file=sys.stderr)

    # Filter new ones
    new_free = []
    for ext in all_extensions:
        ext_id = ext["link"]
        if ext_id not in seen:
            ext["emoji"] = get_emoji(ext["name"], ext["category"])
            ext["persian_category"] = PERSIAN_CATEGORIES.get(
                ext["category"], ext["category"]
            )
            new_free.append(ext)
            seen.add(ext_id)

    # Enrich with full descriptions from detail pages
    if new_free:
        new_free = enrich_with_details(new_free)

    save_seen(seen)
    print(f"Seen list saved: {len(seen)} entries", file=sys.stderr)

    result = {"count": len(new_free), "extensions": new_free}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
