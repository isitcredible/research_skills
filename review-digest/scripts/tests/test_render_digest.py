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
    undeclared = [n for n in notes if "not mentioned" in n]
    assert len(undeclared) == 1
    assert undeclared[0].startswith("notes.md is not mentioned in HANDOFF.md")
    # The note says where the audit lists such a file, and that it refuses nothing.
    assert "`## primaries`" in undeclared[0] and "`## excluded`" in undeclared[0]
    assert "refuses nothing" in undeclared[0]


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
    return [n.split(" — ")[0] for n in notes if "not mentioned" in n]


LAYOUT = {"SYNTHESIS.md": "s", "review/claims-REPORT.md": "c",
          "analysis/code-and-data/iv-REPORT.md": "m",
          "analysis/code-and-data/construction-ledger.md": "not report-class",
          "review/claims-BRIEF.md": "brief twin, not -REPORT",
          "work/scratch-REPORT.md": "skipped dir",
          "04_replication_smith_2024/notes-REPORT.md": "skipped dir",
          "lit/review-REPORT.md": "skipped dir"}


def test_a_report_in_an_excluded_folder_is_mentioned(tmp_path):
    files = {**LAYOUT, "review/old/claims-REPORT.md": "o"}
    inputs = ("SYNTHESIS.md", "review/claims-REPORT.md", "analysis/code-and-data/iv-REPORT.md")
    assert _refusals(tmp_path, files, inputs) == ["review/old/claims-REPORT.md is not mentioned in HANDOFF.md"]
    assert _refusals(tmp_path, files, inputs, excluded=("review/old/",)) == []
    assert _refusals(tmp_path, files, inputs, excluded=("review/old",)) == []


def test_a_source_in_an_excluded_folder_of_a_primary_is_refused(tmp_path):
    assert _source_refusals(tmp_path, "04_replication_x/code/main.do") == []
    assert len(_source_refusals(tmp_path, "04_replication_x/code/main.do", ("04_replication_x/code/",))) == 1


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
    ("finding-bearing: yes\n", True),
    ("", True),
    ("status: resolved\n", True),
    ("route: FOR-AUDIT-REVIEW\n", True),
])
def test_errata_fields_parse_in_any_case_bullet_or_bold(tmp_path, body, blocks):
    write(tmp_path, {"ERRATA.md": "# Errata\n\n### E1. Slip in Table 2\n" + body})
    assert rd.parse_errata(str(tmp_path / "ERRATA.md")) == (
        ["E1. Slip in Table 2"] if blocks else [])


def test_errata_header_only_or_intro_does_not_block(tmp_path):
    write(tmp_path, {"ERRATA.md": "# Errata\n\nNone so far.\n"})
    assert rd.parse_errata(str(tmp_path / "ERRATA.md")) == []
    write(tmp_path, {"ERRATA.md": "# Errata\n\nIntro.\n\n### E1. Fixed\nstatus: closed\n"})
    assert rd.parse_errata(str(tmp_path / "ERRATA.md")) == []
    write(tmp_path, {"ERRATA.md": "route: FOR-AUDIT-REVIEW\nTable 2 wrong.\n"})
    assert rd.parse_errata(str(tmp_path / "ERRATA.md")) == ["route: FOR-AUDIT-REVIEW\nTable 2 wrong."]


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
    _stamp_reads(tmp_path)


FIELDS = ("reading: the article says this on p. 4, in the full sentence.\n"
          "reasoning: the reason given supports the conclusion.\nfit: a causal effect owes this test.\n"
          "reply: the article's answer, on the same page, leaves the issue standing.\n"
          "wording: the title says what the body says.\n")
SECTION_TEXT = ("Every sentence follows from an issue below, the order matches what matters most, "
                "and nothing is claimed beyond the bodies.\n")
FAIRNESS = (f"### 1. Title\nruling: fair\n{FIELDS}\n"
            f"### Summary\nruling: fair\n{SECTION_TEXT}\n### Assessment\nruling: fair\n{SECTION_TEXT}")
FIDELITY = ("Bottom line and coverage: the digest leads where the synthesis leads, and the one "
            "non-holding claim is covered at the severity its row supports. Carried over intact: "
            "every qualifier on the finding is still in the issue, and the title claims no more "
            "than the body. Facts and attributions: the one number matches its log. Motive: none "
            "attributed. Readability: plain.\n")


SECTIONS = "\n### Whole review\nruling: sound\nThe lead is right.\n\n### Opening section\nruling: sound\n"


def _stamp_reads(tmp_path, soundness=True, fairness=FAIRNESS, fidelity=FIDELITY):
    """The judgement files --finalize requires: the audit's soundness record
    and the two fresh reads, stamped with the ledger's current hash. The
    fairness read rules on issue 1, the Summary, and the Assessment; the
    fidelity read says enough to be a read."""
    sha = rd.sha256_file(str(tmp_path / "ISSUES.md"))
    files = {"work/digest/fairness-read.md": f"{fairness}\nissues-sha256: {sha}\n",
             "work/digest/reader-check.md": f"{fidelity}\nissues-sha256: {sha}\n"}
    if soundness:
        files["work/audit/soundness.md"] = "### F1. Title\nruling: sound\n" + SECTIONS
    write(tmp_path, files)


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


