import unittest
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

import main


class RegisterHearingTests(unittest.TestCase):
    def setUp(self):
        self.save_state = patch("main.save_state")
        self.save_state.start()
        self.addCleanup(self.save_state.stop)

    def test_candidate_alert_is_attempted_only_once_per_day(self):
        state = {}
        day = date(2026, 11, 29)
        heard_at = datetime(2026, 11, 29, 10, tzinfo=timezone.utc)

        with (
            patch("main.send_candidate_alert", side_effect=RuntimeError("rate limited")) as alert,
            patch("main.log.exception"),
        ):
            main.register_hearing(state, day, "Fantasie", "Vandaag is dat codewoord Fantasie", heard_at)
            main.register_hearing(state, day, "Kasteel", "Vandaag is dat codewoord Kasteel", heard_at)
            main.register_hearing(
                state,
                day,
                "Fantasie",
                "Vandaag is dat codewoord Fantasie",
                heard_at + timedelta(seconds=35),
            )

        self.assertEqual(alert.call_count, 1)
        self.assertTrue(state[day.isoformat()]["candidate_alert_attempted"])

    def test_pending_previous_day_notification_is_retried(self):
        yesterday = date(2026, 11, 28)
        today = date(2026, 11, 29)
        state = {
            yesterday.isoformat(): {
                "verified": "Fantasie",
                "notified": False,
                "phrases": ["Eerste zin", "Tweede zin"],
            },
            today.isoformat(): {
                "verified": "Kasteel",
                "notified": False,
                "phrases": ["Vandaag is dat codewoord Kasteel", "Tweede zin"],
            },
        }

        with patch("main.notify_saved_codeword", return_value=True) as notify:
            main.retry_pending_notifications(state, exclude_day=today)

        notify.assert_called_once_with("Fantasie", ["Eerste zin", "Tweede zin"])
        self.assertTrue(state[yesterday.isoformat()]["notified"])
        self.assertFalse(state[today.isoformat()]["notified"])


class TranscriptSegmentTests(unittest.TestCase):
    def test_codeword_in_next_whisper_segment_is_extracted(self):
        parts = ["Vandaag is dat", "codewoord.", "Fantasie"]
        text = main.nearby_transcript(parts, 1)

        with patch(
            "main.judge_word",
            return_value=(True, "Fantasie", "geëxtraheerd: Fantasie | geaccepteerd"),
        ):
            accepted = main.review_transcript(None, text)

        self.assertEqual(accepted, [("Fantasie", "Vandaag is dat codewoord.")])


if __name__ == "__main__":
    unittest.main()
