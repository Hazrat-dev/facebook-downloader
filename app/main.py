import mimetypes
import shutil
import threading
import time
from pathlib import Path

import requests
import yt_dlp
from kivy.app import App
from kivy.clock import Clock
from kivy.core.text import DEFAULT_FONT, LabelBase
from kivy.lang import Builder
from kivy.properties import NumericProperty, StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput
from kivy.utils import platform

from helpers import (
    cookies_from_netscape,
    extract_story_video_url,
    friendly_error,
    to_netscape,
)

# ----------------------------------------------------------------------------
# فونت (حروف فارسی) و آماده‌سازی متن فارسی
# ----------------------------------------------------------------------------
APP_DIR = Path(__file__).resolve().parent
_FONT = APP_DIR / "font.ttf"
_FONT_BOLD = APP_DIR / "font_bold.ttf"
if _FONT.exists():
    LabelBase.register(
        DEFAULT_FONT,
        fn_regular=str(_FONT),
        fn_bold=str(_FONT_BOLD if _FONT_BOLD.exists() else _FONT),
    )

try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    _ALLAH = "\ufdf2"
    # فونت همراه برنامه این لیگاتور را ندارد؛ با حروف جدا جایگزین می‌شود.
    _ALLAH_LETTERS = "\ufe8d\ufedf\ufee0\ufeea"

    def fa(text):
        lines = []
        for line in str(text).split("\n"):
            shaped = arabic_reshaper.reshape(line).replace(_ALLAH, _ALLAH_LETTERS)
            lines.append(get_display(shaped))
        return "\n".join(lines)

except Exception:  # اگر کتابخانه‌ها نصب نبودند، برنامه باز هم اجرا شود

    def fa(text):
        return str(text)


QUALITIES = [
    ("بهترین کیفیت موجود", None),
    ("1080p", 1080),
    ("720p", 720),
    ("480p", 480),
    ("360p", 360),
]
QUALITY_LABELS = [fa(label) for label, _ in QUALITIES]
QUALITY_MAP = {fa(label): height for label, height in QUALITIES}

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

KV = """
<DownloaderUI>:
    orientation: "vertical"
    padding: "18dp"
    spacing: "12dp"
    canvas.before:
        Color:
            rgba: (0.035, 0.07, 0.15, 1)
        Rectangle:
            pos: self.pos
            size: self.size

    Label:
        text: "Facebook Downloader"
        font_size: "23sp"
        bold: True
        color: (0.35, 0.72, 1, 1)
        size_hint_y: None
        height: "48dp"

    Label:
        text: app.fa("دانلود ویدیو و استوری فیسبوک")
        font_size: "15sp"
        color: (0.9, 0.93, 1, 1)
        size_hint_y: None
        height: "32dp"

    TextInput:
        id: url_input
        hint_text: app.fa("لینک ویدیو یا استوری را اینجا وارد کنید")
        multiline: False
        size_hint_y: None
        height: "52dp"
        padding: "12dp"
        background_color: (0.1, 0.15, 0.24, 1)
        foreground_color: (1, 1, 1, 1)
        cursor_color: (0.35, 0.72, 1, 1)

    Spinner:
        id: quality
        text: app.quality_labels[0]
        values: app.quality_labels
        size_hint_y: None
        height: "48dp"
        background_color: (0.12, 0.28, 0.48, 1)

    Button:
        text: app.fa("شروع دانلود")
        size_hint_y: None
        height: "52dp"
        background_normal: ""
        background_color: (0.08, 0.48, 0.88, 1)
        on_release: root.start_download(url_input.text, quality.text)

    Button:
        text: root.cookie_button_text
        size_hint_y: None
        height: "44dp"
        background_normal: ""
        background_color: (0.14, 0.32, 0.30, 1)
        on_release: root.show_cookie_popup()

    Button:
        text: app.fa("درباره برنامه")
        size_hint_y: None
        height: "44dp"
        background_normal: ""
        background_color: (0.12, 0.22, 0.36, 1)
        on_release: root.show_about()

    ProgressBar:
        id: progress
        max: 100
        value: root.progress_value
        size_hint_y: None
        height: "12dp"

    Label:
        text: root.status
        color: (0.85, 0.9, 1, 1)
        text_size: self.width, None
        halign: "center"
        valign: "middle"

    Widget:

    Label:
        text: app.fa("فقط محتوایی را دانلود کنید که اجازه ذخیره آن را دارید.")
        font_size: "12sp"
        color: (0.62, 0.68, 0.78, 1)
        size_hint_y: None
        height: "36dp"
"""


