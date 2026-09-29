# Joomla Free Extensions Monitor

ربات مانیتور اکستنشن‌های رایگان جوملا - هر ۲۴ ساعت اکستنشن‌های رایگان جدید و آپدیت‌شده رو بررسی و در تلگرام ارسال می‌کنه.

## Features

- ✅ Fetches newly listed free extensions from [extensions.joomla.org](https://extensions.joomla.org/browse/new/)
- ✅ Filters only **free** extensions
- ✅ Sends each extension as a **photo with caption** to a Telegram group
- ✅ Translates descriptions to **Persian (Farsi)**/ use reliable Ai API!!!!
- ✅ Runs automatically via **GitHub Actions** every 24 hours
- ✅ Remembers previously sent extensions (no duplicates)

## Setup

### Prerequisites

- GitHub account
- A Telegram bot token (create one via [@BotFather](https://t.me/BotFather))
- The Telegram bot must be added to your group as an admin

### Configuration

1. Fork or clone this repository
2. Go to **Settings → Secrets and variables → Actions**
3. Add the following repository secrets:
   - `TELEGRAM_BOT_TOKEN` - Your Telegram bot token
   - `TELEGRAM_CHAT_ID` - Your Telegram group chat ID (e.g., `-276052926`)
4. The workflow will run automatically every day at 9:00 AM UTC
5. To test immediately, go to **Actions → Joomla Free Extensions Monitor → Run workflow**

## Message Format

Each extension is sent as a photo with the extension's image and the following caption:

```
🆕 Extension Name

Persian description (3-4 sentences)

🏷 Category (in Persian)

🔗 Link to extension
```

## Manual Run

You can trigger the workflow manually from the GitHub Actions tab:
1. Go to the **Actions** tab
2. Select **Joomla Free Extensions Monitor**
3. Click **Run workflow**

## Files

- `fetch_extensions.py` - Fetches and parses new free extensions
- `send_extensions.py` - Sends extensions to Telegram as photos with captions
- `main.py` - Main entry point that orchestrates fetch + send
- `requirements.txt` - Python dependencies
- `.github/workflows/monitor.yml` - GitHub Actions workflow

## License

MIT
