#!/usr/bin/env python3
"""
Joomla Free Extensions Monitor - Fetcher
Fetches newly listed AND recently-updated free Joomla extensions from extensions.joomla.org
"""

import requests
from bs4 import BeautifulSoup
import json
import os
import sys

BASE_URL = "https://extensions.joomla.org"
NEW_URL = f"{BASE_URL}/browse/new/"
UPDATED_URL = f"{BASE_URL}/browse/recently-updated/"
SEEN_FILE = "data/seen.json"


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
    headers = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}
    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    return resp.text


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

        label_el = ext_div.select_one(".label")
        price_type = label_el.get_text(strip=True) if label_el else "Unknown"

        cat_el = ext_div.select_one(".extension-category")
        category = cat_el.get_text(strip=True) if cat_el else ""

        desc_el = ext_div.select_one(".extension-description")
        description = desc_el.get_text(strip=True)[:500] if desc_el else ""

        extensions.append(
            {
                "name": name,
                "link": link,
                "image_url": image_url,
                "price_type": price_type,
                "category": category,
                "description": description,
                "source": source,
            }
        )

    return extensions


def get_emoji(name, category):
    name_lower = name.lower()
    cat_lower = category.lower()
    if "security" in name_lower or "security" in cat_lower:
        return "🔒"
    elif "contact" in cat_lower or "call" in name_lower:
        return "📞"
    elif "sitemap" in name_lower or "map" in cat_lower:
        return "🗺️"
    elif "auth" in name_lower or "login" in name_lower:
        return "🔐"
    elif "health" in name_lower or "monitor" in name_lower:
        return "💓"
    elif "signature" in name_lower:
        return "✍️"
    elif "notify" in name_lower or "notification" in cat_lower:
        return "🔔"
    elif "goal" in name_lower or "progress" in name_lower:
        return "🎯"
    elif "team" in name_lower or "project" in cat_lower:
        return "👥"
    elif "score" in name_lower or "football" in name_lower:
        return "⚽"
    elif "article" in cat_lower or "content" in cat_lower:
        return "📰"
    elif "scan" in name_lower:
        return "🔍"
    else:
        return "🆕"


PERSIAN_CATEGORIES = {
    "Scores & Results": "نتایج و امتیازات",
    "Contact forms": "فرم‌های تماس",
    "Site Map": "نقشه سایت",
    "Access & Security": "امنیت و دسترسی",
    "Project & Task Management": "مدیریت پروژه",
    "Contacts & Feedback": "ارتباطات و بازخورد",
    "Articles Display": "نمایش مقالات",
    "Admin Reports": "گزارش‌های مدیریت",
    "Miscellaneous": "متفرقه",
    "Donations": "کمک‌های مالی",
    "Security Tools": "ابزارهای امنیتی",
}


def main():
    seen = load_seen()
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

    save_seen(seen)

    result = {"count": len(new_free), "extensions": new_free}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
