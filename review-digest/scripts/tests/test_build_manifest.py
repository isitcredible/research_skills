"""build_manifest.py — commented/list-marker status lines, and the
docstring template passes its own parser."""
import json
import re
import textwrap

import pytest

from conftest import run, write

import build_manifest as bm

BODY = ("\n## inputs\n- SYNTHESIS.md\n\n## primaries\n- 01_paper.pdf\n"
        "\n## excluded\n\n## conflicts\n- none\n")


@pytest.mark.parametrize("head", [
    "status: COMPLETE            # COMPLETE | INTERIM | BLOCKED\n",
    "- status: COMPLETE  # list-marker form\n",
    "status: COMPLETE\n",
])
def test_status_comment_and_list_marker(tmp_path, head):
    write(tmp_path, {"HANDOFF.md": "# HANDOFF\n" + head + "audit: 2026-10-03   # anchor\n" + BODY,
                     "SYNTHESIS.md": "s", "01_paper.pdf": b"%PDF"})
    rc, out = run("build_manifest.py", tmp_path / "HANDOFF.md")
    assert rc == 0, out
    man = json.loads((tmp_path / "HANDOFF.manifest.json").read_text())
    assert man["status"] == "COMPLETE" and man["audit"] == "2026-10-03"


def test_bad_status_still_fails(tmp_path):
    write(tmp_path, {"HANDOFF.md": "status: DONE  # nope\n" + BODY,
                     "SYNTHESIS.md": "s", "01_paper.pdf": b"%PDF"})
    rc, out = run("build_manifest.py", tmp_path / "HANDOFF.md")
    assert rc == 1 and "status must be one of" in out


def test_docstring_template_passes_its_parser(tmp_path):
    doc = bm.__doc__
    start = doc.index("  # HANDOFF")
    end = doc.index("Header fields")
    template = textwrap.dedent(doc[start:end]).strip() + "\n"
    assert "review/code-and-data-REPORT.md" in template
    write(tmp_path, {"HANDOFF.md": template})
    _, _, inputs, primaries, excluded, _ = bm.parse_handoff(str(tmp_path / "HANDOFF.md"))
    for p in inputs + primaries + [e["path"] for e in excluded]:
        p = re.split(r"\s+#|§", p)[0].strip()
        if p.endswith("/"):
            (tmp_path / p / "x.do").parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / p / "x.do").write_text("x")
        else:
            write(tmp_path, {p: "x"})
    rc, out = run("build_manifest.py", tmp_path / "HANDOFF.md")
    assert rc == 0, out


def _handoff(tmp_path, excluded="", ledger=None):
    files = {"HANDOFF.md": "status: COMPLETE\n\n## inputs\n- SYNTHESIS.md\n"
                           "\n## primaries\n- 01_paper.pdf\n"
                           f"\n## excluded\n{excluded}\n## conflicts\n- none\n",
             "SYNTHESIS.md": "s", "01_paper.pdf": b"%PDF"}
    if ledger is not None:
        files["analysis/claims/claim-ledger.csv"] = ledger
    write(tmp_path, files)
    return run("build_manifest.py", tmp_path / "HANDOFF.md")


def test_excluded_none_accepted(tmp_path):
    rc, out = _handoff(tmp_path, excluded="- none\n")
    assert rc == 0, out
    assert json.loads((tmp_path / "HANDOFF.manifest.json").read_text())["excluded"] == {}


@pytest.mark.parametrize("status,ok", [("settled", True), ("INTERIM", False),
                                       ("interim", False),
                                       ("INTERIM - deposit test unrun", False),
                                       ("INTERIM # deposit test unrun", False),
                                       ("INTERIM: awaiting data", False),
                                       ("`INTERIM`", False),
                                       ("Interim (one test left)", False),
                                       ("settled - was INTERIM until the rerun", True),
                                       ("INTERIM-deposit test unrun", False),
                                       ("unverified-here", True),
                                       ("untested-here", True),
                                       ("unverifiable", True)])
def test_interim_claims_block_complete(tmp_path, status, ok):
    rc, out = _handoff(tmp_path, ledger=f"claim,severity,status\nc1,HIGH,settled\n"
                                        f"c2,MEDIUM,{status}\n")
    assert (rc == 0) == ok, out
    if not ok:
        assert "INTERIM claim(s) at row(s) 3" in out


@pytest.mark.parametrize("status,ok", [("provisional", False), ("Provisional", False),
                                       ("provisional - awaiting the verdict re-run", False),
                                       ("provisional (audit row)", False),
                                       ("provisionally settled", True),
                                       ("untested", True)])
def test_provisional_claims_block_complete_by_first_word(tmp_path, status, ok):
    rc, out = _handoff(tmp_path, ledger=f"claim,status\nc1,settled\nc2,{status}\n")
    assert (rc == 0) == ok, out
    if not ok:
        assert "provisional claim(s) at row(s) 3" in out


