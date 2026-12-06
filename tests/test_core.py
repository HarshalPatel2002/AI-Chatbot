import unittest

from core.errors import ConfigError, ProviderError, user_facing_error
from core.log import redact
from core.media import is_safe_image_uri, safe_image_mime, sniff_image_mime
from core.routing import normalize_route, parse_route, route_to_graph
from core.text import (
    build_model_history,
    content_to_text,
    latest_question,
    message_text,
    split_image_notes,
    trim_history,
)


class Msg:
    def __init__(self, type_, content, kwargs=None):
        self.type, self.content, self.additional_kwargs = type_, content, kwargs or {}

    def model_copy(self, update):
        m = Msg(self.type, self.content, self.additional_kwargs)
        m.__dict__.update(update)
        return m


class TextTests(unittest.TestCase):
    def test_content_to_text(self):
        self.assertEqual(content_to_text("hi"), "hi")
        self.assertEqual(content_to_text([{"type": "text", "text": "a"}, {"type": "text", "text": "b"}]), "ab")
        self.assertEqual(content_to_text([{"type": "image_url", "image_url": {}}]), "")
        self.assertEqual(content_to_text(None), "")

    def test_message_text_marks_images(self):
        out = message_text([{"type": "text", "text": "x"}, {"type": "image_url"}])
        self.assertIn("attached an image", out)

    def test_latest_question_prefers_refined(self):
        self.assertEqual(latest_question({"refined_query": " q ", "messages": [Msg("human", "z")]}), "q")
        self.assertEqual(latest_question({"messages": [Msg("human", " hello ")]}), "hello")
        self.assertEqual(latest_question({}), "")

    def test_split_image_notes(self):
        self.assertEqual(split_image_notes("Answer.\nIMAGE_NOTES: a red car"), ("Answer.", "a red car"))
        self.assertEqual(split_image_notes("Just an answer"), ("Just an answer", ""))

    def test_trim_history_keeps_recent_and_starts_on_human(self):
        msgs = [Msg("human", "a" * 50), Msg("ai", "b" * 50), Msg("human", "c" * 50), Msg("ai", "d" * 50), Msg("human", "e" * 50)]
        out = trim_history(msgs, max_chars=120)
        self.assertEqual(out[-1], msgs[-1])
        self.assertEqual(out[0].type, "human")
        self.assertLessEqual(sum(len(m.content) for m in out), 150)

    def test_trim_history_always_keeps_last_even_if_huge(self):
        msgs = [Msg("human", "a"), Msg("human", "x" * 1000)]
        self.assertEqual(trim_history(msgs, max_chars=10), [msgs[-1]])

    def test_build_model_history_adds_image_notes(self):
        msgs = [Msg("human", "see"), Msg("ai", "a car", {"image_notes": "red car"}), Msg("human", "colour?")]
        out = build_model_history(msgs, max_chars=10_000)
        self.assertIn("red car", out[1].content)
        self.assertEqual(msgs[1].content, "a car")  # original untouched


class RoutingTests(unittest.TestCase):
    def test_parse_and_normalize(self):
        self.assertEqual(parse_route("  Text_To_Image\n"), "text_to_image")
        self.assertEqual(parse_route("normal"), "text_to_text")
        self.assertEqual(parse_route("gibberish"), "text_to_text")
        self.assertEqual(normalize_route(None), "text_to_text")
        self.assertEqual(route_to_graph({"route": "deep_research"}), "deep_research")
        self.assertEqual(route_to_graph({}), "text_to_text")


class MediaAndErrorTests(unittest.TestCase):
    def test_sniff(self):
        self.assertEqual(sniff_image_mime(b"\x89PNG\r\n\x1a\nxxxx"), "image/png")
        self.assertEqual(sniff_image_mime(b"\xff\xd8\xff\xe0abc"), "image/jpeg")
        self.assertEqual(sniff_image_mime(b"RIFF\x00\x00\x00\x00WEBPxx"), "image/webp")
        self.assertEqual(sniff_image_mime(b"???"), "image/png")

    def test_mime_and_uri_whitelist(self):
        self.assertEqual(safe_image_mime('image/png" onerror="x'), "image/png")
        self.assertEqual(safe_image_mime("image/jpg"), "image/jpeg")
        self.assertTrue(is_safe_image_uri("data:image/png;base64,AAAA"))
        self.assertFalse(is_safe_image_uri('data:image/png;base64,AA" onerror="x'))
        self.assertFalse(is_safe_image_uri("javascript:alert(1)"))

    def test_error_messages_do_not_leak(self):
        self.assertEqual(user_facing_error(ProviderError("HTTP 500")), "HTTP 500")
        self.assertEqual(user_facing_error(ConfigError("Missing key")), "Missing key")
        generic = user_facing_error(RuntimeError("https://api.cloudflare.com/client/v4/accounts/" + "a" * 32))
        self.assertNotIn("cloudflare", generic.lower())

    def test_redaction(self):
        text = "POST /accounts/" + "ab12" * 8 + "/ai/run Bearer sk-123.abc"
        out = redact(text)
        self.assertNotIn("ab12ab12", out)
        self.assertNotIn("sk-123", out)


if __name__ == "__main__":
    unittest.main()
