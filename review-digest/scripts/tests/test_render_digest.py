"""render_digest.py — shared ignore list, the check runner, finalize's
refusals and notes, the word ceiling, docstring layout."""
import hashlib
import json

import pytest

from conftest import write

import corpus_rules
import render_digest as rd

SHA = "ab" * 32


def test_apparatus_list_is_the_shared_one():
    assert rd.APPARATUS_FILES is corpus_rules.APPARATUS_FILES


def test_intake_progress_validation_not_undeclared(tmp_path):
    write(tmp_path, {"HANDOFF.md": "status: COMPLETE\n",
                     "00_INTAKE.md": "x", "PROGRESS.md": "x", "VALIDATION.md": "x",
                     "notes.md": "x"})
    sha = hashlib.sha256((tmp_path / "HANDOFF.md").read_bytes()).hexdigest()
    write(tmp_path, {"HANDOFF.manifest.json": json.dumps(
        {"handoff_sha256": sha, "status": "COMPLETE", "inputs": {}, "excluded": {}})})
    _, refusals, notes = rd.finalize_checks(
        str(tmp_path / "ISSUES.md"), str(tmp_path), [],
        str(tmp_path / "HANDOFF.manifest.json"))
    assert refusals == []
    assert [n for n in notes if "not mentioned" in n] == [
        "notes.md is not mentioned in HANDOFF.md"]


def _refusals(tmp_path, files, inputs=(), excluded=()):
    write(tmp_path, {"HANDOFF.md": "status: COMPLETE\n", **files})
    sha = hashlib.sha256((tmp_path / "HANDOFF.md").read_bytes()).hexdigest()
    man = {"handoff_sha256": sha, "status": "COMPLETE",
           "inputs": {p: {"sha256": rd.sha256_file(str(tmp_path / p))} for p in inputs},
           "excluded": {p: {"disposition": "superseded", "evidence": "x"} for p in excluded}}
    write(tmp_path, {"HANDOFF.manifest.json": json.dumps(man)})
    _, refusals, notes = rd.finalize_checks(
        str(tmp_path / "ISSUES.md"), str(tmp_path), [],
        str(tmp_path / "HANDOFF.manifest.json"))
    assert refusals == []  # an unmentioned report is a note, never a refusal
    return [n for n in notes if "not mentioned" in n]


LAYOUT = {"SYNTHESIS.md": "s", "review/claims-REPORT.md": "c",
          "analysis/code-and-data/iv-REPORT.md": "m",
          "analysis/code-and-data/construction-ledger.md": "not report-class",
          "review/claims-BRIEF.md": "brief twin, not -REPORT",
          "work/scratch-REPORT.md": "skipped dir",
          "04_replication_smith_2024/notes-REPORT.md": "skipped dir",
          "lit/review-REPORT.md": "skipped dir"}


def test_unmentioned_module_report_is_a_note(tmp_path):
    undeclared = _refusals(tmp_path, LAYOUT,
                           inputs=("SYNTHESIS.md", "review/claims-REPORT.md"))
    assert undeclared == ["analysis/code-and-data/iv-REPORT.md is not "
                          "mentioned in HANDOFF.md"]


def test_all_unmentioned_subtree_reports_are_notes(tmp_path):
    undeclared = _refusals(tmp_path, LAYOUT)
    assert len(undeclared) == 3
    for p in ("SYNTHESIS.md", "review/claims-REPORT.md",
              "analysis/code-and-data/iv-REPORT.md"):
        assert any(p in r for r in undeclared)


def test_declared_reports_pass(tmp_path):
    assert _refusals(tmp_path, LAYOUT,
                     inputs=("SYNTHESIS.md", "review/claims-REPORT.md"),
                     excluded=("analysis/code-and-data/iv-REPORT.md",)) == []
    assert _refusals(tmp_path, LAYOUT,
                     inputs=("SYNTHESIS.md", "review/claims-REPORT.md",
                             "analysis/code-and-data/iv-REPORT.md")) == []


# ---- the check runner: failures refuse, a missing scanner does not ---------
def fake_checks(tmp_path, style_body, facts_body="import sys; sys.exit(0)"):
    d = tmp_path / "fakechecks"
    write(d, {"check_facts.py": facts_body,
              "check_ledger_coverage.py": "import sys; sys.exit(0)",
              "check_fairness.py": "import sys; sys.exit(0)",
              "check_style.py": style_body})
    return d


