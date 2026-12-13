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


def test_plain_notes_catch_ids_labels_check_talk_and_scorecards(tmp_path):
    led = tmp_path / "ISSUES.md"
    led.write_text(
        "---\n"
        "paper: Example 2026\n"
        "status: COMPLETE\n"
        "---\n\n"
        "## Summary\n\n"
        "Of the 39 claims assessed, 6 hold and 18 are not established.\n\n"
        "## Issues\n\n"
        "### 1. Outcome counts\n"
        "severity: High\n"
        "sources: work/x.log\n\n"
        "As F14 shows, the first stage is weak.\n"
        "The challenge ruled this STANDS WITH CHANGES.\n"
        "Every gate passed on the revised text.\n"
        "The 2SLS effect is 0.57 SD in Table 3 (p. 3857).\n\n"
        "## References\n\n"
        "Smith, A. (2001) Table F1 data. London.\n")
    notes = cs.plain_notes(str(led))
    reasons = {r.split(" —")[0] for _, r, _ in notes}
    assert any("scorecard" in r for r in reasons)
    assert any("ID" in r for r in reasons)
    assert any("record label" in r for r in reasons)
    assert any("checks or review stages" in r for r in reasons)
    flagged_lines = {lo for lo, _, _ in notes}
    text = led.read_text().splitlines()
    clean = next(i for i, l in enumerate(text, 1) if l.startswith("The 2SLS"))
    refs = next(i for i, l in enumerate(text, 1) if l.startswith("Smith"))
    assert clean not in flagged_lines and refs not in flagged_lines


def test_plain_notes_never_change_the_exit_code(tmp_path):
    import subprocess
    led = tmp_path / "ISSUES.md"
    led.write_text("## Summary\n\nAs CL08 shows, the claim is narrower.\n")
    out = subprocess.run([sys.executable, str(Path(cs.__file__)), str(led),
                          "--warn-only"], capture_output=True, text=True)
    assert "NOTE" in out.stdout and out.returncode == 0


def test_unified_exceptions_file_clears_style_keep(tmp_path):
    led = tmp_path / "ISSUES.md"
    phrase = "the authors claim the baseline reproduces exactly"
    led.write_text(f"## Summary\n\n{phrase}.\n")
    assert cs.verif_flags(str(led))
    (tmp_path / "ISSUES.exceptions.md").write_text(f"- `{phrase}` — quoting the authors' claim\n")
    keeps = cs.load_keeps(str(led))
    assert any(cs.kept_keep(full, keeps) for _, _, full in cs.verif_flags(str(led)))
