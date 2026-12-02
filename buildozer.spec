[app]
title = Badminton Court Timer
package.name = badmintontimer
package.domain = uk.co.courttimer
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,wav,json
version = 0.2
requirements = python3,kivy==2.3.0,plyer,pyjnius
orientation = sensor
fullscreen = 1
icon.filename = %(source.dir)s/assets/icon.png
android.permissions = VIBRATE
android.api = 35
android.minapi = 23
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.enable_androidx = True
presplash.color = #06120A

[buildozer]
log_level = 2
warn_on_root = 1
