#!/usr/bin/env python3
"""
Joomla Free Extensions - Telegram Sender
Sends extensions as photos with captions via Telegram Bot API.
Handles both 'new' and 'recently-updated' extensions.
"""

import requests
import json
import os
import time
import sys


def send_photo_with_caption(bot_token, chat_id, image_url, caption):
    """Send a photo with caption via Telegram Bot API."""
    try:
        img_resp = requests.get(image_url, timeout=15)
        img_resp.raise_for_status()

        url = f"https://api.telegram.org/bot{bot_token}/sendPhoto"
        files = {"photo": ("image.jpg", img_resp.content, "image/jpeg")}
        data = {"chat_id": chat_id, "caption": caption, "parse_mode": "HTML"}

        resp = requests.post(url, files=files, data=data, timeout=30)
        if resp.status_code == 200:
            return True
        else:
            print(f"Failed: {resp.text}", file=sys.stderr)
            return False
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return False


def send_text(bot_token, chat_id, text):
    """Send a plain text message."""
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    requests.post(url, data={"chat_id": chat_id, "text": text}, timeout=15)


def main():
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")

    if not bot_token:
        print("TELEGRAM_BOT_TOKEN not set")
        sys.exit(1)
    if not chat_id:
        print("TELEGRAM_CHAT_ID not set")
        sys.exit(1)

    # Read translated extensions from file or stdin
    if len(sys.argv) > 1:
        with open(sys.argv[1], "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = json.load(sys.stdin)

    extensions = data.get("extensions", [])

    if not extensions:
        send_text(bot_token, chat_id, "امروز اکستنشن رایگان جدید یا آپدیت‌شده‌ای پیدا نشد.")
        print("No new extensions")
        return

    # Count by source
    new_count = sum(1 for e in extensions if e.get("source") == "new")
    updated_count = sum(1 for e in extensions if e.get("source") == "recently-updated")

    print(f"Sending {len(extensions)} extensions ({new_count} new, {updated_count} updated)...", file=sys.stderr)

    # Send header message
    header_parts = []
    if new_count:
        header_parts.append(f"🆕 {new_count} اکستنشن رایگان جدید")
    if updated_count:
        header_parts.append(f"🔄 {updated_count} اکستنشن رایگان آپدیت‌شده")
    header = " | ".join(header_parts)
    send_text(bot_token, chat_id, header)

    for i, ext in enumerate(extensions):
        emoji = ext.get("emoji", "🆕")
        name = ext["name"]
        description = ext.get(
            "translated_description", ext.get("description", "بدون توضیح")
        )
        category = ext.get("persian_category", ext.get("category", ""))
        link = ext["link"]
        image_url = ext["image_url"]
        source = ext.get("source", "new")

        # Add source badge
        source_badge = "🔄 آپدیت‌شده" if source == "recently-updated" else "🆕 جدید"

        # Build caption with length limit (Telegram max 1024 chars for photo caption)
        header = f"{emoji} {name}\n\n"
        footer = f"\n\n🏷 {category}\n{source_badge}\n🔗 {link}"
        max_desc_len = 1024 - len(header) - len(footer) - 10  # 10 chars safety margin

        if len(description) > max_desc_len:
            description = description[:max_desc_len].rsplit(" ", 1)[0] + "..."

        caption = f"{header}{description}{footer}"

        if send_photo_with_caption(bot_token, chat_id, image_url, caption):
            print(f"[{i+1}/{len(extensions)}] {name} ({source})", file=sys.stderr)

        time.sleep(1)

    print(f"Done! Sent {len(extensions)} extensions", file=sys.stderr)


if __name__ == "__main__":
    main()