def test_a_preview_says_so_at_the_top_and_a_final_digest_does_not(tmp_path, monkeypatch, capsys):
    _complete_job(tmp_path, 50)
    monkeypatch.setattr(rd, "HERE", str(fake_checks(tmp_path, "import sys; sys.exit(0)")))
    monkeypatch.setattr("sys.argv", ["render_digest.py", str(tmp_path / "ISSUES.md")])
    rd.main()
    assert "[preview]" in capsys.readouterr().out
    html = (tmp_path / "DIGEST.html").read_text(encoding="utf-8")
    assert rd.PREVIEW_BANNER == "Preview: not final"
    banner = f'<p class="preview">{rd.PREVIEW_BANNER}</p>'
    assert html.index("<body>") < html.index(banner) < html.index("<h1>")
    md_line = [ln for ln in html.splitlines() if ln.startswith("const DIGEST_MD = ")][0]
    assert json.loads(md_line[len("const DIGEST_MD = "):-1]).startswith(f"**{rd.PREVIEW_BANNER}**\n")
    monkeypatch.setattr("sys.argv", ["render_digest.py", str(tmp_path / "ISSUES.md"), "--finalize"])
    rd.main()
    assert "[final]" in capsys.readouterr().out
    html = (tmp_path / "DIGEST.html").read_text(encoding="utf-8")
    assert rd.PREVIEW_BANNER not in html and "{{PREVIEW}}" not in html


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


def test_ground_none_is_accepted_and_renders_no_label(tmp_path):
    """An issue that maps to no failing claim writes `ground: none`: the line
    is valid, the issue shows no ground label, and no other word passes."""
    p = tmp_path / "ISSUES.md"
    p.write_text(
        "---\npaper: A 2020, \"T\" (J)\nstatus: COMPLETE\n---\n\n"
        "## Summary\nS.\n\n## Issues\n\n"
        "### 1. Unexplained pattern\nseverity: Low\nground: None   # no failing claim\n"
        "category: Data & measurement\nevidence: unresolved\nsummary: Heaped digits.\n"
        "sources: SYNTHESIS.md\n\nBody 1.\n\n"
        "## Assessment\nA.\n",
        encoding="utf-8",
    )
    meta, issues, sections = rd.parse(str(p))
    assert "ground_label" not in issues[0]
    out_html = rd.render(meta, issues, sections, "DIGEST.md")
    assert 'class="gnd ' not in out_html
    md_line = [ln for ln in out_html.splitlines() if ln.startswith("const DIGEST_MD = ")][0]
    md_text = json.loads(md_line[len("const DIGEST_MD = "):-1])
    assert "*Low · Data & measurement*" in md_text

    bad = tmp_path / "BAD.md"
    bad.write_text(p.read_text(encoding="utf-8").replace("ground: None", "ground: n/a"), encoding="utf-8")
    with pytest.raises(SystemExit):
        rd.parse(str(bad))


# ---- the judgement gates: soundness record and the two fresh reads ---------
def _finalize(tmp_path, monkeypatch):
    monkeypatch.setattr(rd, "HERE", str(fake_checks(tmp_path, "import sys; sys.exit(0)")))
    monkeypatch.setattr("sys.argv", ["render_digest.py", str(tmp_path / "ISSUES.md"), "--finalize"])
    rd.main()


def test_finalize_refuses_without_the_audits_soundness_record(tmp_path, monkeypatch, capsys):
    _complete_job(tmp_path, 50)
    (tmp_path / "work" / "audit" / "soundness.md").unlink()
    with pytest.raises(SystemExit) as exc:
        _finalize(tmp_path, monkeypatch)
    assert exc.value.code == 1
    assert "no soundness record" in capsys.readouterr().err


@pytest.mark.parametrize("rel,needle", [
    ("work/digest/fairness-read.md", "no fairness read"),
    ("work/digest/reader-check.md", "no fidelity read"),
])
def test_finalize_refuses_when_a_fresh_read_is_missing(tmp_path, monkeypatch, capsys, rel, needle):
    _complete_job(tmp_path, 50)
    (tmp_path / rel).unlink()
    with pytest.raises(SystemExit) as exc:
        _finalize(tmp_path, monkeypatch)
    assert exc.value.code == 1
    assert needle in capsys.readouterr().err


def test_finalize_refuses_when_the_ledger_changed_after_the_reads(tmp_path, monkeypatch, capsys):
    _complete_job(tmp_path, 50)
    with open(tmp_path / "ISSUES.md", "a") as fh:
        fh.write("\nA trimmed sentence.\n")
    with pytest.raises(SystemExit) as exc:
        _finalize(tmp_path, monkeypatch)
    assert exc.value.code == 1
    err = capsys.readouterr().err
    assert err.count("earlier text of the ledger") == 2
    _stamp_reads(tmp_path)                      # a fresh reader renews the stamps
    _finalize(tmp_path, monkeypatch)
    assert "[final]" in capsys.readouterr().out


def test_finalize_refuses_while_an_issue_is_ruled_unsound(tmp_path, monkeypatch, capsys):
    _complete_job(tmp_path, 50)
    sha = rd.sha256_file(str(tmp_path / "ISSUES.md"))
    write(tmp_path, {"work/digest/fairness-read.md":
                     FAIRNESS.replace("### 1. Title\nruling: fair", "### 1. Title\nruling: unsound")
                     + f"\nissues-sha256: {sha}\n"})
    with pytest.raises(SystemExit) as exc:
        _finalize(tmp_path, monkeypatch)
    assert exc.value.code == 1
    assert "still rules an issue unsound" in capsys.readouterr().err


def test_the_last_stamp_in_a_read_is_the_one_that_counts(tmp_path, monkeypatch, capsys):
    _complete_job(tmp_path, 50)
    sha = rd.sha256_file(str(tmp_path / "ISSUES.md"))
    write(tmp_path, {"work/digest/reader-check.md":
                     f"{FIDELITY}issues-sha256: {'0' * 64}\n\nRe-read of issue 1.\n**issues-sha256:** `{sha}`\n"})
    _finalize(tmp_path, monkeypatch)
    assert "[final]" in capsys.readouterr().out


