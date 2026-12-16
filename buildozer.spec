[app]

title = Facebook Video Downloader
package.name = facebookdownloader
package.domain = org.hazratdev

source.dir = app
source.include_exts = py,png,jpg,jpeg,kv,atlas,json,ttf

version = 1.1

requirements = python3==3.11.5,hostpython3==3.11.5,kivy,requests,yt-dlp,certifi,arabic-reshaper,python-bidi==0.4.2,six

orientation = portrait
fullscreen = 0

android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE
android.api = 33
android.minapi = 24
android.ndk = 25b
android.ndk_api = 24
android.archs = arm64-v8a

android.accept_sdk_license = True
android.allow_backup = False

p4a.branch = master

[buildozer]

log_level = 2
warn_on_root = 1
