"""Badminton Court Timer — Kivy/Python app for Android and desktop."""

from __future__ import annotations

import os

from kivy.app import App
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.storage.jsonstore import JsonStore
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.switch import Switch
from kivy.uix.textinput import TextInput
from kivy.utils import platform

from timer_engine import Phase, TimerEngine, TimerEvent

VERSION = "0.2 (2026-12-02)"
GREEN = (0.02, 0.45, 0.16, 1)
ORANGE = (0.88, 0.30, 0.04, 1)
BLUE = (0.05, 0.18, 0.36, 1)
DARK = (0.035, 0.055, 0.075, 1)
WHITE = (1, 1, 1, 1)
YELLOW = (1, 0.82, 0.18, 1)


def styled_button(text: str, callback, accent=False) -> Button:
    button = Button(
        text=text,
        font_size=sp(16),
        bold=True,
        background_normal="",
        background_color=(0.96, 0.72, 0.10, 1) if accent else (0.13, 0.17, 0.21, 1),
        color=(0.04, 0.05, 0.06, 1) if accent else WHITE,
    )
    button.bind(on_release=callback)
    return button


class TimerRoot(BoxLayout):
    def __init__(self, app: "BadmintonTimerApp", **kwargs):
        super().__init__(orientation="vertical", spacing=dp(7), padding=dp(8), **kwargs)
        self.app = app

        header = BoxLayout(size_hint_y=0.09, spacing=dp(5))
        self.brand = Label(text="BADMINTON COURT TIMER", bold=True, font_size=sp(22), halign="left")
        self.brand.bind(size=lambda w, s: setattr(w, "text_size", s))
        header.add_widget(self.brand)
        header.add_widget(Label(text=f"v{VERSION}", size_hint_x=0.32, color=(0.75, 0.8, 0.84, 1)))
        header.add_widget(styled_button("FULL SCREEN", self.app.toggle_fullscreen))
        self.add_widget(header)

        self.display = BoxLayout(orientation="vertical", size_hint_y=0.57, padding=(dp(5), dp(4)))
        self.game_label = Label(text="GAME 1", bold=True, font_size=sp(58), size_hint_y=0.34)
        self.timer_label = Label(text="03:30", bold=True, font_size=sp(110), size_hint_y=0.44)
        self.status_label = Label(text="Ready", font_size=sp(25), size_hint_y=0.15)
        self.progress_label = Label(text="1 of 20", font_size=sp(16), size_hint_y=0.10, color=(0.84, 0.88, 0.9, 1))
        for widget in (self.game_label, self.timer_label, self.status_label, self.progress_label):
            self.display.add_widget(widget)
        self.add_widget(self.display)

        self.controls = GridLayout(cols=3, rows=2, size_hint_y=0.20, spacing=dp(6))
        self.start_button = styled_button("START", self.app.start_resume, accent=True)
        self.pause_button = styled_button("PAUSE", self.app.pause)
        self.reset_button = styled_button("RESET", self.app.reset)
        self.previous_button = styled_button("PREVIOUS GAME", self.app.previous_game)
        self.next_button = styled_button("NEXT GAME", self.app.next_game)
        self.settings_button = styled_button("SETTINGS", self.app.open_settings)
        for button in (
            self.start_button,
            self.pause_button,
            self.reset_button,
            self.previous_button,
            self.next_button,
            self.settings_button,
        ):
            self.controls.add_widget(button)
        self.add_widget(self.controls)

        footer = BoxLayout(size_hint_y=0.12, spacing=dp(5))
        self.settings_summary = Label(font_size=sp(15), halign="left", valign="middle")
        self.settings_summary.bind(size=lambda w, s: setattr(w, "text_size", s))
        self.speech_summary = Label(font_size=sp(15), halign="right", valign="middle")
        self.speech_summary.bind(size=lambda w, s: setattr(w, "text_size", s))
        footer.add_widget(self.settings_summary)
        footer.add_widget(self.speech_summary)
        self.add_widget(footer)

        Window.bind(size=self._resize)
        self._resize(Window, Window.size)

    def _resize(self, _window, size):
        width, height = size
        landscape = width > height
        self.game_label.font_size = sp(68 if landscape else 48)
        self.timer_label.font_size = sp(124 if landscape else 82)
        self.status_label.font_size = sp(28 if landscape else 21)
        self.brand.font_size = sp(23 if landscape else 17)

    def set_background(self, rgba):
        Window.clearcolor = rgba


