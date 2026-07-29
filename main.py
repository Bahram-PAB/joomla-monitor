#!/usr/bin/env python3
"""
Joomla Monitor - Main Entry Point
Fetches new free extensions, translates descriptions to Persian, sends to Telegram.
"""

import json
import subprocess
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from translate import translate_to_persian


def run_script(script_name, args=None):
    """Run a Python script and return its output."""
    cmd = [sys.executable, script_name] + (args or [])
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Error in {script_name}: {result.stderr}", file=sys.stderr)
        return None
    return result.stdout


def main():
    # Step 1: Fetch new extensions
    print("Fetching new extensions...", file=sys.stderr)
    output = run_script("fetch_extensions.py")
    if not output:
        print("Failed to fetch extensions")
        sys.exit(1)

    data = json.loads(output)

    if data.get("error"):
        print(f"Fetch error: {data['error']}")
        sys.exit(1)

    if data["count"] == 0:
        print("No new free extensions found.")
        bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
        chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")
        if bot_token and chat_id:
            import requests
            url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
            requests.post(url, data={"chat_id": chat_id, "text": "امروز اکستنشن رایگان جدید یا آپدیت‌شده‌ای پیدا نشد."})
        return

    print(f"Found {data['count']} new free extensions", file=sys.stderr)

    # Step 2: Translate descriptions to Persian
    print("Translating descriptions to Persian...", file=sys.stderr)
    for ext in data["extensions"]:
        original_desc = ext.get("description", "")
        if original_desc:
            translated = translate_to_persian(original_desc)
            ext["translated_description"] = translated
            print(f"  Translated: {ext['name']}", file=sys.stderr)
        else:
            ext["translated_description"] = "بدون توضیح"

    # Step 3: Save for sending
    os.makedirs("data", exist_ok=True)
    with open("data/extensions.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    # Step 4: Send to Telegram
    print("Sending to Telegram...", file=sys.stderr)
    result = subprocess.run(
        [sys.executable, "send_extensions.py", "data/extensions.json"],
        capture_output=True,
        text=True,
    )
    print(result.stdout, file=sys.stderr)
    if result.returncode != 0:
        print(f"Send error: {result.stderr}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
