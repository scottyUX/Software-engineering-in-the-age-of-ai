import unittest
from types import SimpleNamespace
from unittest.mock import patch

import gateway_app as app


def fake_response(content="positive"):
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content=content)
            )
        ],
        usage=SimpleNamespace(
            prompt_tokens=20,
            completion_tokens=3,
            total_tokens=23,
        ),
    )


class GatewayTests(unittest.TestCase):

    @patch("gateway_app.litellm.completion")
    def test_easy_routing(self, completion):
        completion.return_value = fake_response()
        result = app.route(
            "easy", "Test", return_metrics=True
        )
        self.assertEqual(result.actual_model, app.EASY_MODEL)
        self.assertFalse(result.fallback_used)
        self.assertEqual(completion.call_count, 1)

    @patch("gateway_app.litellm.completion")
    def test_hard_routing(self, completion):
        completion.return_value = fake_response("Bug explanation")
        result = app.route(
            "hard", "Test", return_metrics=True
        )
        self.assertEqual(result.actual_model, app.HARD_MODEL)
        self.assertEqual(completion.call_count, 1)

    @patch("gateway_app.litellm.completion")
    def test_unknown_task(self, completion):
        with self.assertRaises(ValueError):
            app.route("unknown", "Test")
        completion.assert_not_called()

    @patch("gateway_app.litellm.completion")
    def test_primary_error_fallback(self, completion):
        completion.side_effect = [
            RuntimeError("Simulated provider failure"),
            fake_response("Recovered"),
        ]
        result = app.call_model(
            app.HARD_MODEL, "Test", return_metrics=True
        )
        self.assertTrue(result.fallback_used)
        self.assertEqual(result.actual_model, app.FALLBACK_MODEL)
        self.assertEqual(result.attempts, 2)
        self.assertEqual(result.primary_error, "RuntimeError")

    @patch("gateway_app.litellm.completion")
    def test_timeout_fallback(self, completion):
        completion.side_effect = [
            TimeoutError("Simulated timeout"),
            fake_response("Recovered"),
        ]
        result = app.call_model(
            app.HARD_MODEL, "Test", return_metrics=True
        )
        self.assertTrue(result.fallback_used)
        self.assertEqual(result.primary_error, "TimeoutError")
        self.assertEqual(completion.call_count, 2)

    @patch("gateway_app.litellm.completion")
    def test_both_models_fail(self, completion):
        completion.side_effect = RuntimeError("Unavailable")
        with self.assertRaises(app.GatewayError):
            app.call_model(app.HARD_MODEL, "Test")
        self.assertEqual(completion.call_count, 2)

    @patch("gateway_app.litellm.completion")
    def test_same_model_no_loop(self, completion):
        completion.side_effect = RuntimeError("Unavailable")
        with self.assertRaises(app.GatewayError):
            app.call_model(app.FALLBACK_MODEL, "Test")
        self.assertEqual(completion.call_count, 1)

    @patch("gateway_app.litellm.completion")
    def test_fallback_disabled(self, completion):
        completion.side_effect = RuntimeError("Unavailable")
        with self.assertRaises(app.GatewayError):
            app.call_model(
                app.HARD_MODEL,
                "Test",
                allow_fallback=False,
            )
        self.assertEqual(completion.call_count, 1)

    @patch("gateway_app.litellm.completion")
    def test_metrics(self, completion):
        completion.return_value = fake_response()
        result = app.call_model(
            app.EASY_MODEL, "Test", return_metrics=True
        )
        self.assertEqual(result.prompt_tokens, 20)
        self.assertEqual(result.completion_tokens, 3)
        self.assertEqual(result.total_tokens, 23)
        self.assertGreaterEqual(result.latency_seconds, 0)

    @patch("gateway_app.litellm.completion")
    def test_empty_response_fallback(self, completion):
        completion.side_effect = [
            fake_response(""),
            fake_response("Recovered"),
        ]
        result = app.call_model(
            app.HARD_MODEL, "Test", return_metrics=True
        )
        self.assertTrue(result.fallback_used)

    @patch("gateway_app.litellm.completion")
    def test_original_string_interface(self, completion):
        completion.return_value = fake_response("positive")
        self.assertEqual(
            app.classify_sentiment("Great product"),
            "positive",
        )

    @patch("gateway_app.litellm.completion")
    def test_provider_retries_disabled(self, completion):
        completion.return_value = fake_response()
        app.call_model(app.EASY_MODEL, "Test")
        self.assertEqual(
            completion.call_args.kwargs["num_retries"], 0
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