def test_issues_hash_prints_the_ledger_hash(tmp_path, monkeypatch, capsys):
    _complete_job(tmp_path, 50)
    monkeypatch.setattr("sys.argv", ["render_digest.py", str(tmp_path / "ISSUES.md"), "--issues-hash"])
    with pytest.raises(SystemExit) as exc:
        rd.main()
    assert not exc.value.code
    assert capsys.readouterr().out.strip() == rd.sha256_file(str(tmp_path / "ISSUES.md"))


def test_stale_check_does_not_demand_reads_of_a_digest_finalized_before_them(tmp_path, monkeypatch, capsys):
    _complete_job(tmp_path, 50)
    _finalize(tmp_path, monkeypatch)
    capsys.readouterr()
    for rel in ("work/digest/fairness-read.md", "work/digest/reader-check.md", "work/audit/soundness.md"):
        (tmp_path / rel).unlink()
    monkeypatch.setattr("sys.argv", ["render_digest.py", str(tmp_path / "ISSUES.md"), "--stale-check"])
    try:
        rd.main()
    except SystemExit as exc:
        assert not exc.code, capsys.readouterr().out
    assert "CURRENT" in capsys.readouterr().out


# ---- the fresh reads are read, not only stamped ----------------------------
def _judgement(tmp_path, ranks=(1,)):
    return rd.judgement_refusals(str(tmp_path), rd.sha256_file(str(tmp_path / "ISSUES.md")), list(ranks))


def test_valid_reads_and_a_closed_record_raise_no_refusal(tmp_path):
    _complete_job(tmp_path, 50)
    assert _judgement(tmp_path) == []


def test_reads_holding_nothing_but_the_stamp_are_refused(tmp_path, monkeypatch, capsys):
    _complete_job(tmp_path, 50)
    _stamp_reads(tmp_path, fairness="", fidelity="")
    out = _judgement(tmp_path)
    assert any("has no block for issue 1, the Summary, the Assessment" in r for r in out), out
    assert any("fidelity read" in r and "says too little to be a read: 0 word(s)" in r for r in out), out
    with pytest.raises(SystemExit) as exc:
        _finalize(tmp_path, monkeypatch)
    assert exc.value.code == 1
    assert "says too little to be a read" in capsys.readouterr().err


def test_fidelity_read_needs_forty_words_apart_from_its_stamps(tmp_path):
    _complete_job(tmp_path, 50)
    sha = rd.sha256_file(str(tmp_path / "ISSUES.md"))
    for n, ok in ((39, False), (40, True)):
        write(tmp_path, {"work/digest/reader-check.md":
                         "word " * n + f"\n- --- ###\nissues-sha256: {'0' * 64}\nissues-sha256: {sha}\n"})
        assert (not any("says too little" in r for r in _judgement(tmp_path))) == ok, n


@pytest.mark.parametrize("ruling", ["reword", "unsound"])
def test_a_fairness_ruling_other_than_fair_blocks_finalize(tmp_path, monkeypatch, capsys, ruling):
    _complete_job(tmp_path, 50)
    for block in ("### 1. Title", "### Summary", "### Assessment"):
        _stamp_reads(tmp_path, fairness=FAIRNESS.replace(f"{block}\nruling: fair", f"{block}\nruling: {ruling}"))
        out = _judgement(tmp_path)
        assert len(out) == 1 and f" {ruling} (" in out[0], out
    with pytest.raises(SystemExit) as exc:
        _finalize(tmp_path, monkeypatch)
    assert exc.value.code == 1
    assert f"still rules the Assessment {ruling}" in capsys.readouterr().err


@pytest.mark.parametrize("drop,needle", [
    ("### 1. Title\nruling: fair\n", "no block for issue 1 "),
    ("### Summary\nruling: fair\n", "no block for the Summary "),
    ("### Assessment\nruling: fair\n", "no block for the Assessment "),
])
def test_fairness_read_needs_a_block_for_every_issue_the_summary_and_the_assessment(tmp_path, drop, needle):
    _complete_job(tmp_path, 50)
    _stamp_reads(tmp_path, fairness=FAIRNESS.replace(drop, ""))
    out = _judgement(tmp_path)
    assert len(out) == 1 and needle in out[0], out


def test_fairness_block_without_a_ruling_or_with_an_unknown_one_is_refused(tmp_path):
    _complete_job(tmp_path, 50)
    _stamp_reads(tmp_path, fairness=FAIRNESS.replace("### Summary\nruling: fair", "### Summary\nreading: fine"))
    assert any("block for the Summary has no `ruling:` line" in r for r in _judgement(tmp_path))
    _stamp_reads(tmp_path, fairness=FAIRNESS.replace("### Summary\nruling: fair", "### Summary\nruling: sound"))
    assert any("rules the Summary `sound`, which is not one of fair, reword, unsound" in r
               for r in _judgement(tmp_path))
    # a block that is neither an issue nor a section needs no ruling
    _stamp_reads(tmp_path, fairness=FAIRNESS + "\n### Order of the issues\nThe order matches.\n")
    assert _judgement(tmp_path) == []


