#!/usr/bin/env python3
"""
Translation module using OpenRouter API
Professional Joomla/web development translations.
"""

import requests
import os


SYSTEM_PROMPT = """تو یک متخصص حرفه‌ای طراحی وب و توسعه جوملا هستی که به هر دو زبان انگلیسی و فارسی تسلط کامل داری.

قوانین ترجمه:
۱. ترجمه باید کاملاً طبیعی و روان به فارسی باشد، نه ترجمه ماشینی.
۲. از اصطلاحات تخصصی فارسی وب و جوملا استفاده کن (مثلاً: افزونه، پلاگین، فرم، اعلان، مدیریت محتوا و غیره).
۳. نام ابزارها و تکنولوژی‌های شناخته‌شده مانند Joomla, WordPress, Google News, OAuth, Bootstrap و غیره را به همان شکل انگلیسی بنویس.
۴. متن باید حداکثر ۵ جمله باشد و روان و خلاصه باشد.
۵. از لحن رسمی و حرفه‌ای استفاده کن.
۶. فقط ترجمه را بنویس، هیچ توضیح اضافه‌ای اضافه نکن.
۷. اگر متن شامل لیست یا ویژگی‌هاست، آنها را به صورت خلاصه و روان بیان کن."""


FREE_MODELS = [
    "deepseek-v4-flash-free",
    "mimo-v2.5-free",
    "nemotron-3-ultra-free",
    "ling-3.0-flash-free",
    "laguna-s-2.1-free",
]

# (endpoint, env var, models, extra payload) tried in order
PROVIDERS = [
    ("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
     "GEMINI_API_KEY", ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite"], {}),
    # OpenRouter free router picks reasoning models: turn reasoning off or content comes back empty
    ("https://openrouter.ai/api/v1/chat/completions", "OPENROUTER_API_KEY",
     ["openrouter/free"], {"reasoning": {"effort": "none", "exclude": True}}),
    ("https://opencode.ai/zen/v1/chat/completions", "OPENCODE_API_KEY", FREE_MODELS, {}),
]


def clean_translation(text):
    """Remove chain-of-thought artifacts and keep only Persian translation."""
    import re
    lines = text.strip().split('\n')
    persian_lines = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        # Skip lines that are clearly not translation (English thoughts, markdown, etc.)
        if re.match(r'^(Sentence:|Make sure|We need|Let|Actually|That\'s|But |It must|We should|The phrase|The heading|The user|We must|We can|We should|Let\'s)', line):
            continue
        # Skip lines that are mostly ASCII (English thoughts)
        persian_chars = len(re.findall(r'[\u0600-\u06FF]', line))
        ascii_chars = len(re.findall(r'[a-zA-Z]', line))
        if persian_chars == 0 and ascii_chars > 5:
            continue
        # Skip lines starting with English words
        if re.match(r'^[a-zA-Z]+\s', line) and persian_chars < 3:
            continue
        persian_lines.append(line)
    result = ' '.join(persian_lines)
    return result if result else text


def translate_to_persian(text):
    """Translate English text to professional Persian using free LLM APIs."""
    for url, env_var, models, extra in PROVIDERS:
        api_key = os.environ.get(env_var, "")
        if not api_key:
            continue
        for model in models:
            try:
                resp = requests.post(
                    url,
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": model,
                        "messages": [
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": f"فقط ترجمه فارسی این متن را بنویس (بدون توضیح اضافه):\n\n{text}"},
                        ],
                        "max_tokens": 500,
                        **extra,
                    },
                    timeout=30,
                )
                data = resp.json()
                if "choices" in data and data["choices"]:
                    content = data["choices"][0]["message"]["content"]
                    if content and content.strip() != text.strip():
                        cleaned = clean_translation(content)
                        if cleaned and cleaned.strip() != text.strip():
                            print(f"  Translated with {model}", file=__import__('sys').stderr)
                            return cleaned
                    else:
                        print(f"  Model {model} returned same text, trying next...", file=__import__('sys').stderr)
                        continue
                else:
                    error_msg = data.get("error", {}).get("message", "unknown")
                    print(f"  Model {model} error: {error_msg}", file=__import__('sys').stderr)
                    continue
            except Exception as e:
                print(f"  Model {model} exception: {e}", file=__import__('sys').stderr)
                continue

    print("Warning: All translation models failed, returning original text", file=__import__('sys').stderr)
    return text
