import unittest

from gemini_client import GeminiAnalyzer


class TestModelSelection(unittest.TestCase):
    def test_extract_version_tuple(self):
        self.assertEqual(
            GeminiAnalyzer._extract_version_tuple("models/gemini-2.5-pro"), (2, 5)
        )
        self.assertEqual(
            GeminiAnalyzer._extract_version_tuple("models/gemini-1.5-flash-8b"), (1, 5)
        )

    def test_candidate_filter(self):
        valid = {
            "name": "models/gemini-2.5-pro",
            "supportedGenerationMethods": ["generateContent"],
        }
        invalid = {
            "name": "models/text-embedding-004",
            "supportedGenerationMethods": ["embedContent"],
        }
        self.assertTrue(GeminiAnalyzer._is_candidate_model(valid))
        self.assertFalse(GeminiAnalyzer._is_candidate_model(invalid))

    def test_pro_preferred_when_same_version(self):
        analyzer = GeminiAnalyzer()
        analyzer._model_cache = [  # pylint: disable=protected-access
            {
                "name": "models/gemini-2.5-flash",
                "supportedGenerationMethods": ["generateContent"],
            },
            {
                "name": "models/gemini-2.5-pro",
                "supportedGenerationMethods": ["generateContent"],
            },
        ]
        analyzer._model_cache_at = 99999999999  # pylint: disable=protected-access
        self.assertEqual(
            analyzer.choose_latest_model(api_key="dummy"), GeminiAnalyzer.DEFAULT_MODEL
        )

    def test_model_override_preferred(self):
        analyzer = GeminiAnalyzer()
        selected = analyzer.choose_latest_model(
            api_key="dummy", model_override="gemini-1.5-flash"
        )
        self.assertEqual(selected, "gemini-1.5-flash")

    def test_retry_delay_parse(self):
        message = "Please retry in 49.918253399s."
        self.assertEqual(GeminiAnalyzer._extract_retry_delay_seconds(message), 49)

        message2 = '"retryDelay": "17s"'
        self.assertEqual(GeminiAnalyzer._extract_retry_delay_seconds(message2), 17)

    def test_quota_error_detection(self):
        quota_msg = "Gemini API HTTP 429: quota exceeded"
        non_quota_msg = "Gemini API HTTP 400: invalid argument"
        self.assertTrue(GeminiAnalyzer._is_quota_or_rate_limit_error(quota_msg))
        self.assertFalse(GeminiAnalyzer._is_quota_or_rate_limit_error(non_quota_msg))


if __name__ == "__main__":
    unittest.main()
