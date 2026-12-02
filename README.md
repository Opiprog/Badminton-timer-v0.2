# Badminton Court Timer — Android Python app

Version 0.2 — 2026-12-02

This is a native-style Android timer written in Python with Kivy. It keeps the mobile badminton timer features and adds the requested spoken announcements:

- Says **“Game X”** when a game starts.
- Says **“End of Game X”** when that game ends.
- Configurable total number of games.
- Configurable game and changeover durations.
- Automatic game → changeover → next-game progression.
- Audible final alarm and warning beeps during the last 10 seconds.
- Start/resume, pause, reset, previous-game and next-game controls.
- Large landscape display with green game and orange changeover screens.
- Full-screen toggle, saved settings and keep-screen-awake support.
- Voice announcements can be switched off in Settings.

## Important

Android does not directly run an ordinary desktop `.py` file. The Python/Kivy project must be built into an APK. The APK can then be installed on an Android phone or tablet.

## Easiest APK build: GitHub Actions

1. Create a new GitHub repository.
2. Upload **all files and folders in this project**, including the hidden `.github` folder.
3. Open the repository's **Actions** tab and allow workflows if prompted.
4. Select **Build Android APK** and choose **Run workflow**. A build also starts automatically after a push to `main`.
5. When the workflow finishes, open that run and download the **Badminton-Court-Timer-Android** artifact.
6. Unzip the artifact on your computer. Transfer the `.apk` to your Android device and open it to install.
7. If Android blocks it, allow installation from that browser or file-manager source. The APK is self-built and therefore not Play-Store signed.

The first cloud build can take a while because Android build dependencies are downloaded.

## Build locally on Linux or WSL2

Buildozer's Android toolchain is supported on Linux. In this folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip setuptools wheel
pip install buildozer cython
buildozer android debug
```

The APK is created under `bin/`.

## Run on a computer for testing

Install Kivy and Plyer, then run:

```bash
pip install kivy==2.3.0 plyer
python main.py
```

## Android speech and sound

Press **Start** to begin. The app uses the Android text-to-speech voice already configured on the device. Keep media volume turned up. If spoken announcements are not wanted, open **Settings** and switch **Speak game numbers** off.

## Project files

- `main.py` — Kivy user interface, audio and Android integration.
- `timer_engine.py` — tested timer state machine.
- `assets/alarm.wav` and `assets/warning.wav` — bundled sounds.
- `buildozer.spec` — Android APK build settings.
- `.github/workflows/build-android.yml` — one-click cloud APK build.
- `tests/test_timer_engine.py` — timer regression tests.
