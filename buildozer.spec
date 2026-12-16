[app]
title = Facebook Video Downloader
package.name = facebookdownloader
package.domain = org.example
source.dir = app
source.include_exts = py,png,jpg,kv,atlas
version = 1.0
requirements = python3,kivy,yt-dlp,requests,certifi
orientation = portrait
fullscreen = 0

android.permissions = INTERNET
android.api = 33
android.build_tools_version = 35.0.0
android.skip_update = True
android.minapi = 23
android.archs = arm64-v8a
android.accept_sdk_license = True
android.allow_backup = False

[buildozer]
log_level = 2
warn_on_root = 1