MISSING_ENGINE = "import ai_sweep_absent_engine\n"


def run_checks_with(tmp_path, monkeypatch, checks_dir):
    review = tmp_path / "job"
    write(review, {"ISSUES.md": "ledger\n"})
    monkeypatch.setattr(rd, "HERE", str(checks_dir))
    refusals, notes = [], []
    results = rd.run_checks(str(review / "ISSUES.md"), None, refusals, notes)
    return results, refusals, notes


def test_all_checks_clean(tmp_path, monkeypatch):
    results, refusals, notes = run_checks_with(
        tmp_path, monkeypatch, fake_checks(tmp_path, "import sys; sys.exit(0)"))
    assert refusals == [] and notes == []
    assert set(results.values()) == {"clean"}


def test_missing_prose_engine_is_a_note_not_a_refusal(tmp_path, monkeypatch):
    results, refusals, notes = run_checks_with(
        tmp_path, monkeypatch, fake_checks(tmp_path, MISSING_ENGINE))
    assert refusals == []
    assert results["style"] == "clean (no passage scanner)"
    assert any("style check ran without" in n for n in notes)


NO_SCANNER = ("import sys; sys.exit('no passage scanner (PASSAGE_SCANNER unset "
              "or not executable) — the fairness sweep cannot scan')")


def test_unset_passage_scanner_is_a_note_not_a_refusal(tmp_path, monkeypatch):
    checks = fake_checks(tmp_path, NO_SCANNER)
    results, refusals, notes = run_checks_with(tmp_path, monkeypatch, checks)
    assert refusals == [] and results["style"] == "clean (no passage scanner)"


def test_import_error_in_another_check_is_a_failure(tmp_path, monkeypatch):
    _, refusals, _ = run_checks_with(
        tmp_path, monkeypatch,
        fake_checks(tmp_path, "import sys; sys.exit(0)", facts_body=MISSING_ENGINE))
    assert any("facts check fails" in r for r in refusals)


def test_docstring_uses_current_layout():
    assert "sources: review/code-and-data-REPORT.md §R2b; work/logs/battery_run.log" in rd.__doc__


# ---- ERRATA fields: case, list bullets and bold all parse ------------------
@pytest.mark.parametrize("body,blocks", [
    ("status: open\n", True),
    ("Status: open\n", True),
    ("STATUS: Open\n", True),
    ("- status: open\n", True),
    ("* status: open\n", True),
    ("**status:** open\n", True),
    ("**status**: open\n", True),
    ("- **Status:** **open**\n", True),
    ("status: closed\n", False),
    ("status: open\nfinding-bearing: no\n", False),
    ("status: open\nFinding-bearing: No\n", False),
    ("status: open\n- finding-bearing: no\n", False),
    ("- **status:** open\n**finding-bearing:** no\n", False),
    ("status: open\nfinding-bearing: yes\n", True),
])
def test_errata_fields_parse_in_any_case_bullet_or_bold(tmp_path, body, blocks):
    write(tmp_path, {"ERRATA.md": "# Errata\n\n### E1. Slip in Table 2\n" + body})
    assert rd.parse_errata(str(tmp_path / "ERRATA.md")) == (
        ["E1. Slip in Table 2"] if blocks else [])


# ---- an issue may cite a file inside a declared directory primary ----------
def _source_refusals(tmp_path, cited, excluded=()):
    write(tmp_path, {"HANDOFF.md": "status: COMPLETE\n",
                     "04_replication_x/code/main.do": "reg y x",
                     "04_replication_x/code/old.do": "reg y z",
                     "04_replication_xyz/other.do": "x",
                     "loose.log": "x"})
    sha = hashlib.sha256((tmp_path / "HANDOFF.md").read_bytes()).hexdigest()
    lsha, n = rd.dir_listing_sha256(str(tmp_path / "04_replication_x"))
    man = {"handoff_sha256": sha, "status": "COMPLETE",
           "inputs": {"04_replication_x/": {"dir": True, "primary": True,
                                            "entries": n, "listing_sha256": lsha}},
           "excluded": {p: {"disposition": "superseded", "evidence": "x"}
                        for p in excluded}}
    write(tmp_path, {"HANDOFF.manifest.json": json.dumps(man)})
    issues = [{"rank": 1, "fields": {"sources": cited}}]
    assert rd.check_sources(issues, str(tmp_path)) == []
    _, refusals, _ = rd.finalize_checks(
        str(tmp_path / "ISSUES.md"), str(tmp_path), issues,
        str(tmp_path / "HANDOFF.manifest.json"))
    return [r for r in refusals if "outside the accepted" in r]


