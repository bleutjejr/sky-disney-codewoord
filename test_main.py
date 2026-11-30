import unittest
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

import main


class RegisterHearingTests(unittest.TestCase):
    def setUp(self):
        self.save_state = patch("main.save_state")
        self.save_state.start()
        self.addCleanup(self.save_state.stop)

    def test_each_unique_candidate_is_alerted_once(self):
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

        self.assertEqual(alert.call_count, 2)
        attempted = [item["preliminary_alert_attempted"] for item in state[day.isoformat()]["candidates"]]
        self.assertEqual(attempted, [True, True])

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
    def test_codeword_split_across_whisper_segments_is_extracted(self):
        parts = ["Vandaag is dat", "codewoord.", "Fantasie"]
        accepted = main.review_transcript(main.joined_transcript(parts))

        self.assertEqual(accepted[0][0], "Fantasie")
        self.assertIn("codewoord", accepted[0][1].casefold())
        self.assertIn("Fantasie", accepted[0][1])

    def test_het_pattern_keeps_word_and_stopword_is_dropped(self):
        self.assertEqual(main.review_transcript("Vandaag is dat codewoord vandaag."), [])
        accepted = main.review_transcript("Luister. Vandaag is het codewoord: Toveren.")
        self.assertEqual(accepted[0][0], "Toveren")
        self.assertIn("Toveren", accepted[0][1])


class WordValidationTests(unittest.TestCase):
    def test_dutch_words_and_disney_names_pass(self):
        for raw in ("kasteel", "toveren", "magie", "park", "film", "Olaf", "Elsa"):
            ok, word, detail = main.judge_word(raw)
            self.assertTrue(ok, detail)
            self.assertEqual(word.casefold(), raw.casefold())

    def test_english_lyrics_are_rejected(self):
        for raw in ("love", "night", "and", "you", "time"):
            ok, _word, detail = main.judge_word(raw)
            self.assertFalse(ok, detail)

    def test_close_dutch_typo_is_corrected_and_english_typo_is_not(self):
        ok, word, detail = main.judge_word("kastel")
        self.assertTrue(ok, detail)
        self.assertEqual(word.casefold(), "kasteel")

        ok, _word, detail = main.judge_word("lovve")
        self.assertFalse(ok, detail)


if __name__ == "__main__":
    unittest.main()
