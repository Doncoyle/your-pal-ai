import unittest
from unittest.mock import Mock, patch

import requests

from pal_chat import OllamaClient, build_system_prompt, bounded_history
from pal_settings import DEFAULT_SETTINGS


class OllamaClientTests(unittest.TestCase):
    @patch("pal_chat.requests.post")
    def test_reply_sends_system_prompt_and_context(self, post):
        response = Mock()
        response.json.return_value = {"message": {"content": "Hello there."}}
        post.return_value = response
        history = [{"role": "user", "content": "Earlier question"}]
        client = OllamaClient()

        result = client.reply("Follow-up", history, DEFAULT_SETTINGS)

        self.assertEqual(result, "Hello there.")
        payload = post.call_args.kwargs["json"]
        self.assertEqual(payload["model"], "qwen2.5")
        self.assertEqual(payload["messages"][1], history[0])
        self.assertEqual(payload["messages"][-1]["content"], "Follow-up")
        self.assertIn("No Language Left Behind", payload["messages"][0]["content"])
        self.assertEqual(history, [{"role": "user", "content": "Earlier question"}])
        self.assertEqual(post.call_args.kwargs["timeout"], (3, 120))

    def test_prompt_respects_language_and_personality_preferences(self):
        settings = dict(DEFAULT_SETTINGS)
        settings["language_mode"] = "xh"
        settings["personality"] = "Coding Assistant"

        prompt = build_system_prompt(settings)

        self.assertIn("reply in isiXhosa", prompt)
        self.assertIn("practical software engineering help", prompt)

    @patch("pal_chat.requests.get")
    def test_connection_reports_missing_model(self, get):
        response = Mock()
        response.json.return_value = {"models": [{"name": "llama3:latest"}]}
        get.return_value = response

        ready, message = OllamaClient().check_connection()

        self.assertFalse(ready)
        self.assertIn("ollama pull qwen2.5", message)

    @patch("pal_chat.requests.get")
    def test_connection_refusal_is_actionable(self, get):
        get.side_effect = requests.exceptions.ConnectionError("refused")

        ready, message = OllamaClient().check_connection()

        self.assertFalse(ready)
        self.assertIn("not reachable", message)
        self.assertIn("ollama serve", message)

    @patch("pal_chat.requests.post")
    def test_reply_connection_refusal_is_actionable(self, post):
        post.side_effect = requests.exceptions.ConnectionError("refused")

        with self.assertRaisesRegex(RuntimeError, "not reachable"):
            OllamaClient().reply("Hello", [], DEFAULT_SETTINGS)

    @patch("pal_chat.requests.post")
    def test_reply_read_timeout_is_actionable(self, post):
        post.side_effect = requests.exceptions.ReadTimeout("slow")

        with self.assertRaisesRegex(RuntimeError, "read timeout"):
            OllamaClient().reply("Hello", [], DEFAULT_SETTINGS)

    @patch("pal_chat.requests.post")
    def test_reply_http_error_is_actionable(self, post):
        response = Mock()
        response.status_code = 500
        response.text = "server failed"
        response.raise_for_status.side_effect = requests.HTTPError("500")
        post.return_value = response

        with self.assertRaisesRegex(RuntimeError, "HTTP error 500"):
            OllamaClient().reply("Hello", [], DEFAULT_SETTINGS)

    @patch("pal_chat.requests.post")
    def test_reply_invalid_json_is_actionable(self, post):
        response = Mock()
        response.json.side_effect = requests.exceptions.JSONDecodeError("bad", "", 0)
        post.return_value = response

        with self.assertRaisesRegex(ValueError, "invalid JSON"):
            OllamaClient().reply("Hello", [], DEFAULT_SETTINGS)

    @patch("pal_chat.requests.post")
    def test_reply_missing_assistant_content_is_actionable(self, post):
        response = Mock()
        response.json.return_value = {"message": {"content": "   "}}
        post.return_value = response

        with self.assertRaisesRegex(ValueError, "assistant text"):
            OllamaClient().reply("Hello", [], DEFAULT_SETTINGS)

    @patch("pal_chat.requests.post")
    def test_reply_stream_progressively_returns_complete_response(self, post):
        response = Mock()
        response.iter_lines.return_value = [
            '{"message":{"content":"Hello"},"done":false}',
            '{"message":{"content":" there"},"done":false}',
            '{"message":{"content":"!"},"done":true}',
        ]
        post.return_value = response
        tokens = []

        result = OllamaClient().reply_stream(
            "Hello",
            [],
            DEFAULT_SETTINGS,
            tokens.append,
        )

        self.assertEqual(result, "Hello there!")
        self.assertEqual(tokens, ["Hello", " there", "!"])
        self.assertTrue(post.call_args.kwargs["json"]["stream"])
        self.assertTrue(post.call_args.kwargs["stream"])

    def test_bounded_history_keeps_only_recent_turns(self):
        history = [
            {"role": "user", "content": f"old-{index}"}
            for index in range(30)
        ]

        bounded = bounded_history(history, max_turns=2)

        self.assertEqual(bounded, history[-4:])


if __name__ == "__main__":
    unittest.main()
