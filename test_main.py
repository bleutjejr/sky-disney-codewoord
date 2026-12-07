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

    def test_phonetic_variants_confirm_as_dutch_word_with_two_priorities(self):
        state = {}
        day = date(2026, 12, 7)
        t1 = datetime(2026, 12, 7, 17, 38, tzinfo=timezone.utc)
        t2 = datetime(2026, 12, 7, 18, 24, tzinfo=timezone.utc)

        with (
            patch("main.send_candidate_alert") as low_alert,
            patch("main.notify_saved_codeword", return_value=True) as high_alert,
        ):
            first = main.register_hearing(
                state,
                day,
                "Castile",
                "Ga naar de Sky App of skyradio.nl en vul daar dit codewoord in. Castile!",
                t1,
            )
            second = main.register_hearing(
                state,
                day,
                "Kasteel",
                "Vandaag is dat codewoord. Kastiel.",
                t2,
            )

        self.assertFalse(first)
        self.assertTrue(second)
        low_alert.assert_called_once_with(
            "Castile",
            "Ga naar de Sky App of skyradio.nl en vul daar dit codewoord in. Castile!",
        )
        high_alert.assert_called_once_with(
            "Kasteel",
            [
                "Ga naar de Sky App of skyradio.nl en vul daar dit codewoord in. Castile!",
                "Vandaag is dat codewoord. Kastiel.",
            ],
            ["Castile", "Kasteel"],
        )
        self.assertEqual(state[day.isoformat()]["verified"], "Kasteel")
        self.assertTrue(state[day.isoformat()]["notified"])

    def test_unknown_compound_variants_from_dec4_match_and_verify(self):
        state = {}
        day = date(2026, 12, 4)
        t1 = datetime(2026, 12, 4, 7, 40, tzinfo=timezone.utc)
        t2 = datetime(2026, 12, 4, 8, 25, tzinfo=timezone.utc)

        with (
            patch("main.send_candidate_alert") as low_alert,
            patch("main.notify_saved_codeword", return_value=True) as high_alert,
        ):
            first = main.register_hearing(
                state,
                day,
                "Geerstvloed",
                "Ga naar de Sky App of skyradio.nl en vul daar dit codewoord in. Geerstvloed!",
                t1,
            )
            second = main.register_hearing(
                state,
                day,
                "Kerstvlo",
                "Vandaag is dat codewoord. Kerstvlo!",
                t2,
            )

        self.assertFalse(first)
        self.assertTrue(second)
        low_alert.assert_called_once()
        high_alert.assert_called_once()
        self.assertEqual(state[day.isoformat()]["variants"], ["Geerstvloed", "Kerstvlo"])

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

    def test_split_words_and_bridge_words_are_extracted(self):
        sprookje = main.review_transcript("Vandaag is dat codewoord. Sprook je!")
        self.assertEqual(sprookje[0][0], "Sprookje")

        geerstvloo = main.review_transcript("Vandaag is dat codewoord. Geerst vloo!")
        self.assertEqual(geerstvloo[0][0], "Geerstvloo")

        bridge = main.review_transcript("Het Disney-codewoord van vandaag is: Sneeuwpop!")
        self.assertEqual(bridge[0][0], "Sneeuwpop")

    def test_whisper_hallucination_loop_is_ignored(self):
        loop = (
            "Ga naar de Sky App of skyradio.nl in vul daar dit codewoord in "
            "vul daar dit codewoord in vul daar dit codewoord in Weet je wat er is?"
        )
        self.assertEqual(main.review_transcript(loop), [])

    def test_followup_segment_after_codeword_uses_relaxed_logprob(self):
        class FakeSegment:
            def __init__(self, text: str, avg_logprob: float):
                self.text = text
                self.avg_logprob = avg_logprob

        class FakeModel:
            def transcribe(self, *_args, **_kwargs):
                return (
                    [
                        FakeSegment("Vandaag is dat codewoord.", -0.4),
                        FakeSegment("Kerstboom!", -1.65),
                    ],
                    None,
                )

        parts = main.transcribe(FakeModel(), main.Path("dummy.wav"))
        self.assertEqual(parts, ["Vandaag is dat codewoord.", "Kerstboom!"])


class WordValidationTests(unittest.TestCase):
    def test_dutch_words_and_disney_names_pass(self):
        for raw in ("kasteel", "toveren", "magie", "park", "film", "Olaf", "Elsa", "Frozen", "Kerstster"):
            ok, word, detail = main.judge_word(raw)
            self.assertTrue(ok, detail)
            self.assertEqual(word.casefold(), raw.casefold())

    def test_english_lyrics_are_rejected(self):
        for raw in ("love", "night", "and", "you", "time", "christmas"):
            ok, _word, detail = main.judge_word(raw)
            self.assertFalse(ok, detail)

    def test_phonetic_dutch_correction_without_corrupting_variants(self):
        ok, word, detail = main.judge_word("kastel")
        self.assertTrue(ok, detail)
        self.assertEqual(word.casefold(), "kasteel")

        ok, word, detail = main.judge_word("Kastiel")
        self.assertTrue(ok, detail)
        self.assertEqual(word, "Kasteel")

        # Varianten mogen niet worden verminkt tot andere woorden zoals Asiel of Koste.
        for raw in ("Castile", "Gastiel", "Kostiel", "Kerstvlo", "Geerstvloed"):
            ok, word, detail = main.judge_word(raw)
            self.assertTrue(ok, detail)
            self.assertEqual(word, raw)

        ok, _word, detail = main.judge_word("lovve")
        self.assertFalse(ok, detail)


class TimingTests(unittest.TestCase):
    def test_wait_until_listening_start_sleeps_until_0600_amsterdam(self):
        day = date(2026, 12, 8)
        times = iter(
            [
                datetime(2026, 12, 8, 5, 59, 50, tzinfo=main.config.TIMEZONE),
                datetime(2026, 12, 8, 5, 59, 50, tzinfo=main.config.TIMEZONE),
                datetime(2026, 12, 8, 6, 0, 0, tzinfo=main.config.TIMEZONE),
            ]
        )
        with (
            patch("main.config.now_amsterdam", side_effect=lambda: next(times)),
            patch("main.time.sleep") as sleep_mock,
        ):
            main.wait_until_listening_start(day)

        sleep_mock.assert_called_once_with(5.0)


if __name__ == "__main__":
    unittest.main()