# ----------------------------------------------------------------------------
# مسیرها و ذخیره‌ی فایل
# ----------------------------------------------------------------------------
def private_dir():
    """پوشه‌ی خصوصی برنامه (برای کوکی و فایل‌های موقت)."""
    if platform == "android":
        from android.storage import app_storage_path

        base = Path(app_storage_path())
    else:
        base = Path.home() / ".fbdownloader"
    base.mkdir(parents=True, exist_ok=True)
    return base


def cookie_path():
    return private_dir() / "fb_cookies.txt"


def public_dir():
    if platform == "android":
        from android.storage import primary_external_storage_path

        return Path(primary_external_storage_path()) / "Movies" / "FacebookDownloader"
    return Path.home() / "Downloads" / "FacebookDownloader"


def _android_context():
    from jnius import autoclass

    return autoclass("org.kivy.android.PythonActivity").mActivity


def _save_mediastore(src, mime):
    """ذخیره در گالری برای اندروید ۱۰ به بالا (MediaStore)."""
    from jnius import autoclass

    ctx = _android_context()
    ContentValues = autoclass("android.content.ContentValues")
    if mime.startswith("image/"):
        collection = autoclass("android.provider.MediaStore$Images$Media").EXTERNAL_CONTENT_URI
        rel = "Pictures/FacebookDownloader"
    else:
        collection = autoclass("android.provider.MediaStore$Video$Media").EXTERNAL_CONTENT_URI
        rel = "Movies/FacebookDownloader"

    values = ContentValues()
    values.put("_display_name", src.name)
    values.put("mime_type", mime)
    values.put("relative_path", rel)

    resolver = ctx.getContentResolver()
    uri = resolver.insert(collection, values)
    if uri is None:
        raise RuntimeError("MediaStore insert failed")
    out = resolver.openOutputStream(uri)
    fis = autoclass("java.io.FileInputStream")(str(src))
    autoclass("android.os.FileUtils").copy(fis, out)
    fis.close()
    out.close()
    return rel


def _scan_file(path):
    try:
        from jnius import autoclass

        scanner = autoclass("android.media.MediaScannerConnection")
        scanner.scanFile(_android_context(), [str(path)], None, None)
    except Exception:
        pass


def publish_file(src):
    """فایل را به پوشه‌ی عمومی منتقل می‌کند و مسیر/توضیح نهایی را برمی‌گرداند."""
    src = Path(src)
    mime = mimetypes.guess_type(src.name)[0] or "video/mp4"
    if platform == "android":
        try:
            from jnius import autoclass

            sdk = autoclass("android.os.Build$VERSION").SDK_INT
            if sdk >= 29:
                rel = _save_mediastore(src, mime)
                src.unlink(missing_ok=True)
                return rel
        except Exception:
            pass
    try:
        dest_dir = public_dir()
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / src.name
        shutil.copy2(src, dest)
        src.unlink(missing_ok=True)
        if platform == "android":
            _scan_file(dest)
        return str(dest_dir)
    except Exception:
        return str(src.parent)  # در بدترین حالت در پوشه‌ی خصوصی می‌ماند