def test_source_inside_directory_primary_accepted(tmp_path):
    assert _source_refusals(tmp_path, "04_replication_x/code/main.do §L4") == []


def test_cited_directory_primary_accepted(tmp_path):
    """A source may cite a declared directory input itself, slash and all."""
    assert _source_refusals(tmp_path, "04_replication_x/") == []


def test_cited_directory_without_slash_is_missing(tmp_path):
    write(tmp_path, {"04_replication_x/code/main.do": "reg y x"})
    issues = [{"rank": 1, "fields": {"sources": "04_replication_x"}}]
    assert len(rd.check_sources(issues, str(tmp_path))) == 1


@pytest.mark.parametrize("cited,excluded", [
    ("loose.log", ()),
    ("04_replication_xyz/other.do", ()),
    ("04_replication_x/code/old.do", ("04_replication_x/code/old.do",)),
])
def test_source_outside_directory_primary_refused(tmp_path, cited, excluded):
    assert len(_source_refusals(tmp_path, cited, excluded)) == 1


def test_template_comments_on_enum_fields_are_stripped(tmp_path):
    p = tmp_path / "ISSUES.md"
    p.write_text(
        "---\n"
        'paper: A 2020, "T" (J)\n'
        "verdict: Replication: OPEN · 0 HIGH / 1 MEDIUM / 0 LOW   # internal\n"
        "status: INTERIM   # copied from SYNTHESIS.md's status line\n"
        "---\n\n## Summary\nS.\n\n## Issues\n\n"
        "### 1. Title\n"
        "severity: Medium    # the upstream row's\n"
        "category: Reporting\n"
        "evidence: strong   # internal\n"
        "sources: SYNTHESIS.md\n\nBody.\n\n## Assessment\nA.\n",
        encoding="utf-8")
    parsed = rd.parse(str(p))
    meta, issues = parsed[0], parsed[1]
    assert meta["status"] == "INTERIM"
    f = issues[0]["fields"]
    assert f["severity"] == "Medium" and f["evidence"] == "strong"


def test_finalize_checks_handles_none_manifest_path(tmp_path):
    man, refusals, _ = rd.finalize_checks(str(tmp_path / "ISSUES.md"), str(tmp_path), [], None)
    assert man is None and any("HANDOFF.manifest.json is missing" in r for r in refusals)


def test_finalize_checks_allows_interim_when_require_complete_false(tmp_path):
    write(tmp_path, {"HANDOFF.md": "status: INTERIM\n"})
    sha = hashlib.sha256((tmp_path / "HANDOFF.md").read_bytes()).hexdigest()
    write(tmp_path, {"HANDOFF.manifest.json": json.dumps(
        {"handoff_sha256": sha, "status": "INTERIM", "inputs": {}, "excluded": {}})})
    _, ref_final, _ = rd.finalize_checks(
        str(tmp_path / "ISSUES.md"), str(tmp_path), [],
        str(tmp_path / "HANDOFF.manifest.json"), require_complete=True)
    _, ref_preview, _ = rd.finalize_checks(
        str(tmp_path / "ISSUES.md"), str(tmp_path), [],
        str(tmp_path / "HANDOFF.manifest.json"), require_complete=False)
    assert any("not COMPLETE" in r for r in ref_final)
    assert ref_preview == []


def test_sec_flags_catches_bare_and_internal_section_refs(tmp_path):
    import check_style as cs
    p = tmp_path / "ISSUES.md"
    p.write_text(
        "---\npaper: A 2020\n---\n"
        "sources: review/paper-REPORT.md §P1\n"
        "The microcredit application (§7.3, p. 35) drops pooling.\n"
        "The §3.6 simulation flips sign.\n"
        "See the earlier check (version-diff §2.1).\n",
        encoding="utf-8")
    hits = cs.sec_flags(str(p))
    assert [h[0] for h in hits] == [6, 7]
    assert "bare § locator" in hits[0][1]
    assert "review-internal" in hits[1][1]




