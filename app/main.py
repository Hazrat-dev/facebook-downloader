import os
import threading
from pathlib import Path

import yt_dlp
from kivy.app import App
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.properties import StringProperty, NumericProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.popup import Popup
from kivy.utils import platform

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
        text: "دانلود ویدیوهای قابل‌دسترسی از فیسبوک"
        font_size: "15sp"
        color: (0.9, 0.93, 1, 1)
        size_hint_y: None
        height: "32dp"

    TextInput:
        id: url_input
        hint_text: "لینک ویدیوی فیسبوک را اینجا وارد کنید"
        multiline: False
        size_hint_y: None
        height: "52dp"
        padding: "12dp"
        background_color: (0.1, 0.15, 0.24, 1)
        foreground_color: (1, 1, 1, 1)
        cursor_color: (0.35, 0.72, 1, 1)

    Spinner:
        id: quality
        text: "بهترین کیفیت موجود"
        values: ["بهترین کیفیت موجود", "1080p", "720p", "480p", "360p"]
        size_hint_y: None
        height: "48dp"
        background_color: (0.12, 0.28, 0.48, 1)

    Button:
        text: "شروع دانلود"
        size_hint_y: None
        height: "52dp"
        background_normal: ""
        background_color: (0.08, 0.48, 0.88, 1)
        on_release: root.start_download(url_input.text, quality.text)

    Button:
        text: "درباره برنامه"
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
        text: "فقط محتوایی را دانلود کنید که اجازه ذخیره آن را دارید."
        font_size: "12sp"
        color: (0.62, 0.68, 0.78, 1)
        size_hint_y: None
        height: "36dp"
"""

class DownloaderUI(BoxLayout):
    status = StringProperty("آماده دانلود")
    progress_value = NumericProperty(0)

    def show_about(self):
        from kivy.uix.label import Label
        from kivy.uix.button import Button
        from kivy.uix.boxlayout import BoxLayout

        content = BoxLayout(orientation="vertical", padding="18dp", spacing="12dp")
        details = Label(
            text=(
                "[b]Facebook Downloader[/b]\\n"
                "نسخه 1.0\\n\\n"
                "[b]توسعه‌دهنده و برنامه‌نویس[/b]\\n"
                "حضرت الله حکیمی\\n"
                "Hazratullah Hakimi\\n\\n"
                "این برنامه برای دانلود آسان ویدیوهای قابل‌دسترسی فیسبوک طراحی شده است.\\n\\n"
                "[i]Designed & Developed by\\nHazratullah Hakimi[/i]"
            ),
            markup=True,
            halign="center",
            valign="middle",
            color=(0.12, 0.16, 0.23, 1),
        )
        content.add_widget(details)
        close_button = Button(
            text="بستن",
            size_hint_y=None,
            height="44dp",
            background_normal="",
            background_color=(0.08, 0.48, 0.88, 1),
        )
        content.add_widget(close_button)
        popup = Popup(
            title="درباره برنامه",
            content=content,
            size_hint=(0.88, 0.62),
            auto_dismiss=True,
        )
        close_button.bind(on_release=popup.dismiss)
        popup.open()

    def start_download(self, url, quality):
        url = (url or "").strip()
        if not url or not (url.startswith("https://") or url.startswith("http://")):
            self.status = "لطفاً یک لینک معتبر وارد کنید."
            return
        self.progress_value = 0
        self.status = "در حال آماده‌سازی دانلود..."
        threading.Thread(
            target=self._download_worker,
            args=(url, quality),
            daemon=True
        ).start()

    def _download_worker(self, url, quality):
        try:
            if platform == "android":
                from android.storage import app_storage_path
                out_dir = Path(app_storage_path()) / "Downloads"
            else:
                out_dir = Path.home() / "Downloads" / "FacebookDownloader"
            out_dir.mkdir(parents=True, exist_ok=True)

            fmt = "best"
            if quality != "بهترین کیفیت موجود":
                height = quality.replace("p", "")
                fmt = f"best[height<={height}][ext=mp4]/best[height<={height}]/best"

            def hook(data):
                if data.get("status") == "downloading":
                    total = data.get("total_bytes") or data.get("total_bytes_estimate")
                    done = data.get("downloaded_bytes", 0)
                    if total:
                        pct = max(0, min(100, done * 100 / total))
                        Clock.schedule_once(lambda dt: self._set_progress(pct))
                elif data.get("status") == "finished":
                    Clock.schedule_once(lambda dt: self._set_status("پردازش نهایی فایل..."))

            options = {
                "format": fmt,
                "outtmpl": str(out_dir / "%(title).80s.%(ext)s"),
                "noplaylist": True,
                "progress_hooks": [hook],
                "quiet": True,
                "no_warnings": True,
                "retries": 2,
                "socket_timeout": 20,
            }
            with yt_dlp.YoutubeDL(options) as ydl:
                ydl.download([url])

            Clock.schedule_once(lambda dt: self._set_progress(100))
            Clock.schedule_once(lambda dt: self._set_status(f"دانلود تمام شد.\nمحل ذخیره: {out_dir}"))
        except Exception as exc:
            msg = str(exc)
            Clock.schedule_once(lambda dt, m=msg: self._set_status("دانلود ناموفق بود: " + m[:220]))

    def _set_progress(self, value):
        self.progress_value = value

    def _set_status(self, value):
        self.status = value

class FacebookDownloaderApp(App):
    def build(self):
        Builder.load_string(KV)
        return DownloaderUI()

if __name__ == "__main__":
    FacebookDownloaderApp().run()
