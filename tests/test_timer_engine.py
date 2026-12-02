import unittest

from timer_engine import Phase, TimerEngine


class TimerEngineTests(unittest.TestCase):
    def test_full_two_game_sequence(self):
        timer = TimerEngine(total_games=2, game_seconds=2, changeover_seconds=1)
        self.assertEqual([e.name for e in timer.start_or_resume()], ["game_started"])
        events = timer.tick(2.0)
        self.assertIn("game_ended", [e.name for e in events])
        self.assertEqual(timer.phase, Phase.CHANGEOVER)
        events = timer.tick(1.0)
        self.assertIn("game_started", [e.name for e in events])
        self.assertEqual(timer.current_game, 2)
        events = timer.tick(2.0)
        self.assertEqual([e.name for e in events], ["game_ended", "session_complete"])
        self.assertEqual(timer.phase, Phase.COMPLETE)
        self.assertFalse(timer.running)

    def test_pause_freezes_countdown(self):
        timer = TimerEngine(game_seconds=30)
        timer.start_or_resume()
        timer.tick(3.25)
        remaining = timer.remaining
        timer.pause()
        timer.tick(9)
        self.assertEqual(timer.remaining, remaining)

    def test_zero_changeover_starts_next_game_immediately(self):
        timer = TimerEngine(total_games=2, game_seconds=1, changeover_seconds=0)
        timer.start_or_resume()
        events = timer.tick(1)
        self.assertEqual([e.name for e in events], ["game_ended", "changeover_started", "game_started"])
        self.assertEqual(timer.current_game, 2)
        self.assertEqual(timer.phase, Phase.GAME)

    def test_warning_occurs_at_ten_seconds(self):
        timer = TimerEngine(game_seconds=11)
        timer.start_or_resume()
        events = timer.tick(1.01)
        warnings = [e for e in events if e.name == "warning"]
        self.assertEqual(len(warnings), 1)
        self.assertEqual(warnings[0].value, 10)

    def test_settings_validation(self):
        timer = TimerEngine()
        with self.assertRaises(ValueError):
            timer.apply_settings(0, 60, 10)
        with self.assertRaises(ValueError):
            timer.apply_settings(10, 0, 10)


if __name__ == "__main__":
    unittest.main()
