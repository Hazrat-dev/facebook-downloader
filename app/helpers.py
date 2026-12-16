"""توابع کمکی بدون وابستگی به Kivy (قابل تست روی کامپیوتر)."""
import json
import re

COOKIE_DOMAIN = ".facebook.com"
NETSCAPE_HEADER = "# Netscape HTTP Cookie File"


def to_netscape(raw):
    """کوکی خام را (رشته‌ی Header یا فرمت cookies.txt) به فرمت Netscape تبدیل می‌کند."""
    raw = (raw or "").strip()
    if not raw:
        return None

    # قبلاً فرمت Netscape است (ستون‌ها با Tab جدا شده‌اند)
    if "\t" in raw and "facebook" in raw:
        text = raw if raw.startswith("#") else NETSCAPE_HEADER + "\n" + raw
        return text.rstrip() + "\n"

    pairs = []
    for part in raw.replace("\n", ";").split(";"):
        part = part.strip()
        if "=" in part:
            key, value = part.split("=", 1)
            key, value = key.strip(), value.strip()
            if key:
                pairs.append((key, value))
    if not pairs:
        return None

    lines = [NETSCAPE_HEADER]
    for key, value in pairs:
        lines.append(f"{COOKIE_DOMAIN}\tTRUE\t/\tTRUE\t2147483647\t{key}\t{value}")
    return "\n".join(lines) + "\n"


def cookies_from_netscape(text):
    """دیکشنری کوکی‌ها را برای requests از فایل Netscape می‌سازد."""
    jar = {}
    for line in (text or "").splitlines():
        line = line.strip()
        if line.startswith("#HttpOnly_"):
            line = line[len("#HttpOnly_"):]
        elif line.startswith("#") or not line:
            continue
        parts = line.split("\t")
        if len(parts) >= 7 and "facebook" in parts[0]:
            jar[parts[5]] = parts[6]
    return jar


def _unescape(value):
    try:
        return json.loads('"' + value + '"')
    except Exception:
        return value.replace("\\/", "/").replace("\\u0025", "%")


def extract_story_video_url(html):
    """از HTML صفحه‌ی استوری، لینک مستقیم ویدیو را (HD اول) پیدا می‌کند."""
    for key in (
        "browser_native_hd_url",
        "playable_url_quality_hd",
        "browser_native_sd_url",
        "playable_url",
    ):
        match = re.search(r'"%s":"(https:[^"]+)"' % key, html or "")
        if match:
            return _unescape(match.group(1))
    return None


def friendly_error(message):
    """پیام خطای yt-dlp / requests را به پیام کوتاه فارسی تبدیل می‌کند."""
    msg = (message or "").replace("ERROR:", "").strip()
    low = msg.lower()
    if any(k in low for k in ("cookie", "login", "log in", "sign in", "private", "logged in")):
        return ("این محتوا نیاز به ورود دارد.\n"
                "از دکمه‌ی «کوکی حساب» کوکی خود را وارد کنید.")
    if "unsupported url" in low:
        return "این لینک پشتیبانی نمی‌شود."
    if any(k in low for k in ("unable to resolve", "timed out", "urlopen error",
                              "connection", "network", "name resolution")):
        return "اتصال اینترنت برقرار نیست."
    if any(k in low for k in ("unavailable", "removed", "no video", "not available")):
        return "ویدیو در دسترس نیست یا حذف شده است."
    return "دانلود ناموفق بود:\n" + msg[:150]