def test_interim_allowed_when_status_interim(tmp_path):
    write(tmp_path, {"analysis/claims/claim-ledger.csv": "claim,status\nc1,INTERIM\n"})
    rc, out = _handoff(tmp_path, ledger="claim,status\nc1,INTERIM\n")
    assert rc == 1   # COMPLETE handoff
    (tmp_path / "HANDOFF.md").write_text(
        (tmp_path / "HANDOFF.md").read_text().replace("COMPLETE", "INTERIM"))
    rc, out = run("build_manifest.py", tmp_path / "HANDOFF.md")
    assert rc == 0, out


def test_claim_ledger_without_status_column_warns(tmp_path):
    rc, out = _handoff(tmp_path, ledger="claim,severity\nc1,HIGH\n")
    assert rc == 0 and "WARN" in out and "no status column" in out


# ---- an excluded stage/module report must be superseded by a declared input --
def _report_handoff(tmp_path, entry):
    write(tmp_path, {
        "HANDOFF.md": "status: INTERIM\n\n## inputs\n- SYNTHESIS.md\n"
                      "- review/claims-REPORT.md\n\n## primaries\n- 01_paper.pdf\n"
                      f"\n## excluded\n{entry}\n\n## conflicts\n- none\n",
        "SYNTHESIS.md": "s", "01_paper.pdf": b"%PDF", "review/claims-REPORT.md": "c",
        "review/old-claims-REPORT.md": "o", "notes/rebuilt.md": "r",
        "work/snap/claims-REPORT.md": "snapshot"})
    return run("build_manifest.py", tmp_path / "HANDOFF.md")


@pytest.mark.parametrize("entry,ok", [
    ("- review/old-claims-REPORT.md | superseded | rebuilt as review/claims-REPORT.md", True),
    ("- review/old-claims-REPORT.md | superseded | rebuilt as `review/claims-REPORT.md`.", True),
    ("- review/old-claims-REPORT.md | superseded | rebuilt as\n  review/claims-REPORT.md (C4)", True),
    ("- review/old-claims-REPORT.md | superseded | rebuilt as claims-REPORT.md", False),
    ("- review/old-claims-REPORT.md | superseded | replaced by the rebuilt claims report", False),
    ("- review/old-claims-REPORT.md | superseded | replaced by notes/rebuilt.md", False),
    ("- review/old-claims-REPORT.md | not-evidence | module not fired (stub)", False),
    ("- review/old-claims-REPORT.md | withdrawn | wrong sample", False),
    ("- work/snap/claims-REPORT.md | not-evidence | pre-edit snapshot", True),
    ("- notes/rebuilt.md | exploratory | working notes", True),
])
def test_excluded_report_needs_declared_replacement(tmp_path, entry, ok):
    rc, out = _report_handoff(tmp_path, entry)
    assert (rc == 0) == ok, out
    if not ok:
        assert "review/old-claims-REPORT.md" in out


# ---- a directory under ## inputs binds each file by its own hash ----------
DIR_BODY = ("status: COMPLETE\naudit: 2026-11-17\n\n## inputs\n- SYNTHESIS.md\n"
            "- work/logs/\n\n## primaries\n- 01_paper.pdf\n\n## excluded\n"
            "- work/logs/old.log | superseded | rerun as a.log\n\n## conflicts\n- none\n")


def test_input_directory_expands_to_files(tmp_path):
    write(tmp_path, {"HANDOFF.md": DIR_BODY, "SYNTHESIS.md": "s", "01_paper.pdf": b"%PDF",
                     "work/logs/a.log": "a", "work/logs/sub/b.log": "b",
                     "work/logs/old.log": "o", "work/logs/.hidden": "h",
                     "work/logs/__pycache__/x.pyc": b"x"})
    rc, out = run("build_manifest.py", tmp_path / "HANDOFF.md")
    assert rc == 0, out
    man = json.loads((tmp_path / "HANDOFF.manifest.json").read_text())
    ins = man["inputs"]
    assert {"work/logs/a.log", "work/logs/sub/b.log"} <= set(ins)
    assert "work/logs/" not in ins and "work/logs/old.log" not in ins
    assert not any(".hidden" in k or "__pycache__" in k for k in ins)
    assert all("sha256" in ins[k] for k in ("work/logs/a.log", "work/logs/sub/b.log"))
    assert "work/logs/old.log" in man["excluded"]


def test_empty_input_directory_fails(tmp_path):
    body = DIR_BODY.replace("- work/logs/old.log | superseded | rerun as a.log\n", "")
    write(tmp_path, {"HANDOFF.md": body, "SYNTHESIS.md": "s", "01_paper.pdf": b"%PDF"})
    (tmp_path / "work/logs").mkdir(parents=True)
    rc, out = run("build_manifest.py", tmp_path / "HANDOFF.md")
    assert rc == 1 and "holds no files" in out