def test_severity_reason_is_a_field_not_body(tmp_path):
    p = tmp_path / "ISSUES.md"
    p.write_text(
        "---\n"
        'paper: A 2020, "T" (J)\n'
        "verdict: Replication: OPEN · 1 not established / 0 narrower / 3 hold\n"
        "status: COMPLETE\n"
        "---\n\n## Summary\nS.\n\n## Issues\n\n"
        "### 1. Title\n"
        "severity: Medium\n"
        "severity-reason: the kernel is the paper's whole contribution\n"
        "category: Reporting\n"
        "evidence: strong\n"
        "sources: SYNTHESIS.md\n\nBody.\n\n## Assessment\nA.\n",
        encoding="utf-8")
    parsed = rd.parse(str(p))
    iss = parsed[1][0]
    assert iss["fields"]["severity-reason"].startswith("the kernel")
    assert not any("severity-reason" in line for line in iss["body"])


def test_digest_with_no_issues_renders(tmp_path):
    from conftest import run
    p = tmp_path / "ISSUES.md"
    p.write_text(
        "---\n"
        'paper: A 2020, "T" (J)\n'
        "verdict: Replication: OPEN · 0 not established / 0 narrower / 5 hold\n"
        "status: COMPLETE\n"
        "---\n\n## Summary\nEvery claim holds as printed.\n\n## Issues\n\n"
        "## Assessment\nThe evidence supports the paper's claims.\n",
        encoding="utf-8")
    rc, out = run("render_digest.py", p)
    assert rc == 0 and "0 issues" in out, out


def test_missing_cited_source_refused_even_beside_a_twin(tmp_path):
    write(tmp_path, {"new/results.log": "x"})
    issues = [{"rank": 1, "fields": {"sources": "old/results.log"}}]
    assert rd.check_sources(issues, str(tmp_path)) != []


# ---- a worklist FAIL line counts as a failure even without a scanner -------
@pytest.mark.parametrize("tail,ok", [
    ("print('sweep clean')", True),
    ("print('  FAIL  L12 verification-success claim')", False),
    ("print('FAIL:'); print('  - L3 score=2.1')", False),
])
def test_style_fail_line_is_a_failure_even_without_scanner(tmp_path, monkeypatch, tail, ok):
    style = (f"import sys\n{tail.replace('; ', chr(10))}\n"
             "print('INCOMPLETE: the register layer never ran')\nsys.exit(1)\n")
    results, refusals, _ = run_checks_with(
        tmp_path, monkeypatch, fake_checks(tmp_path, style))
    if ok:
        assert results["style"] == "clean (no passage scanner)" and refusals == []
    else:
        assert any("style check fails" in r for r in refusals)


# ---- apparatus: SKILL.md and corpus_rules agree; declaring one is harmless --
def test_skill_apparatus_list_matches_corpus_rules():
    import re
    from conftest import SCRIPTS
    text = (SCRIPTS.parent / "SKILL.md").read_text()
    block = re.search(r"\*\*Apparatus\*\*.*?:(.*?)$", text, re.M).group(1)
    names = {n.lower() for n in re.findall(r"`([^`]+)`", block)}
    assert names <= set(corpus_rules.APPARATUS_FILES)
    assert "issues.exceptions.md" in names


def test_apparatus_declared_not_evidence_is_accepted(tmp_path):
    write(tmp_path, {"HANDOFF.md": "status: COMPLETE\n", "00_INTAKE.md": "x",
                     "PROGRESS.md": "x", "CHANGELOG.md": "x"})
    sha = hashlib.sha256((tmp_path / "HANDOFF.md").read_bytes()).hexdigest()
    excl = {n: {"disposition": "not-evidence"} for n in ("00_INTAKE.md", "PROGRESS.md")}
    write(tmp_path, {"HANDOFF.manifest.json": json.dumps(
        {"handoff_sha256": sha, "status": "COMPLETE", "inputs": {}, "excluded": excl})})
    _, refusals, notes = rd.finalize_checks(
        str(tmp_path / "ISSUES.md"), str(tmp_path), [],
        str(tmp_path / "HANDOFF.manifest.json"))
    assert refusals == [] and notes == []