def test_the_last_ruling_in_a_fairness_block_is_the_one_that_counts(tmp_path, monkeypatch, capsys):
    _complete_job(tmp_path, 50)
    fixed = FAIRNESS.replace(
        "### 1. Title\nruling: fair",
        "### 1. Title\nruling: reword\nwording: the title drops the qualifier\n"
        "**ruling:** `fair`\ncorrected: reword — the qualifier is back in the title")
    _stamp_reads(tmp_path, fairness=fixed)
    assert _judgement(tmp_path) == []
    _finalize(tmp_path, monkeypatch)
    assert "[final]" in capsys.readouterr().out
    # a re-read appended as a second block for the same issue continues the first
    _stamp_reads(tmp_path, fairness=FAIRNESS.replace("### 1. Title\nruling: fair", "### 1. Title\nruling: reword")
                 + "\n### 1. Title (read again)\nruling: fair\ncorrected: reword — qualifier restored\n")
    assert _judgement(tmp_path) == []
    # and a ruling that ends anywhere but `fair` still blocks
    _stamp_reads(tmp_path, fairness=fixed.replace("**ruling:** `fair`", "ruling: unsound"))
    out = _judgement(tmp_path)
    assert len(out) == 1 and "still rules an issue unsound" in out[0], out


@pytest.mark.parametrize("old,new,needle", [
    *[(line, line.split(":")[0] + ":", f"has nothing after `{line.split(':')[0]}:`") for line in FIELDS.splitlines()],
    ("fit: a causal effect owes this test.\n", "", "has nothing after `fit:`"),
    (FIELDS, "", "has nothing after `reading:`, `reasoning:`, `fit:`, `reply:`, `wording:`; and names no page"),
    ("fit: a causal effect owes this test.", "fit: —", "has nothing after `fit:`"),
    (" on p. 4,", " somewhere,", "block for issue 1 names no page of the article"),
    # a page under another label does not count
    (" on p. 4,", "", "names no page of the article"),
])
def test_an_issues_fairness_block_answers_every_question_with_a_page(tmp_path, old, new, needle):
    _complete_job(tmp_path, 50)
    fairness = FAIRNESS.replace(old, new, 1).replace("the title says", "the title, p. 9, says")
    _stamp_reads(tmp_path, fairness=fairness)
    out = _judgement(tmp_path)
    assert len(out) == 1 and needle in out[0], out


@pytest.mark.parametrize("old,new", [
    ("on p. 4,", "on pp. 4-5,"), ("on p. 4,", "on p.4,"), ("on p. 4,", "on Page 4,"), ("on p. 4,", "on p. A12,"),
    (" on p. 4,", ""),                                      # the page is in `reply:` instead
    ("fit: a causal", "**fit:** a causal"), ("fit: a causal", "- fit: a causal"),
    ("fit: a causal", "fit:\n  a causal"),                  # the answer on the line below its label
])
def test_forms_a_complete_fairness_block_may_take(tmp_path, old, new):
    _complete_job(tmp_path, 50)
    fairness = FAIRNESS.replace(old, new)
    if not new:
        fairness = fairness.replace("on the same page", "on page 7")
    _stamp_reads(tmp_path, fairness=fairness)
    assert _judgement(tmp_path) == []


def test_section_blocks_need_fifteen_words_apart_from_the_ruling(tmp_path):
    _complete_job(tmp_path, 50)
    for name in ("Summary", "Assessment"):
        head = f"### {name}\nruling: fair\n"
        for n, ok in ((0, False), (14, False), (15, True)):
            text = "wording: " + "word " * n
            _stamp_reads(tmp_path, fairness=FAIRNESS.replace(head + SECTION_TEXT, f"{head}{text} — ·\n"))
            out = _judgement(tmp_path)
            assert (out == []) == ok, (name, n, out)
            assert ok or (len(out) == 1 and f"block for the {name} holds {n} word(s)" in out[0]), out


def test_a_missing_block_takes_no_ruling_and_is_no_issue(tmp_path, monkeypatch, capsys):
    _complete_job(tmp_path, 50)
    missing = "\n### Missing\nTable 3 contradicts the text on p. 9.\nruling: unsound\n"
    _stamp_reads(tmp_path, fairness=FAIRNESS + missing,
                 fidelity=FIDELITY + "Missing: the Table 3 point is not in the synthesis; logged in ERRATA.md.\n")
    assert _judgement(tmp_path) == []
    _finalize(tmp_path, monkeypatch)
    assert "[final]" in capsys.readouterr().out
    # it stands in for no block, and a heading that only begins with the word is read as any other
    _stamp_reads(tmp_path, fairness=FAIRNESS.replace("### Summary", "### Missing"))
    assert any("no block for the Summary" in r for r in _judgement(tmp_path))
    _stamp_reads(tmp_path, fairness=FAIRNESS + "\n### Missing controls\nruling: unsound\n")
    assert len(_judgement(tmp_path)) == 1


