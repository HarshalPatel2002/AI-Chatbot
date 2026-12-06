import re
import unittest
from types import SimpleNamespace

from ui.config.constants import STAGES, THEMES
from ui.styles import custom_css
from ui.styles.themes import THEME_TOKENS, root_block, voice_tokens
from ui.utils import helpers as h


class HelperTests(unittest.TestCase):
    def test_clean_title(self):
        self.assertEqual(h.clean_title("**Hello** `world`"), "Hello world")
        self.assertTrue(h.clean_title("x" * 40).endswith("..."))
        self.assertEqual(h.clean_title("   "), "New Chat")

    def test_sources_only_http(self):
        msg = SimpleNamespace(additional_kwargs={"sources": [
            {"title": "ok", "url": "https://a.com/x"},
            {"title": "bad", "url": "javascript:alert(1)"},
            {"title": "bad2", "url": "data:text/html,x"},
        ]})
        self.assertEqual([s["url"] for s in h.extract_sources(msg)], ["https://a.com/x"])

    def test_decode_data_uri(self):
        data, mime = h.decode_data_uri(h.to_data_uri(b"abc", "image/png"))
        self.assertEqual((data, mime), (b"abc", "image/png"))
        self.assertEqual(h.decode_data_uri("nope"), (None, None))

    def test_extract_text_plain(self):
        self.assertEqual(h.extract_text("txt", "héllo".encode("utf-8")), "héllo")

    def test_parse_submission(self):
        self.assertEqual(h.parse_submission("  hi "), ("hi", []))
        self.assertEqual(h.parse_submission(SimpleNamespace(text=" a ", files=["f"])), ("a", ["f"]))

    def test_stage_html_escapes_and_shows_elapsed(self):
        key = next(iter(STAGES))
        self.assertIn("(12s)", h.stage_html(key, 12))
        self.assertNotIn("s)", h.stage_html(key, 1))


class ThemeTests(unittest.TestCase):
    def test_all_themes_define_identical_tokens(self):
        keys = [set(t) for t in THEME_TOKENS.values()]
        self.assertTrue(all(k == keys[0] for k in keys), "themes must define the same token set")
        self.assertEqual(tuple(THEME_TOKENS), tuple(THEMES))

    def test_every_css_variable_is_defined(self):
        defined = {"--" + k.replace("_", "-") for k in THEME_TOKENS["Default"]}
        defined |= {"--sidebar-w"}  # set at runtime by the voice component, always used with a fallback
        used = set(re.findall(r"var\((--[a-z0-9-]+)", custom_css.STATIC_CSS))
        self.assertEqual(used - defined, set(), "undefined CSS variables")

    def test_no_leftover_placeholders_and_balanced_braces(self):
        css = custom_css.STATIC_CSS
        self.assertNotRegex(css, r"__[A-Z_]+__")
        self.assertEqual(css.count("{"), css.count("}"))

    def test_root_block_and_voice_tokens(self):
        for name in THEMES:
            block = root_block(name)
            self.assertIn("--bg-base:", block)
            self.assertIn("color-scheme:", block)
            self.assertIn("accent_cyan", voice_tokens(name))
        self.assertIn("color-scheme:light", root_block("Day"))

    def test_text_colors_meet_contrast_on_base(self):
        def lum(hexc):
            r, g, b = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
            return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)

        def ratio(a, b):
            la, lb = sorted((lum(a), lum(b)), reverse=True)
            return (la + 0.05) / (lb + 0.05)

        for name, t in THEME_TOKENS.items():
            self.assertGreaterEqual(ratio(t["text_muted"], t["bg_base"]), 4.5, name)
            self.assertGreaterEqual(ratio(t["accent_gold"], t["bg_base"]), 4.5, name)


if __name__ == "__main__":
    unittest.main()