def test_provenance_line_under_title_in_html_and_markdown(tmp_path):
    from conftest import run
    p = tmp_path / "ISSUES.md"
    p.write_text(
        "---\n"
        'paper: A 2020, "T" (J)\n'
        "verdict: Replication: OPEN · 0 not established / 0 narrower / 5 hold\n"
        "status: COMPLETE\n"
        "---\n\n## Summary\nEvery claim holds as printed.\n\n## Issues\n\n"
        "## Assessment\nThe evidence supports the paper's claims.\n",
        encoding="utf-8")
    rc, out = run("render_digest.py", p)
    assert rc == 0, out
    html = (tmp_path / "DIGEST.html").read_text(encoding="utf-8")
    title = html.index("<h1>")
    assert html.index(rd.PROVENANCE) > title
    assert html.index(rd.PROVENANCE) < html.index("<h2>Summary</h2>")
    assert json.dumps(f"*{rd.PROVENANCE}*")[1:-1] in html


# ---- nothing internal or unrendered reaches the digest ----------------------
def _issue(body):
    return [{"rank": 1, "body_raw": body}]


@pytest.mark.parametrize("body,needle", [
    ("Text.\n\nsources: review/x.md\n", "internal field `sources:`"),
    ("Text.\n\n- severity-reason: the kernel\n", "internal field `severity-reason:`"),
    ("A **bold claim that never closes.\n", "unclosed bold marker"),
    ("A `code span that never closes.\n", "unclosed code span"),
    ("See [the table](.\n", "broken link"),
])
def test_render_problems_flag(body, needle):
    probs = rd.render_problems(_issue(body), {"Summary": "s", "Assessment": "a"})
    assert any(needle in p for p in probs), probs


@pytest.mark.parametrize("body", [
    "Plain text with **bold** and `a ** b` in code.\n",
    "The evidence: is printed on p. 3, mid-line.\n",
    "Evidence: capitalised prose is not a field.\n",
    "```\nsources: inside a fence\n**\n```\n",
])
def test_render_problems_clean(body):
    assert rd.render_problems(_issue(body), {"Summary": "s", "Assessment": "a"}) == []


@pytest.mark.parametrize("body", [
    "The headline (−0.215***, SE 0.05) and 58.46** → 48.81 (p = .101).\n",
    "Collateral×Post +2.679***/+2.812***; (0.887)** in col 2.\n",
])
def test_significance_stars_are_not_markup(body):
    assert rd.render_problems(_issue(body), {"Summary": "s", "Assessment": "a"}) == []


# ---- collapsed-card summary and digestibility warnings ----------------------
def test_summary_renders_inside_collapsed_summary_tag(tmp_path):
    from conftest import run
    p = tmp_path / "ISSUES.md"
    (tmp_path / "SYNTHESIS.md").write_text("ok\n", encoding="utf-8")
    p.write_text(
        "---\n"
        "paper: Smith 2026, \"Short title\" (AER)\n"
        "verdict: Replication: OPEN · Headline: 1 error (1 not established, 0 narrower) · 0 reach (0 not established, 0 narrower) · 0 hold\n"
        "status: COMPLETE\n"
        "---\n\n"
        "## Summary\nShort overview.\n\n"
        "## Issues\n\n"
        "### 1. Outcome counts omit three quarters of notices\n"
        "severity: High\n"
        "category: Data & measurement\n"
        "evidence: established\n"
        "summary: Rebuilt counts flip the headline association negative.\n"
        "sources: SYNTHESIS.md\n\n"
        "Full-page readings reverse the main estimate from +0.07 to −0.03.\n\n"
        "## Assessment\nThe outcome construction removes the main claim.\n",
        encoding="utf-8")
    rc, out = run("render_digest.py", p)
    assert rc == 0, out
    assert "DIGEST WARN" not in out
    assert "words," in out
    html = (tmp_path / "DIGEST.html").read_text(encoding="utf-8")
    sum_open = html.index("<summary>")
    sum_close = html.index("</summary>")
    isum_pos = html.index('<span class="isum">Rebuilt counts flip the headline association negative.</span>')
    assert sum_open < isum_pos < sum_close