def test_a_fault_listed_as_missing_is_printed_and_must_be_answered(tmp_path, monkeypatch, capsys):
    """The fairness reader lists under `### Missing` a fault the digest leaves
    out. It must not pass unseen: finalize prints each one, and refuses until
    the fidelity read says what became of them."""
    _complete_job(tmp_path, 50)
    missing = ("\n### Missing\n- Table 3's printed total is 412; its rows sum to 421 (p. 9).\n"
               "- The appendix reports the placebo the text says was not run (p. A4).\n")
    _stamp_reads(tmp_path, fairness=FAIRNESS + missing)
    assert rd.fairness_missing_items(FAIRNESS + missing) == [
        "Table 3's printed total is 412; its rows sum to 421 (p. 9).",
        "The appendix reports the placebo the text says was not run (p. A4)."]
    with pytest.raises(SystemExit):
        _finalize(tmp_path, monkeypatch)
    err = capsys.readouterr().err
    assert "NOTE — the fairness read lists a fault the digest leaves out: Table 3's printed total is 412" in err
    assert "lists 2 fault(s) the digest leaves out under `### Missing`" in err
    assert "the fidelity read says nothing of them" in err
    # answered under a heading or a line that begins `Missing`: the items are still printed
    for answer in ("### Missing\nBoth are in the synthesis, under the data findings.\n",
                   "- **Missing:** the total is logged in ERRATA.md; the placebo is in the synthesis.\n"):
        _stamp_reads(tmp_path, fairness=FAIRNESS + missing, fidelity=FIDELITY + answer)
        _finalize(tmp_path, monkeypatch)
        cap = capsys.readouterr()
        assert "[final]" in cap.out and cap.err.count("lists a fault the digest leaves out") == 2
    # a block that lists nothing asks nothing of the fidelity reader
    for empty in ("None.", "- none", "Nothing found.", ""):
        assert rd.fairness_missing_items(f"### Missing\n{empty}\n") == []
        _stamp_reads(tmp_path, fairness=FAIRNESS + f"\n### Missing\n{empty}\n")
        assert rd.missing_refusals(str(tmp_path)) == ([], [])


def test_an_operators_decision_to_keep_an_issue_closes_its_block(tmp_path):
    """A reader who still disputes an issue after the rounds allowed has no
    veto: the dispute goes to the operator, whose decision to keep the issue
    is written under the unchanged ruling."""
    _complete_job(tmp_path, 50)
    for ruling in ("unsound", "reword"):
        disputed = FAIRNESS.replace("### 1. Title\nruling: fair", f"### 1. Title\nruling: {ruling}")
        _stamp_reads(tmp_path, fairness=disputed)
        assert len(_judgement(tmp_path)) == 1
        for line, closes in (("operator: keep — the appendix answers the reader's point (2026-12-25)", True),
                             ("**operator:** keep - the reader had not seen the cited source (2026-12-25)", True),
                             ("operator: keep (2026-12-25)", False),                    # no reason
                             ("operator: keep — the appendix answers the point", False),    # no date
                             ("operator: drop — remove the issue (2026-12-25)", False),     # carried out, not written in
                             ("The operator may keep it.", False)):
            _stamp_reads(tmp_path, fairness=disputed.replace(f"ruling: {ruling}", f"ruling: {ruling}\n{line}"))
            assert (_judgement(tmp_path) == []) == closes, (ruling, line, _judgement(tmp_path))
    # an earlier decision does not close a later ruling on the issue as it now stands
    later = disputed.replace("ruling: reword", "ruling: unsound\noperator: keep — as it is (2026-12-20)\nruling: reword")
    _stamp_reads(tmp_path, fairness=later)
    assert len(_judgement(tmp_path)) == 1
    # the line stands in for no ruling, and does not make an unknown word a ruling
    for first in ("reading: p. 4", "ruling: maybe"):
        _stamp_reads(tmp_path, fairness=FAIRNESS.replace(
            "### 1. Title\nruling: fair", f"### 1. Title\n{first}\noperator: keep — as it is (2026-12-25)"))
        assert len(_judgement(tmp_path)) == 1, first


def test_a_dispute_the_operator_kept_needs_a_sentence_in_the_caveats(tmp_path):
    _complete_job(tmp_path, 50)
    kept = FAIRNESS.replace("### 1. Title\nruling: fair", "### 1. Title\nruling: unsound\n"
                            "operator: keep — the appendix answers the reader's point (2026-12-25)")
    said = "**Caveats**\n\n- An independent reader disputed the first issue, on the ground that the appendix answers it.\n"
    for fairness, assessment, refused in ((kept, "A.\n\n**Caveats:** None\n", True), (kept, "A.\n\n**Caveats**\n\n- None.\n", True),
                                          (kept, "A.\n\nCaveats: None\n", True), (kept, "A.\n", True),
                                          (kept, "A.\n\n" + said, False), (kept, "A.\n\n### Caveats\n" + said[12:], False),
                                          (kept, None, False),                  # the ledger was not passed
                                          (FAIRNESS, "A.\n\n**Caveats:** None\n", False)):
        _stamp_reads(tmp_path, fairness=fairness)
        out = rd.judgement_refusals(str(tmp_path), rd.sha256_file(str(tmp_path / "ISSUES.md")), [1], assessment)
        assert (len(out) == 1) == refused and (out == []) != refused, (assessment, out)
        if refused:
            assert "is closed by `operator: keep`" in out[0] and "the digest's Caveats say nothing" in out[0], out


def test_fairness_blocks_follow_the_ledgers_issue_numbers(tmp_path):
    _complete_job(tmp_path, 50)
    two = FAIRNESS + f"\n### 2. Second\nruling: fair\n{FIELDS}"
    _stamp_reads(tmp_path, fairness=two)
    assert _judgement(tmp_path, ranks=(1, 2)) == []
    assert any("no block for issue 3 " in r for r in _judgement(tmp_path, ranks=(1, 2, 3)))
    # a block left over from an issue no longer in the ledger must not hide a standing ruling
    _stamp_reads(tmp_path, fairness=two.replace("### 2. Second\nruling: fair", "### 2. Second\nruling: unsound"))
    out = _judgement(tmp_path, ranks=(1,))
    assert len(out) == 1 and "a number no longer in the ledger" in out[0], out


# ---- the audit's soundness record: no ruling left open ---------------------
SYN = "# Synthesis\n\n## Status\nCOMPLETE\nReplication: TRUSTWORTHY\n\n## Findings\n### F1. Title\n### F2. Other\n"