def test_excluded_folder_and_provisional_claims_and_redirected_log(tmp_path):
    import subprocess
    import sys
    from pathlib import Path

    handoff = (
        "status: COMPLETE\naudit: 2026-12-12\n\n"
        "## inputs\n- SYNTHESIS.md\n- work/audit/\n- work/challenge/\n\n"
        "## primaries\n- 01_paper.pdf\n\n"
        "## excluded\n- work/challenge/rerun/ | superseded | mechanical rerun copies\n\n"
        "## conflicts\n- none\n"
    )
    write(tmp_path, {
        "HANDOFF.md": handoff,
        "SYNTHESIS.md": "s",
        "01_paper.pdf": b"%PDF",
        "work/audit/trace.csv": "a,b\n1,2\n",
        "work/challenge/s1.log": "ok\n",
        "work/challenge/rerun/copy.log": "dup\n",
    })
    # Redirect stdout into work/audit/build_manifest.log (inside an input folder!):
    # the script must exclude its own redirected log so it is not hashed while empty.
    script = Path(__file__).resolve().parents[1] / "build_manifest.py"
    log_path = tmp_path / "work/audit/build_manifest.log"
    with open(log_path, "w", encoding="utf-8") as logf:
        proc = subprocess.run(
            [sys.executable, str(script), str(tmp_path / "HANDOFF.md")],
            stdout=logf, stderr=subprocess.PIPE, text=True,
        )
    assert proc.returncode == 0, proc.stderr
    man = json.loads((tmp_path / "HANDOFF.manifest.json").read_text())
    assert "work/challenge/s1.log" in man["inputs"]
    assert "work/challenge/rerun/copy.log" not in man["inputs"]
    assert "work/audit/trace.csv" in man["inputs"]
    assert "work/audit/build_manifest.log" not in man["inputs"]

    # Provisional claim rows must also block COMPLETE handoff
    write(tmp_path, {"analysis/claims/claim-ledger.csv": "claim,status\nc1,provisional\n"})
    rc2, out2 = run("build_manifest.py", tmp_path / "HANDOFF.md")
    assert rc2 == 1 and "provisional claim(s)" in out2, out2


FOLDER = {"SYNTHESIS.md": "s", "01_paper.pdf": b"%PDF", "review/claims-REPORT.md": "c",
          "work/logs/a.log": "a", "work/logs/old/b.log": "b", "work/logs/old/sub/c.log": "c",
          "work/logs/older.log": "kept", "review/old/claims-REPORT.md": "o", "review/old/notes.md": "n"}


def _folder_handoff(tmp_path, entry, inputs=("work/logs/",), primaries=("01_paper.pdf",)):
    write(tmp_path, {**FOLDER, "HANDOFF.md": "status: COMPLETE\n\n## inputs\n- SYNTHESIS.md\n"
                     "- review/claims-REPORT.md\n" + "".join(f"- {i}\n" for i in inputs)
                     + "\n## primaries\n" + "".join(f"- {p}\n" for p in primaries)
                     + f"\n## excluded\n- {entry}\n\n## conflicts\n- none\n"})
    return run("build_manifest.py", tmp_path / "HANDOFF.md")


@pytest.mark.parametrize("folder", ["work/logs/old/", "work/logs/old"])
def test_an_excluded_folder_excludes_everything_beneath_it(tmp_path, folder):
    rc, out = _folder_handoff(tmp_path, f"{folder} | superseded | rerun as work/logs/a.log")
    assert rc == 0, out
    man = json.loads((tmp_path / "HANDOFF.manifest.json").read_text())
    assert {p for p in man["inputs"] if p.startswith("work/")} == {"work/logs/a.log", "work/logs/older.log"}
    assert list(man["excluded"]) == [folder]


@pytest.mark.parametrize("entry,inputs,primaries,needle", [
    ("work/logs/gone/ | superseded | x", ("work/logs/",), ("01_paper.pdf",), "excluded path(s) not found"),
    ("work/logs/old/ | superseded | x", ("work/logs/old/b.log",), ("01_paper.pdf",), "both input and excluded"),
    ("work/logs/old | superseded | x", ("work/logs/old/",), ("01_paper.pdf",), "both input and excluded"),
    ("work/logs/old/ | superseded | x", ("work/logs/old/sub/",), ("01_paper.pdf",), "both input and excluded"),
    ("work/logs/old/ | superseded | x", (), ("01_paper.pdf", "work/logs/old"), "also declared excluded"),
])
def test_an_excluded_folder_must_exist_and_hold_no_declared_path(tmp_path, entry, inputs, primaries, needle):
    rc, out = _folder_handoff(tmp_path, entry, inputs, primaries)
    assert rc == 1 and needle in out, out


@pytest.mark.parametrize("tail,ok", [("superseded | rebuilt as review/claims-REPORT.md", True),
                                     ("superseded | rebuilt later", False),
                                     ("not-evidence | drafts", False)])
def test_a_report_in_an_excluded_folder_must_be_superseded(tmp_path, tail, ok):
    rc, out = _folder_handoff(tmp_path, f"review/old/ | {tail}")
    assert (rc == 0) == ok, out
    if not ok:
        assert "review/old/claims-REPORT.md" in out