def test_digest_warnings_flag_bloat_and_missing_summary():
    long_high = "word " * 250
    long_low = "word " * 150
    long_sum = "word " * 40
    issues = [
        {"rank": 1, "title": "First", "body_raw": long_high,
         "fields": {"severity": "High", "summary": long_sum}},
        {"rank": 2, "title": "Second", "body_raw": long_low,
         "fields": {"severity": "Low"}},
    ]
    sections = {
        "Summary": "word " * 340,
        "Assessment": "word " * 480,
        "References": "ref " * 4500,  # excluded from prose word count
    }
    total, warns = rd.digest_warnings(issues, sections)
    assert total < rd.WORD_CEILING  # References excluded
    joined = "\n".join(warns)
    assert "## Summary is" in joined
    assert "## Assessment synthesis is" in joined
    assert "body is" not in joined  # per-issue lengths are guidance only
    assert "issue #1 'summary:' is" in joined
    assert "issue #2 omits one-line 'summary:'" in joined

    # A substantive synthesis (~280w) plus Avenues / What we know / Caveats (~600w total)
    # stays clean rather than getting squeezed by a whole-section 350w limit.
    rich_asmt = (
        ("word " * 280)
        + "\n\n**Avenues the evidence leaves open**\n\n- " + ("word " * 90)
        + "\n\n**What we know**\n\n" + ("word " * 130)
        + "\n\n**Caveats**\n\n- " + ("word " * 90)
    )
    _, clean_warns = rd.digest_warnings(
        [{"rank": 1, "title": "First", "body_raw": "Short body.",
          "fields": {"severity": "High", "summary": "Short one-liner."}}],
        {"Summary": "Short summary.", "Assessment": rich_asmt},
    )
    assert clean_warns == [], clean_warns

    # A bloated whole Assessment (>850w) still warns even if synthesis <= 450w.
    bloated_subblocks = (
        ("word " * 250)
        + "\n\n**Avenues the evidence leaves open**\n\n- " + ("word " * 250)
        + "\n\n**What we know**\n\n" + ("word " * 200)
        + "\n\n**Caveats**\n\n- " + ("word " * 200)
    )
    _, bloat_warns = rd.digest_warnings(
        [{"rank": 1, "title": "First", "body_raw": "Short body.",
          "fields": {"severity": "High", "summary": "Short one-liner."}}],
        {"Summary": "Short summary.", "Assessment": bloated_subblocks},
    )
    assert any("## Assessment is" in w for w in bloat_warns), bloat_warns

    # Pushing total prose past WORD_CEILING triggers whole-digest warning
    huge_issues = [
        {"rank": k, "title": f"Issue {k}", "body_raw": "word " * 350,
         "fields": {"severity": "High", "summary": "Short one-liner."}}
        for k in range(1, 13)
    ]
    total2, warns2 = rd.digest_warnings(huge_issues, {"Summary": "s", "Assessment": "a"})
    assert total2 > rd.WORD_CEILING
    assert any("total rendered prose is" in w for w in warns2), warns2


# ---- drift since the handoff is a note; length over the ceiling refuses ----
def _complete_job(tmp_path, body_words):
    body = " ".join(["word"] * body_words)
    write(tmp_path, {
        "HANDOFF.md": "status: COMPLETE\n",
        "SYNTHESIS.md": "synthesis\n",
        "ISSUES.md": (
            "---\n"
            'paper: A 2020, "T" (J)\n'
            "verdict: Replication: OPEN · 0 not established / 1 narrower / 3 hold\n"
            "status: COMPLETE\n"
            "---\n\n## Summary\nS.\n\n## Issues\n\n"
            "### 1. Title\n"
            "severity: Medium\n"
            "category: Reporting\n"
            "evidence: strong\n"
            "summary: One line.\n"
            f"sources: SYNTHESIS.md\n\n{body}\n\n## Assessment\nA.\n")})
    sha = hashlib.sha256((tmp_path / "HANDOFF.md").read_bytes()).hexdigest()
    man = {"handoff_sha256": sha, "status": "COMPLETE",
           "inputs": {"SYNTHESIS.md": {"sha256": rd.sha256_file(str(tmp_path / "SYNTHESIS.md"))}},
           "excluded": {}}
    write(tmp_path, {"HANDOFF.manifest.json": json.dumps(man)})


def test_accepted_input_changed_since_handoff_is_a_note(tmp_path):
    _complete_job(tmp_path, 10)
    (tmp_path / "SYNTHESIS.md").write_text("synthesis, corrected\n")
    _, refusals, notes = rd.finalize_checks(
        str(tmp_path / "ISSUES.md"), str(tmp_path), [],
        str(tmp_path / "HANDOFF.manifest.json"))
    assert refusals == []
    assert notes == ["SYNTHESIS.md changed since the handoff"]