def _soundness(tmp_path, record, synthesis=SYN, ledger=None):
    files = {"work/audit/soundness.md": record, "SYNTHESIS.md": synthesis}
    if ledger:
        files["analysis/claims/claim-ledger.csv"] = ledger
    write(tmp_path, files)
    return rd.soundness_refusals(str(tmp_path))


CLOSED = ("### F1. Title\nruling: sound\ncorrected: reword — qualifier restored\n\n"
          "### F2. Other\n**ruling:** `sound`\n" + SECTIONS)


@pytest.mark.parametrize("extra", [
    "",
    "\n### F9. Dropped\nruling: withdraw\n",                 # withdrawn and out of the synthesis
    "\n### ADD. A strength not credited\nruling: withdraw\n",  # rejected by the verdict stage
    "\n### CL07. A claim the paper never makes\nruling: withdraw\n",
])
def test_closed_soundness_rulings_raise_no_refusal(tmp_path, extra):
    assert _soundness(tmp_path, CLOSED + extra,
                      ledger="claim_id,claim\nCL01,A claim\n") == []


@pytest.mark.parametrize("record,needle", [
    (CLOSED.replace("### F2. Other\n**ruling:** `sound`", "### F2. Other\nruling: rebuild"), "`rebuild` on F2"),
    (CLOSED.replace("### F2. Other\n**ruling:** `sound`", "### F2. Other\nruling: reword"), "`reword` on F2"),
    (CLOSED.replace("### F2. Other\n**ruling:** `sound`", "### F2. Other\nruling: withdraw"), "`withdraw` on F2"),
    (CLOSED + "\n### ADD. A strength not credited\nruling: add\n", "`add` on 'ADD. A strength not credited'"),
    (CLOSED + "\n### CL01. A claim\nruling: withdraw\n", "`withdraw` on CL01"),
    (CLOSED + "\n### The point about canals\nruling: withdraw\n", "`withdraw` on 'The point about canals'"),
    (CLOSED.replace("### Whole review\nruling: sound", "### Whole review\nruling: rebuild"), "`rebuild` on 'Whole review'"),
    (CLOSED.replace("### Whole review\nruling: sound", "### Whole review\nruling: withdraw"), "`withdraw` on 'Whole review'"),
    (CLOSED.replace("### Opening section\nruling: sound", "### Opening section\nruling: withdraw"),
     "`withdraw` on 'Opening section'"),
])
def test_an_open_soundness_ruling_is_a_refusal(tmp_path, record, needle):
    out = _soundness(tmp_path, record, ledger="claim_id,claim\nCL01,A claim\n")
    assert len(out) == 1, out
    assert "still has an open ruling: " + needle in out[0]


def test_an_add_block_ruled_sound_is_told_to_be_retitled(tmp_path):
    out = _soundness(tmp_path, CLOSED + "\n### ADD. A strength not credited\nruling: sound\n")
    assert len(out) == 1, out
    assert ("`### ADD. A strength not credited` is ruled `sound` but still titled ADD: retitle it with the "
            "number of the finding that adopted it, or rule it `withdraw`") in out[0]
    assert "still has an open ruling" not in out[0]


def test_a_soundness_block_with_no_ruling_or_an_unknown_one_is_a_refusal(tmp_path):
    out = _soundness(tmp_path, CLOSED + "\n### F3. Third\nreading: fine\n\n### F4. Fourth\nruling: fair\n")
    assert len(out) == 2, out
    assert "no `ruling:` line: 'F3. Third'" in out[0]
    assert "rules 'F4. Fourth' `fair`, which is not one of" in out[1]


@pytest.mark.parametrize("record,needle", [
    (CLOSED.replace("### F2. Other\n**ruling:** `sound`\n", ""), "has no block for finding F2 of SYNTHESIS.md"),
    (CLOSED.replace("### Whole review\nruling: sound\n", ""), "has no '### Whole review' block"),
    (CLOSED.replace("### Opening section\nruling: sound\n", ""), "has no '### Opening section' block"),
])
def test_a_finding_or_section_the_audit_never_ruled_on_is_a_refusal(tmp_path, record, needle):
    out = _soundness(tmp_path, record)
    assert len(out) == 1 and needle in out[0], out


def test_finalize_refuses_over_an_unaudited_finding_and_stale_check_does_not(tmp_path, monkeypatch, capsys):
    _complete_job(tmp_path, 50)
    _finalize(tmp_path, monkeypatch)
    capsys.readouterr()
    # an audited job whose record lacks a finding and both sections, rated OPEN with no reason
    write(tmp_path, {"work/audit/soundness.md": "### F1. Title\nruling: sound\n"})
    monkeypatch.setattr("sys.argv", ["render_digest.py", str(tmp_path / "ISSUES.md"), "--stale-check"])
    try:
        rd.main()
    except SystemExit as exc:
        assert not exc.code, capsys.readouterr().out
    assert "CURRENT" in capsys.readouterr().out
    write(tmp_path, {"SYNTHESIS.md": "# S\n\n## Status\nCOMPLETE\nReplication: OPEN\n\n### D1. Coverage\n### F1. Title\n"})
    with pytest.raises(SystemExit) as exc:
        _finalize(tmp_path, monkeypatch)
    assert exc.value.code == 1
    err = capsys.readouterr().err
    for needle in ("no block for finding D1", "no '### Whole review' block", "no '### Opening section' block",
                   "Replication: OPEN with no line `open because:"):
        assert needle in err