# ----------------------------------------------------------------------------
# رابط کاربری
# ----------------------------------------------------------------------------
class DownloaderUI(BoxLayout):
    status = StringProperty("")
    progress_value = NumericProperty(0)
    cookie_button_text = StringProperty("")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.status = fa("آماده دانلود")
        self.refresh_cookie_button()

    # ---- کوکی ----
    def refresh_cookie_button(self):
        if cookie_path().exists():
            self.cookie_button_text = fa("کوکی حساب (برای استوری): فعال ✓")
        else:
            self.cookie_button_text = fa("کوکی حساب (برای استوری)")

    def show_cookie_popup(self):
        content = BoxLayout(orientation="vertical", padding="12dp", spacing="10dp")
        info = Label(
            text=fa(
                "کوکی‌های facebook.com را اینجا paste کنید.\n"
                "(c_user و xs لازم است؛ هر دو فرمت Header و cookies.txt قبول است)"
            ),
            size_hint_y=None,
            height="70dp",
            halign="center",
            valign="middle",
            color=(0.9, 0.93, 1, 1),
        )
        info.bind(size=lambda w, s: setattr(w, "text_size", (s[0], None)))
        field = TextInput(
            hint_text="c_user=...; xs=...; ...",
            multiline=True,
            background_color=(0.1, 0.15, 0.24, 1),
            foreground_color=(1, 1, 1, 1),
        )
        row = BoxLayout(size_hint_y=None, height="46dp", spacing="8dp")
        save_btn = Button(text=fa("ذخیره"), background_normal="",
                          background_color=(0.08, 0.48, 0.88, 1))
        clear_btn = Button(text=fa("پاک کردن"), background_normal="",
                           background_color=(0.55, 0.2, 0.2, 1))
        close_btn = Button(text=fa("بستن"), background_normal="",
                           background_color=(0.12, 0.22, 0.36, 1))
        for b in (save_btn, clear_btn, close_btn):
            row.add_widget(b)
        content.add_widget(info)
        content.add_widget(field)
        content.add_widget(row)
        popup = Popup(title=fa("کوکی حساب"), content=content, size_hint=(0.94, 0.8))

        def on_save(*_):
            netscape = to_netscape(field.text)
            if not netscape:
                self.status = fa("کوکی معتبر نیست.")
                return
            cookie_path().write_text(netscape, encoding="utf-8")
            self.refresh_cookie_button()
            self.status = fa("کوکی ذخیره شد.")
            popup.dismiss()

        def on_clear(*_):
            cookie_path().unlink(missing_ok=True)
            self.refresh_cookie_button()
            self.status = fa("کوکی پاک شد.")
            popup.dismiss()

        save_btn.bind(on_release=on_save)
        clear_btn.bind(on_release=on_clear)
        close_btn.bind(on_release=popup.dismiss)
        popup.open()

    # ---- درباره ----
    def show_about(self):
        content = BoxLayout(orientation="vertical", padding="18dp", spacing="8dp")
        light = (0.92, 0.95, 1, 1)
        lines = [
            ("Facebook Downloader", True),
            (fa("نسخه 1.0"), False),
            ("", False),
            (fa("توسعه‌دهنده و برنامه‌نویس"), True),
            (fa("حضرت الله حکیمی"), False),
            ("Hazratullah Hakimi", False),
            ("", False),
            (fa("این برنامه برای دانلود آسان ویدیوهای قابل‌دسترسی فیسبوک طراحی شده است."), False),
            ("", False),
            ("Designed & Developed by\nHazratullah Hakimi", False),
        ]
        for text, bold in lines:
            lbl = Label(text=text, bold=bold, color=light, halign="center", valign="middle")
            lbl.bind(size=lambda w, s: setattr(w, "text_size", (s[0], None)))
            content.add_widget(lbl)
        close_button = Button(
            text=fa("بستن"),
            size_hint_y=None,
            height="44dp",
            background_normal="",
            background_color=(0.08, 0.48, 0.88, 1),
        )
        content.add_widget(close_button)
        popup = Popup(
            title=fa("درباره برنامه"),
            content=content,
            size_hint=(0.9, 0.7),
            auto_dismiss=True,
        )
        close_button.bind(on_release=popup.dismiss)
        popup.open()

    # ---- دانلود ----
    def start_download(self, url, quality):
        url = (url or "").strip()
        if not url or not (url.startswith("https://") or url.startswith("http://")):
            self.status = fa("لطفاً یک لینک معتبر وارد کنید.")
            return
        self.progress_value = 0
        self.status = fa("در حال آماده‌سازی دانلود...")
        threading.Thread(
            target=self._download_worker,
            args=(url, QUALITY_MAP.get(quality)),
            daemon=True,
        ).start()

    def _download_worker(self, url, height):
        try:
            work = private_dir() / "dl"
            work.mkdir(parents=True, exist_ok=True)

            is_story = any(k in url for k in ("/stories/", "/story/", "story.php"))
            if is_story:
                files = self._download_story(url, work, height)
            else:
                files = self._ytdlp(url, work, height)

            if not files:
                raise RuntimeError("no video downloaded")

            Clock.schedule_once(lambda dt: self._set_status("در حال ذخیره در گالری..."))
            where = [publish_file(f) for f in files][-1]

            Clock.schedule_once(lambda dt: self._set_progress(100))
            Clock.schedule_once(
                lambda dt, w=where: self._set_status("دانلود تمام شد ✓\nمحل ذخیره:\n" + w)
            )
        except Exception as exc:
            msg = friendly_error(str(exc))
            Clock.schedule_once(lambda dt, m=msg: self._set_status(m))

    def _ytdlp(self, url, work, height):
        files = []

        def hook(data):
            if data.get("status") == "downloading":
                total = data.get("total_bytes") or data.get("total_bytes_estimate")
                done = data.get("downloaded_bytes", 0)
                if total:
                    pct = max(0, min(100, done * 100 / total))
                    Clock.schedule_once(lambda dt: self._set_progress(pct))
            elif data.get("status") == "finished":
                files.append(data.get("filename"))
                Clock.schedule_once(lambda dt: self._set_status("پردازش نهایی فایل..."))

        fmt = "best"
        if height:
            fmt = f"best[height<={height}][ext=mp4]/best[height<={height}]/best"

        options = {
            "format": fmt,
            "outtmpl": str(work / "%(title).60s [%(id)s].%(ext)s"),
            "noplaylist": True,
            "progress_hooks": [hook],
            "quiet": True,
            "no_warnings": True,
            "no_color": True,
            "retries": 2,
            "socket_timeout": 20,
        }
        if cookie_path().exists():
            options["cookiefile"] = str(cookie_path())

        with yt_dlp.YoutubeDL(options) as ydl:
            ydl.download([url])
        return [Path(f) for f in files if f and Path(f).exists()]

    def _download_story(self, url, work, height):
        if not cookie_path().exists():
            raise RuntimeError("login required: no cookies")

        # ۱) اول yt-dlp
        try:
            files = self._ytdlp(url, work, height)
            if files:
                return files
        except Exception:
            pass

        # ۲) روش جایگزین: خواندن مستقیم صفحه‌ی استوری با کوکی
        cookies = cookies_from_netscape(cookie_path().read_text(encoding="utf-8"))
        headers = {"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9"}
        page = requests.get(url, headers=headers, cookies=cookies, timeout=30)
        if "/login" in page.url:
            raise RuntimeError("login required: cookies expired")

        media_url = extract_story_video_url(page.text)
        if not media_url:
            raise RuntimeError(
                "No video found in story (may be a photo story, expired, or not visible)"
            )

        target = work / f"story_{int(time.time())}.mp4"
        with requests.get(media_url, headers=headers, stream=True, timeout=30) as resp:
            resp.raise_for_status()
            total = int(resp.headers.get("Content-Length") or 0)
            done = 0
            with open(target, "wb") as fh:
                for chunk in resp.iter_content(chunk_size=256 * 1024):
                    if not chunk:
                        continue
                    fh.write(chunk)
                    done += len(chunk)
                    if total:
                        pct = min(100, done * 100 / total)
                        Clock.schedule_once(lambda dt, p=pct: self._set_progress(p))
        return [target]

    def _set_progress(self, value):
        self.progress_value = value

    def _set_status(self, value):
        self.status = fa(value)


class FacebookDownloaderApp(App):
    quality_labels = QUALITY_LABELS

    def fa(self, text):
        return fa(text)

    def build(self):
        Builder.load_string(KV)
        return DownloaderUI()

    def on_start(self):
        if platform == "android":
            try:  # فقط برای اندرویدهای قدیمی‌تر لازم است
                from android.permissions import Permission, request_permissions

                request_permissions([Permission.WRITE_EXTERNAL_STORAGE])
            except Exception:
                pass


if __name__ == "__main__":
    FacebookDownloaderApp().run()