@pytest.mark.parametrize("words,ok", [(200, True), (rd.WORD_CEILING + 50, False)])
def test_finalize_refuses_over_the_word_ceiling(tmp_path, monkeypatch, capsys, words, ok):
    _complete_job(tmp_path, words)
    monkeypatch.setattr(rd, "HERE", str(fake_checks(tmp_path, "import sys; sys.exit(0)")))
    monkeypatch.setattr("sys.argv", ["render_digest.py", str(tmp_path / "ISSUES.md"),
                                     "--finalize"])
    if ok:
        rd.main()
        assert "[final]" in capsys.readouterr().out
    else:
        with pytest.raises(SystemExit) as exc:
            rd.main()
        assert exc.value.code == 1
        assert "the ceiling is" in capsys.readouterr().err


def test_stale_check_flags_an_accepted_input_changed_since_the_handoff(tmp_path, monkeypatch, capsys):
    _complete_job(tmp_path, 200)
    monkeypatch.setattr(rd, "HERE", str(fake_checks(tmp_path, "import sys; sys.exit(0)")))
    monkeypatch.setattr("sys.argv", ["render_digest.py", str(tmp_path / "ISSUES.md"),
                                     "--finalize"])
    rd.main()
    capsys.readouterr()
    (tmp_path / "SYNTHESIS.md").write_text("synthesis, corrected\n")
    monkeypatch.setattr("sys.argv", ["render_digest.py", str(tmp_path / "ISSUES.md"),
                                     "--stale-check"])
    with pytest.raises(SystemExit) as exc:
        rd.main()
    assert exc.value.code == 1
    out = capsys.readouterr().out
    assert "STALE" in out and "SYNTHESIS.md changed since the handoff" in out


def test_a_changelog_line_added_after_the_handoff_keeps_the_digest_current(tmp_path, monkeypatch, capsys):
    """A slip logged after the handoff must not send the digest back to the audit."""
    _complete_job(tmp_path, 200)
    write(tmp_path, {"CHANGELOG.md": "- 2026-12-01 audit\n",
                     "ERRATA.md": "# Errata\n"})
    man = json.loads((tmp_path / "HANDOFF.manifest.json").read_text())
    man["inputs"]["CHANGELOG.md"] = {"sha256": rd.sha256_file(str(tmp_path / "CHANGELOG.md"))}
    man["inputs"]["ERRATA.md"] = {"sha256": rd.sha256_file(str(tmp_path / "ERRATA.md"))}
    write(tmp_path, {"HANDOFF.manifest.json": json.dumps(man)})
    monkeypatch.setattr(rd, "HERE", str(fake_checks(tmp_path, "import sys; sys.exit(0)")))
    monkeypatch.setattr("sys.argv", ["render_digest.py", str(tmp_path / "ISSUES.md"), "--finalize"])
    rd.main()
    capsys.readouterr()
    with open(tmp_path / "CHANGELOG.md", "a") as f:
        f.write("- 2026-12-02 digest: slip logged\n")
    with open(tmp_path / "ERRATA.md", "a") as f:
        f.write("\n### Wording slip\nstatus: open\nfinding-bearing: no\n")
    monkeypatch.setattr("sys.argv", ["render_digest.py", str(tmp_path / "ISSUES.md"), "--stale-check"])
    try:
        rd.main()
    except SystemExit as exc:
        assert not exc.code, capsys.readouterr().out
    assert "CURRENT" in capsys.readouterr().out


