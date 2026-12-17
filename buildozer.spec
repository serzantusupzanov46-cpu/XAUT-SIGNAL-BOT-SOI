[app]
title = XAUT Signal Bot
package.name = xautsignalbot
package.domain = org.serzhan1996s

source.dir = .
source.include_exts = py,png,jpg,kv,atlas

version = 1.0

# ccxt/pandas/numpy ӘДЕЙІ қосылмаған - Android құрастыруда жиі сынады.
# requests - желі сұраулары (OKX REST API)
requirements = python3,kivy==2.3.0,requests,certifi,urllib3,idna,charset-normalizer

orientation = portrait
fullscreen = 0

android.permissions = INTERNET,ACCESS_NETWORK_STATE

android.api = 33
android.minapi = 24
android.ndk = 25b
android.accept_sdk_license = True
android.archs = arm64-v8a, armeabi-v7a

[buildozer]
log_level = 2
warn_on_root = 1