@pytest.mark.parametrize("lines,ok", [
    ("Replication: OPEN", False), ("Replication: OPEN\nopen because:", False),
    ("Replication: OPEN\nopen because: Table 4 needs restricted data", True),
    ("- **Replication:** `OPEN`\n- **open because:** Table 4 needs restricted data", True)])
def test_an_open_review_needs_its_reason(tmp_path, lines, ok):
    out = _soundness(tmp_path, CLOSED, synthesis=SYN.replace("Replication: TRUSTWORTHY", lines))
    assert out == [] if ok else (len(out) == 1 and "with no line `open because:" in out[0]), out


@pytest.mark.parametrize("line", ["Replication: UNSOUND", "- **Replication:** `UNSOUND`.",
                                  "`COMPLETE` · Replication: UNSOUND"])
def test_an_unsound_synthesis_is_a_refusal(tmp_path, line):
    out = _soundness(tmp_path, CLOSED, synthesis=SYN.replace("Replication: TRUSTWORTHY", line))
    assert len(out) == 1 and "SYNTHESIS.md says Replication: UNSOUND" in out[0], out
    assert _soundness(tmp_path, CLOSED, synthesis=SYN + "\n## Moves and rulings\n- Replication: UNSOUND before F2 was rebuilt.\n") == []


def test_finalize_refuses_on_an_open_ruling_and_on_an_unsound_review(tmp_path, monkeypatch, capsys):
    _complete_job(tmp_path, 50)
    write(tmp_path, {"work/audit/soundness.md": "### F1. Title\nruling: rebuild\n"})
    with pytest.raises(SystemExit) as exc:
        _finalize(tmp_path, monkeypatch)
    assert exc.value.code == 1
    assert "still has an open ruling: `rebuild` on F1" in capsys.readouterr().err


def test_stale_check_does_not_read_the_rulings(tmp_path, monkeypatch, capsys):
    """--stale-check is unchanged: a digest finalized before these gates stays CURRENT."""
    _complete_job(tmp_path, 50)
    _finalize(tmp_path, monkeypatch)
    capsys.readouterr()
    sha = rd.sha256_file(str(tmp_path / "ISSUES.md"))
    write(tmp_path, {"work/audit/soundness.md": "### F1. Title\nruling: rebuild\n",
                     "work/digest/fairness-read.md": f"### 1. Title\nruling: reword\n\nissues-sha256: {sha}\n",
                     "work/digest/reader-check.md": f"issues-sha256: {sha}\n"})
    monkeypatch.setattr("sys.argv", ["render_digest.py", str(tmp_path / "ISSUES.md"), "--stale-check"])
    try:
        rd.main()
    except SystemExit as exc:
        assert not exc.code, capsys.readouterr().out
    assert "CURRENT" in capsys.readouterr().out


def test_soundness_rule_matches_the_review_skills_copy():
    """render_digest.py copies check_manifest.py's rule for an open ruling and
    for reading `Replication:`; the two must give the same answers."""
    import importlib.util
    from conftest import SCRIPTS
    path = SCRIPTS.parents[1] / "review" / "scripts" / "check_manifest.py"
    if not path.is_file():
        pytest.skip("the review skill is not beside review-digest")
    spec = importlib.util.spec_from_file_location("check_manifest_for_parity", path)
    cm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cm)
    assert rd.SOUND_RULINGS == cm.SOUND_RULINGS and rd.ADD_SOUND == cm.ADD_SOUND
    heads = ["F1. Title", "F9. Gone", "D1. Design", "CL01. A claim", "CL07. Not in the ledger",
             "ADD. A strength", "ADD1. Another", "Additional note", "Whole review", "The whole review (rows: CL09)", "Opening section",
             "A free title", "Finding F9 again", "Finding F1 again", "The claim CL01", "The claim CL07"]
    bodies = [f"ruling: {r}\n" for r in (*cm.SOUND_RULINGS, "fair")]
    heads += ["CH1. A chain finding", "CH2. Gone from the chain map", "C4. A stage finding"]
    bodies += ["reading: no ruling here\n", "**ruling:** `sound`\nruling: rebuild\n",
               "- ruling: withdraw\ncorrected: x\n"]
    keep = "operator: keep — the verdict stage's reading stands (2026-12-25)\n"
    bodies += [f"ruling: {r}\n{keep}" for r in (*cm.SOUND_RULINGS, "fair")] + [
        keep, "ruling: rebuild\noperator: keep (2026-12-25)\n", "ruling: rebuild\noperator: drop — x (2026-12-25)\n"]
    record = "".join(f"### {h}\n{b}\n" for h in heads for b in bodies)
    syn = "# S\n\n## Findings\n### D1. Design\n### F1. Title\n"
    assert rd.soundness_rulings(record, syn, {"CL01"}) == cm.soundness_rulings(record, syn, {"CL01"})
    assert rd.soundness_rulings(record) == cm.soundness_rulings(record)
    standing = {"CH1", "C4"}
    both = rd.soundness_rulings(record, syn, {"CL01"}, standing)
    assert both == cm.soundness_rulings(record, syn, {"CL01"}, standing)
    states = {(h, r): st for h, r, st in rd.soundness_rulings(
        "".join(f"### {h}\nruling: withdraw\n\n" for h in heads), syn, {"CL01"}, standing)}
    assert states[("CH1. A chain finding", "withdraw")] == "open"          # still stated in the chain map
    assert states[("CH2. Gone from the chain map", "withdraw")] == "closed"
    assert {st for _, _, st in both} == {"closed", "kept", "open", "none", "invalid"}
    for rec in (record, "", "### F1. Title\n", "### D1. Design\n### F10. X\n### Opening section: the lead\n",
                "### The whole review\n### Not the Opening section\n"):
        assert rd.soundness_gaps(rec, syn) == cm.soundness_gaps(rec, syn), rec
    assert rd.soundness_gaps("### F10. X\n### Whole review\n", syn) == (["D1", "F1"], ["Opening section"])
    for text in ("# S\n\n## Status\nCOMPLETE\nReplication: UNSOUND\n",
                 "# S\n\n> **Replication: TRUSTWORTHY** (x)\n\n## Status\nCOMPLETE\n",
                 "# S\n\n## Status\n- **Replication:** `OPEN`.\n\n## Moves\nReplication: UNSOUND\n",
                 "# S\n\n## Status\nCOMPLETE\n\n## Moves\nReplication: UNSOUND\n", "# S\n",
                 "# S\n\n## Status\nReplication: OPEN\n- **open because:** Table 4\n",
                 "# S\n\n## Status\nReplication: OPEN\nopen because:\n\n## Moves\nopen because: x\n"):
        assert rd.replication_rating(text) == cm.synthesis_status(text)[1], text
        assert rd.open_because(text) == cm.open_because(text), text