@pytest.mark.parametrize("rel,rec_extra", [
    ("04_replication_pkg/README.md", {"primary": True}),
    ("README.md", {"primary": True}),
    ("analysis/VALIDATION.md", {}),
])
def test_primary_or_subdirectory_apparatus_names_still_flag_drift(
        tmp_path, monkeypatch, capsys, rel, rec_extra):
    """Basename collisions like 04_replication_pkg/README.md or a primary README.md
    are never skipped as review apparatus."""
    _complete_job(tmp_path, 200)
    write(tmp_path, {rel: "original contents\n"})
    man = json.loads((tmp_path / "HANDOFF.manifest.json").read_text())
    man["inputs"][rel] = {"sha256": rd.sha256_file(str(tmp_path / rel)), **rec_extra}
    write(tmp_path, {"HANDOFF.manifest.json": json.dumps(man)})
    monkeypatch.setattr(rd, "HERE", str(fake_checks(tmp_path, "import sys; sys.exit(0)")))
    monkeypatch.setattr("sys.argv", ["render_digest.py", str(tmp_path / "ISSUES.md"), "--finalize"])
    rd.main()
    capsys.readouterr()
    write(tmp_path, {rel: "mutated contents\n"})
    _, refusals, notes = rd.finalize_checks(
        str(tmp_path / "ISSUES.md"), str(tmp_path), [],
        str(tmp_path / "HANDOFF.manifest.json"))
    assert refusals == []
    assert any(f"{rel} changed since the handoff" in n for n in notes), notes
    monkeypatch.setattr("sys.argv", ["render_digest.py", str(tmp_path / "ISSUES.md"), "--stale-check"])
    with pytest.raises(SystemExit) as exc:
        rd.main()
    assert exc.value.code == 1
    out = capsys.readouterr().out
    assert "STALE" in out and f"{rel} changed since the handoff" in out


def test_check_sources_resolves_bare_name_to_posix_path(tmp_path):
    """Manifest paths use `/`, so a resolved path must too on every OS."""
    write(tmp_path, {"work/logs/results.log": "x\n"})
    issues = [{"rank": 1, "fields": {"sources": "results.log"}}]
    assert rd.check_sources(issues, str(tmp_path)) == []
    assert issues[0]["resolved"] == [("results.log", "work/logs/results.log")]


def test_check_sources_strips_line_numbers(tmp_path):
    write(tmp_path, {
        "data/estimation.csv": "id,y\n1,2\n",
        "work/logs/run.log": "ok\n",
    })
    issues = [{"rank": 1, "fields": {
        "sources": "data/estimation.csv:2; work/logs/run.log:1-2; data/missing.csv:9"}}]
    missing = rd.check_sources(issues, str(tmp_path))
    assert len(missing) == 1
    assert missing[0][:2] == (1, "data/missing.csv")
    assert ("data/estimation.csv", "data/estimation.csv") in issues[0]["resolved"]
    assert ("work/logs/run.log", "work/logs/run.log") in issues[0]["resolved"]


def test_ground_field_renders_badge_and_md_and_validates(tmp_path):
    p = tmp_path / "ISSUES.md"
    p.write_text(
        "---\npaper: A 2020, \"T\" (J)\nstatus: COMPLETE\n---\n\n"
        "## Summary\nS.\n\n## Issues\n\n"
        "### 1. Coding error\nseverity: High\nground: error\ncategory: Data & measurement\n"
        "evidence: established\nsummary: Inverted weights.\nsources: SYNTHESIS.md\n\nBody 1.\n\n"
        "### 2. Scope limit\nseverity: Medium\nground: reach\ncategory: Research design\n"
        "evidence: strong\nsummary: County design.\nsources: SYNTHESIS.md\n\nBody 2.\n\n"
        "### 3. Legacy omit\nseverity: Low\ncategory: Reporting\n"
        "evidence: strong\nsummary: Minor slip.\nsources: SYNTHESIS.md\n\nBody 3.\n\n"
        "## Assessment\nA.\n",
        encoding="utf-8",
    )
    meta, issues, sections = rd.parse(str(p))
    out_html = rd.render(meta, issues, sections, "DIGEST.md")
    assert '<span class="gnd gnd-error">Error</span>' in out_html
    assert '<span class="gnd gnd-reach">Design &amp; reach</span>' in out_html
    md_line = [ln for ln in out_html.splitlines() if ln.startswith("const DIGEST_MD = ")][0]
    md_text = json.loads(md_line[len("const DIGEST_MD = "):-1])
    assert "*High · Error · Data & measurement*" in md_text
    assert "*Medium · Design & reach · Research design*" in md_text
    assert "*Low · Reporting*" in md_text

    bad = tmp_path / "BAD.md"
    bad.write_text(p.read_text(encoding="utf-8").replace("ground: error", "ground: bogus"), encoding="utf-8")
    with pytest.raises(SystemExit):
        rd.parse(str(bad))

    probs = rd.render_problems([{"rank": 1, "body_raw": "Text.\n\nground: error\n"}], {"Summary": "S", "Assessment": "A"})
    assert any("internal field `ground:`" in pr for pr in probs)
