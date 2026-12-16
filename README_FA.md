# Facebook Video Downloader برای اندروید

این پروژه یک نمونه ساده Kivy است که با yt-dlp تلاش می‌کند ویدیوهای عمومی و قابل‌دسترسی فیسبوک را دانلود کند.

## ساخت APK در Ubuntu / Linux

1. Python 3 و ابزارهای Buildozer را نصب کنید.
2. در پوشه پروژه اجرا کنید:

```bash
pip install --user buildozer
sudo apt update
sudo apt install -y git zip unzip openjdk-17-jdk autoconf libtool pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev libtinfo5 cmake
buildozer android debug
```

3. پس از تکمیل، فایل APK در پوشه `bin/` ساخته می‌شود.

## ساخت با GitHub Actions

پروژه را در یک مخزن GitHub آپلود کنید. از بخش Actions گردش‌کار `Build Android APK` را اجرا کنید و APK را از قسمت Artifacts دریافت کنید.

## محدودیت‌ها

- yt-dlp تضمین نمی‌کند که همه لینک‌های Facebook یا Story کار کنند.
- استوری‌های خصوصی، محتوای پشت محدودیت دسترسی و محتوای منقضی‌شده قابل دانلود نیستند.
- این نسخه از کوکی حساب کاربری استفاده نمی‌کند؛ بنابراین بعضی لینک‌های نیازمند ورود کار نخواهند کرد.
- انتخاب کیفیت به فرمت‌هایی بستگی دارد که سرور ارائه می‌کند.
- برای ترکیب بعضی جریان‌های صوتی و تصویری جداگانه به FFmpeg نیاز است؛ این نمونه برای سازگاری اولیه فرمت‌های موجود را ترجیح می‌دهد.

فقط محتوایی را دانلود کنید که مالک آن هستید یا اجازه ذخیره‌سازی آن را دارید.