def test_standing_findings_are_read_alike_by_both_skills(tmp_path):
    """A finding ruled `withdraw` is closed only once it is gone from the file
    that first stated it; both skills must find the same findings standing."""
    import importlib.util
    from conftest import SCRIPTS
    path = SCRIPTS.parents[1] / "review" / "scripts" / "check_manifest.py"
    if not path.is_file():
        pytest.skip("the review skill is not beside review-digest")
    spec = importlib.util.spec_from_file_location("check_manifest_for_standing", path)
    cm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cm)
    write(tmp_path, {
        "analysis/claims/chain-map.md": "# Chain map\n\n## Joint-by-joint alignment\n### J1. A joint\n\n"
                                        "## Findings\n### CH1. Split margin\nbears on: CL01\n",
        "review/code-and-data-REPORT.md": "## Findings\n### C4. A slip\n### Coverage of sources\n",
        "review/claims-REPORT.md": "## Findings\n### L2: Another\n",
        "analysis/code-and-data/iv-diagnostics-REPORT.md": "## Findings\n### IV1. Weak first stage\n",
        "analysis/code-and-data/notes.md": "### X9. Not a report\n",
        "review/challenge-REPORT.md": "### CH9. A ruling, not a finding\n"})
    got = rd.standing_finding_ids(str(tmp_path))
    assert got == cm.standing_finding_ids(tmp_path)
    assert got == {"J1": "analysis/claims/chain-map.md", "CH1": "analysis/claims/chain-map.md",
                   "C4": "review/code-and-data-REPORT.md", "L2": "review/claims-REPORT.md",
                   "IV1": "analysis/code-and-data/iv-diagnostics-REPORT.md"}
    # and the digest refuses on a withdrawn chain finding that the chain map still states
    write(tmp_path, {"SYNTHESIS.md": "# S\n\n## Findings\n### F1. Title\n",
                     "work/audit/soundness.md": "### F1. Title\nruling: sound\n" + SECTIONS
                                                + "### CH1. Split margin\nruling: withdraw\n"})
    out = rd.soundness_refusals(str(tmp_path))
    assert len(out) == 1 and "open ruling: `withdraw` on CH1" in out[0], out
    (tmp_path / "analysis/claims/chain-map.md").write_text("# Chain map\n\n## Findings\n")
    assert rd.soundness_refusals(str(tmp_path)) == []
    # a dispute the operator decided closes its block, though never beside a TRUSTWORTHY rating
    rec = tmp_path / "work/audit/soundness.md"
    rec.write_text(rec.read_text().replace(
        "### F1. Title\nruling: sound", "### F1. Title\nruling: rebuild\noperator: keep — the reading stands (2026-12-25)"))
    syn = "# S\n\n## Status\nCOMPLETE\nReplication: {}\nopen because: F1 is disputed\n\n## Findings\n### F1. Title\n"
    (tmp_path / "SYNTHESIS.md").write_text(syn.format("OPEN"))
    assert rd.soundness_refusals(str(tmp_path)) == []
    (tmp_path / "SYNTHESIS.md").write_text(syn.format("TRUSTWORTHY"))
    out = rd.soundness_refusals(str(tmp_path))
    assert len(out) == 1 and "closes F1 by `operator: keep` while SYNTHESIS.md says Replication: TRUSTWORTHY" in out[0], out


def test_fidelity_read_retained_round1_or_blockquote_unsound_does_not_deadlock(tmp_path):
    _complete_job(tmp_path, 50)
    sha = rd.sha256_file(str(tmp_path / "ISSUES.md"))
    write(tmp_path, {
        "work/digest/reader-check.md": (
            "### 1. Title\n"
            "> ruling: unsound\n"
            "Checked against the synthesis, claim ledger, and primary logs in both rounds; the wording "
            "was updated cleanly in round 2 with all numbers, scope qualifiers, table references, and "
            "verbatim quotations verified directly against the accepted inputs and no remaining mismatch "
            "between the issue body, title, and synthesis.\n"
            "ruling: fair\n\n"
            f"issues-sha256: {sha}\n"
        ),
    })
    assert rd.judgement_refusals(str(tmp_path), sha, [1]) == []
    # A trailing ## Stamp after ### Missing\nNone. is not parsed as a missing fault
    assert rd.fairness_missing_items("### Missing\nNone.\n\n## Stamp\nissues-sha256: " + sha + "\n") == []
