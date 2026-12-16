[app]

title = Facebook Video Downloader
package.name = facebookdownloader
package.domain = org.hazratdev

source.dir = app
source.include_exts = py,png,jpg,jpeg,kv,atlas,json

version = 1.0

requirements = python3==3.11.5,hostpython3==3.11.5,kivy,requests,yt-dlp,certifi

orientation = portrait
fullscreen = 0

android.permissions = INTERNET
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