class SettingsPopup(Popup):
    def __init__(self, app: "BadmintonTimerApp", **kwargs):
        super().__init__(title="Timer settings", size_hint=(0.94, 0.90), auto_dismiss=False, **kwargs)
        self.app = app
        engine = app.engine
        grid = GridLayout(cols=2, spacing=dp(10), padding=dp(14))

        def add_field(label, value):
            grid.add_widget(Label(text=label, font_size=sp(18), halign="right"))
            entry = TextInput(text=str(value), multiline=False, input_filter="int", font_size=sp(22))
            grid.add_widget(entry)
            return entry

        self.total_games = add_field("Total games", engine.total_games)
        self.game_minutes = add_field("Game minutes", engine.game_seconds // 60)
        self.game_seconds = add_field("Game seconds", engine.game_seconds % 60)
        self.break_minutes = add_field("Changeover minutes", engine.changeover_seconds // 60)
        self.break_seconds = add_field("Changeover seconds", engine.changeover_seconds % 60)

        grid.add_widget(Label(text="Speak game numbers", font_size=sp(18), halign="right"))
        self.speech_switch = Switch(active=app.speak_numbers)
        grid.add_widget(self.speech_switch)

        self.error_label = Label(text="", color=(1, 0.35, 0.3, 1), font_size=sp(15))
        grid.add_widget(self.error_label)
        grid.add_widget(Label(text="Durations apply after reset", color=(0.75, 0.8, 0.84, 1)))
        grid.add_widget(styled_button("CANCEL", lambda *_: self.dismiss()))
        grid.add_widget(styled_button("APPLY SETTINGS", self.apply, accent=True))
        self.content = grid

    def apply(self, *_args):
        try:
            total = int(self.total_games.text or "0")
            game_seconds = int(self.game_minutes.text or "0") * 60 + int(self.game_seconds.text or "0")
            changeover_seconds = int(self.break_minutes.text or "0") * 60 + int(self.break_seconds.text or "0")
            self.app.engine.apply_settings(total, game_seconds, changeover_seconds)
        except ValueError as exc:
            self.error_label.text = str(exc)
            return
        self.app.speak_numbers = self.speech_switch.active
        self.app.save_settings()
        self.app.refresh()
        self.dismiss()


class BadmintonTimerApp(App):
    title = "Badminton Court Timer"

    def build(self):
        self.store = JsonStore(os.path.join(self.user_data_dir, "settings.json"))
        defaults = {"total_games": 20, "game_seconds": 210, "changeover_seconds": 60, "speak_numbers": True}
        if self.store.exists("timer"):
            defaults.update(self.store.get("timer"))
        try:
            self.engine = TimerEngine(
                total_games=int(defaults["total_games"]),
                game_seconds=int(defaults["game_seconds"]),
                changeover_seconds=int(defaults["changeover_seconds"]),
            )
        except (ValueError, TypeError):
            self.engine = TimerEngine()
        self.speak_numbers = bool(defaults.get("speak_numbers", True))
        assets = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
        self.warning_sound = SoundLoader.load(os.path.join(assets, "warning.wav"))
        self.alarm_sound = SoundLoader.load(os.path.join(assets, "alarm.wav"))
        self.root_widget = TimerRoot(self)
        Clock.schedule_interval(self.update_timer, 0.05)
        self.refresh()
        return self.root_widget

    def on_start(self):
        if platform == "android":
            try:
                from jnius import autoclass
                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                LayoutParams = autoclass("android.view.WindowManager$LayoutParams")
                PythonActivity.mActivity.getWindow().addFlags(LayoutParams.FLAG_KEEP_SCREEN_ON)
            except Exception:
                pass

    def save_settings(self):
        self.store.put(
            "timer",
            total_games=self.engine.total_games,
            game_seconds=self.engine.game_seconds,
            changeover_seconds=self.engine.changeover_seconds,
            speak_numbers=self.speak_numbers,
        )

    def play(self, sound):
        if sound:
            sound.stop()
            sound.play()

    def speak(self, text: str):
        if not self.speak_numbers:
            return
        try:
            from plyer import tts
            tts.speak(message=text)
        except Exception:
            # The visual timer and alarms remain functional if TTS is unavailable.
            pass

    def handle_events(self, events: list[TimerEvent]):
        for event in events:
            if event.name == "warning":
                self.play(self.warning_sound)
            elif event.name == "game_started":
                self.speak(f"Game {event.game}")
            elif event.name == "game_ended":
                self.play(self.alarm_sound)
                self.speak(f"End of Game {event.game}")
            elif event.name == "session_complete":
                Clock.schedule_once(lambda _dt: self.play(self.alarm_sound), 1.2)
        self.refresh()

    def update_timer(self, delta):
        self.handle_events(self.engine.tick(delta))

    def start_resume(self, *_args):
        self.handle_events(self.engine.start_or_resume())

    def pause(self, *_args):
        self.handle_events(self.engine.pause())

    def reset(self, *_args):
        self.handle_events(self.engine.reset())

    def previous_game(self, *_args):
        self.handle_events(self.engine.previous_game())

    def next_game(self, *_args):
        self.handle_events(self.engine.next_game())

    def open_settings(self, *_args):
        SettingsPopup(self).open()

    def toggle_fullscreen(self, *_args):
        Window.fullscreen = False if Window.fullscreen else "auto"

    def refresh(self):
        if not getattr(self, "root_widget", None):
            return
        engine = self.engine
        root = self.root_widget
        root.game_label.text = f"GAME {engine.current_game}"
        root.timer_label.text = engine.time_text
        root.progress_label.text = f"{engine.current_game} of {engine.total_games}"
        root.settings_summary.text = (
            f"Game {engine.game_seconds // 60}:{engine.game_seconds % 60:02d}\n"
            f"Changeover {engine.changeover_seconds // 60}:{engine.changeover_seconds % 60:02d}"
        )
        root.speech_summary.text = f"Voice: {'ON' if self.speak_numbers else 'OFF'}\n10-second warning: ON"

        if engine.phase == Phase.CHANGEOVER:
            root.game_label.text = f"END OF GAME {engine.current_game}"
            root.status_label.text = "CHANGEOVER — next game starts automatically"
            root.set_background(ORANGE)
        elif engine.phase == Phase.COMPLETE:
            root.status_label.text = "ALL GAMES COMPLETE"
            root.set_background(BLUE)
        elif engine.phase == Phase.GAME:
            root.status_label.text = "Game in progress" if engine.running else "Paused"
            root.set_background(GREEN)
        else:
            root.status_label.text = "Ready — press Start"
            root.set_background(GREEN)

        root.start_button.text = "RESUME" if engine.phase != Phase.IDLE and not engine.running and engine.phase != Phase.COMPLETE else "START"
        root.pause_button.disabled = not engine.running
        root.previous_button.disabled = engine.current_game <= 1
        root.next_button.disabled = engine.current_game >= engine.total_games


if __name__ == "__main__":
    BadmintonTimerApp().run()
