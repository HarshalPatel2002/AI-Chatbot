"""Single source of truth for theme colours. Every value becomes a CSS variable on :root (see root_block)."""

_COMMON = {
    "accent_ink": "#FFFFFF",
    "danger": "#EF4444",
    "danger_bg": "rgba(239, 68, 68, 0.14)",
    "danger_border": "rgba(248, 113, 113, 0.48)",
}

_DARK_GRADS = {
    "brand_grad": "linear-gradient(90deg, #FFFFFF 0%, #38BDF8 50%, #C084FC 100%)",
    "welcome_grad": "linear-gradient(110deg, #FFFFFF 0%, #38BDF8 40%, #C084FC 75%, #F4C46B 100%)",
}

THEME_TOKENS = {
    "Default": {
        **_COMMON, **_DARK_GRADS,
        "scheme": "dark",
        "bg_base": "#030509",
        "bg_surface": "rgba(10, 15, 26, 0.82)",
        "bg_surface_solid": "#0A0F1A",
        "bg_input": "rgba(15, 20, 32, 0.94)",
        "bg_card": "rgba(15, 23, 42, 0.72)",
        "bg_user_bubble": "#2563EB",
        "text_user_bubble": "#FFFFFF",
        "text_primary": "#F8FAFC",
        "text_secondary": "#94A3B8",
        "text_muted": "#8A9BB4",
        "border_glow": "rgba(56, 189, 248, 0.28)",
        "border_subtle": "rgba(255, 255, 255, 0.08)",
        "border_highlight": "rgba(139, 92, 246, 0.35)",
        "accent_cyan": "#38BDF8",
        "accent_violet": "#8B5CF6",
        "accent_gold": "#F4C46B",
        "veil_rgb": "3, 5, 9",
        "grid_line": "rgba(255, 255, 255, 0.015)",
        "glow_1": "rgba(56, 189, 248, 0.12)",
        "glow_2": "rgba(139, 92, 246, 0.08)",
        "glow_3": "rgba(217, 70, 239, 0.05)",
        "shadow_elev": "0 8px 30px rgba(0, 0, 0, 0.28)",
        "shadow_pop": "0 6px 20px rgba(0, 0, 0, 0.25)",
        "orb_inner": "rgba(255, 255, 255, 0.75)",
        "code_bg": "linear-gradient(180deg, rgba(10, 16, 30, 0.96) 0%, rgba(6, 10, 20, 0.98) 100%)",
        "code_text": "#E2E8F0",
        "inline_code_bg": "rgba(56, 189, 248, 0.12)",
        "inline_code_text": "#7DD3FC",
    },
    "Day": {
        **_COMMON,
        "scheme": "light",
        "bg_base": "#F8FAFC",
        "bg_surface": "rgba(255, 255, 255, 0.88)",
        "bg_surface_solid": "#FFFFFF",
        "bg_input": "rgba(255, 255, 255, 0.96)",
        "bg_card": "rgba(241, 245, 249, 0.92)",
        "bg_user_bubble": "#2563EB",
        "text_user_bubble": "#FFFFFF",
        "text_primary": "#0F172A",
        "text_secondary": "#475569",
        "text_muted": "#5B6B80",
        "border_glow": "rgba(37, 99, 235, 0.25)",
        "border_subtle": "rgba(15, 23, 42, 0.09)",
        "border_highlight": "rgba(99, 102, 241, 0.3)",
        "accent_cyan": "#2563EB",
        "accent_violet": "#7C3AED",
        "accent_gold": "#B45309",
        "veil_rgb": "248, 250, 252",
        "grid_line": "rgba(15, 23, 42, 0.03)",
        "glow_1": "rgba(56, 189, 248, 0.10)",
        "glow_2": "rgba(139, 92, 246, 0.06)",
        "glow_3": "rgba(244, 196, 107, 0.06)",
        "shadow_elev": "0 8px 30px rgba(15, 23, 42, 0.10)",
        "shadow_pop": "0 6px 20px rgba(15, 23, 42, 0.12)",
        "orb_inner": "rgba(255, 255, 255, 0.35)",
        "code_bg": "linear-gradient(180deg, #1E293B 0%, #0F172A 100%)",
        "code_text": "#F8FAFC",
        "inline_code_bg": "rgba(37, 99, 235, 0.10)",
        "inline_code_text": "#1D4ED8",
        "brand_grad": "linear-gradient(90deg, #0F172A 0%, #2563EB 55%, #7C3AED 100%)",
        "welcome_grad": "linear-gradient(110deg, #0F172A 0%, #2563EB 45%, #7C3AED 80%, #B45309 100%)",
    },
    # Night is a flat OLED black: no grid, no glows, so it is clearly different from Default.
    "Night": {
        **_COMMON, **_DARK_GRADS,
        "scheme": "dark",
        "bg_base": "#000000",
        "bg_surface": "rgba(6, 6, 10, 0.92)",
        "bg_surface_solid": "#06060A",
        "bg_input": "rgba(10, 12, 18, 0.96)",
        "bg_card": "rgba(12, 14, 22, 0.85)",
        "bg_user_bubble": "#1D4ED8",
        "text_user_bubble": "#FFFFFF",
        "text_primary": "#F8FAFC",
        "text_secondary": "#94A3B8",
        "text_muted": "#8A9BB4",
        "border_glow": "rgba(56, 189, 248, 0.22)",
        "border_subtle": "rgba(255, 255, 255, 0.07)",
        "border_highlight": "rgba(139, 92, 246, 0.3)",
        "accent_cyan": "#38BDF8",
        "accent_violet": "#8B5CF6",
        "accent_gold": "#F4C46B",
        "veil_rgb": "0, 0, 0",
        "grid_line": "rgba(255, 255, 255, 0)",
        "glow_1": "rgba(0, 0, 0, 0)",
        "glow_2": "rgba(0, 0, 0, 0)",
        "glow_3": "rgba(0, 0, 0, 0)",
        "shadow_elev": "0 8px 30px rgba(0, 0, 0, 0.6)",
        "shadow_pop": "0 6px 20px rgba(0, 0, 0, 0.6)",
        "orb_inner": "rgba(255, 255, 255, 0.6)",
        "code_bg": "linear-gradient(180deg, rgba(8, 10, 18, 0.98) 0%, #030509 100%)",
        "code_text": "#E2E8F0",
        "inline_code_bg": "rgba(56, 189, 248, 0.12)",
        "inline_code_text": "#7DD3FC",
    },
}


def root_block(theme_name: str) -> str:
    """Return a `:root{...}` rule defining every token as a CSS variable, plus color-scheme."""
    tokens = THEME_TOKENS.get(theme_name, THEME_TOKENS["Default"])
    decls = ";".join(f"--{k.replace('_', '-')}:{v}" for k, v in tokens.items() if k != "scheme")
    return f":root{{{decls};color-scheme:{tokens['scheme']}}}"


def voice_tokens(theme_name: str) -> dict:
    """The small subset the sandboxed voice iframe needs (it cannot read the parent's CSS variables)."""
    t = THEME_TOKENS.get(theme_name, THEME_TOKENS["Default"])
    return {k: t[k] for k in ("accent_cyan", "accent_violet", "accent_gold", "text_primary", "scheme")}
