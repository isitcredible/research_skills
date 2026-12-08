"""check_style.py — a recorded keep binds to the whole rendered line, not
to the first 150 characters of it."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "ai-sweep" / "scripts"))

import check_style as cs
from ai_sweep import kept_keep, load_keeps


def test_keep_past_150_characters_clears_its_flag(tmp_path):
    lead = "The classifier is described in the paper at some length " * 3
    quote = '"de facto replicating the work of several judges marking each post"'
    led = tmp_path / "ISSUES.md"
    led.write_text(f"## Issues\n\n{lead}{quote} (p. 1713).\n")
    (tmp_path / "ISSUES.keeps.md").write_text(
        "- `de facto replicating the work of several judges` — the paper's own words, quoted\n")
    flags = cs.verif_flags(str(led))
    assert flags, "the quote should flag before the keep is applied"
    keeps = load_keeps(str(led))
    assert all(kept_keep(full, keeps) for _, _, full in flags)


def test_plumbing_flags_catch_models_and_operator_workflow(tmp_path):
    led = tmp_path / "ISSUES.md"
    led.write_text(
        "---\n"
        "paper: Example 2026\n"
        "verdict: Replication: OPEN · Headline: 1 error (1 not established, 0 narrower) · 0 reach (0 not established, 0 narrower) · 0 hold\n"
        "status: COMPLETE\n"
        "---\n\n"
        "## Issues\n\n"
        "### 1. Outcome counts\n"
        "severity: High\n"
        "sources: work/claude_check.log\n\n"
        "Readings made and checked by Claude models only (reproducibility, not human accuracy against the print).\n"
        "A second pass used Gemini and GPT-4 as well.\n"
        "The paper's own LLM-assisted extraction lacks deposited prompts.\n"
        "The author's magnum opus appeared in 1920.\n\n"
        "## Assessment\n\n"
        "**Caveats**\n\n"
        "- The owner decided on 2026-12-07 that no human accuracy audit gates the assessment.\n\n"
        "## References\n\n"
        "Lévi-Strauss, Claude (1962) *La Pensée sauvage*.\n"
    )
    flags = cs.plumbing_flags(str(led))
    flagged_lines = {lo for lo, _, _, _ in flags}
    assert len(flagged_lines) == 3, f"expected 3 flagged rendered lines, got {flags}"
    excerpts = " ".join(ex for _, _, ex, _ in flags).lower()
    assert "reproducibility" in excerpts or "checked by" in excerpts
    assert "gemini" in excerpts
    assert "owner decided" in excerpts


def test_plumbing_flag_clears_with_recorded_keep(tmp_path):
    led = tmp_path / "ISSUES.md"
    led.write_text(
        "## Issues\n\n"
        "The experiment assigns half the subjects to ChatGPT prompts.\n"
    )
    (tmp_path / "ISSUES.keeps.md").write_text(
        "- `assigns half the subjects to ChatGPT prompts` — the paper itself studies ChatGPT\n"
    )
    flags = cs.plumbing_flags(str(led))
    assert len(flags) == 1
    keeps = load_keeps(str(led))
    assert all(kept_keep(full, keeps) for _, _, _, full in flags)
