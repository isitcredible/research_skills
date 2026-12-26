#!/usr/bin/env python3
"""Few-cluster inference gate for a review run.

Why this exists. Models reach for the wild cluster bootstrap as *the* few-clusters answer,
and for `boottest`'s default (WCR-C: ordinary restricted residuals, CV1 t-statistic) as the
way to run it. That is the training default, and in a design with a handful of effective
clusters or shocks it is wrong: lead with the cluster jackknife (CV3), use the restricted
bootstrap only in MacKinnon-Nielsen-Webb's WCR-S form (boottest option `jk`), and settle a
shift-share design by randomization over the shocks. Prose rules did not stop the default,
so this script checks the run's files.

Checks (FAIL exits 1):
  F1  every Stata `boottest` call (including `ar`) uses the jackknifed, null-imposed DGP
      (`jk` / `jackknife` without `nonull`), or carries a comment tag `<variant>-robustness` naming the
      variant it actually runs — `WCR-C`, `WCR-V`, `WCR-B`, `WCU` (or `WCU-C`/`WCU-S` etc.), `WRE`, or
      `AR-boottest-robustness` (companion or robustness rows, never the sole cited result);
  F2  every R/Python wild-bootstrap call (fwildclusterboot / wildboottest) sets bootstrap_type
      "31" (WCR-S), or carries the robustness tag of its variant ("11" WCR-C, "13" WCR-V, "33" WCR-B);
  F3  report text never cites a bare "WCR", "wild bootstrap" or "wild cluster bootstrap" without its variant
      (WCR-S, WCR-C, WCR-V, WCR-B, WCU, WRE) in the same line. The paper's own words are not the review's
      citation: text inside double or curly quotation marks is skipped (in a CSV, within a cell; in a report,
      within a paragraph, list item or table row), and so are a report's block quotes (lines beginning `>`) and the
      `claim` and `strongest_defence` columns of claim-ledger.csv. Everything else is read, fenced code included;
  F4  a run with a shift-share report carries a "Placebo-shock rejection rates" section
      (rejection rates of every unit-level test the run cites, across reassigned shocks), and that section
      gives the randomization (permutation) p of the actual statistic; or, for a design defended on exogenous
      shares (where inference conditions on the shocks, so redrawing them is not the reference distribution),
      a line `Placebo-shock rejection rates: not applicable — shares margin`;
  F6  every Stata `vtf` call carries the tag `VtF-CR1-robustness`: vtf.ado takes only robust or cluster() (CR1/HC1)
      variance and has no jackknife input, so its output is a CR1 companion row, never the VtF result in a design with
      few or unequal clusters or shocks;
  F7  a run with an IV-diagnostics report carries a null-imposed jackknife/WCR-S Anderson–Rubin set (or
      randomization inference on the Anderson–Rubin statistic for randomized few-cluster IV), or a VtF set
      computed on jackknife/CV3 inputs (jackknife covariance of the reduced-form and first-stage coefficients,
      F-hat and r-hat from it), or a line `VtF-jackknife: not applicable — <reason>`.
  F8–F10 retired: fixed in Stata `boottest` 4.5.4/4.5.5 (2026-10-22/24), where `ar` imposes the null, `jk` matches
      MNW WCR-S at non-zero nulls and inverted CIs, and `boottest.ado` propagates non-zero `_rc` on refusal.
      Require `boottest` >= 4.5.4 (`which boottest`).
  F15 every Stata `jackknife …, cluster(…): reghdfe` (or `ivreghdfe`/`ppmlhdfe`) call is followed by an assertion
      that completed replications (`e(N_reps)`) equal the cluster count: `reghdfe`'s singleton dropping can silently
      discard leave-one-cluster replications while exiting with rc 0;
  F11 a Stata do-file that runs `honestdid` runs every `csdid` in it with an explicit universal base
      (`base_period(universal)` on csdid >= 2.0, or `long2` on csdid 1.8x — never bare `long` or
      `base_period(varying)`), and passes `pre()`/`post()` as positive positions in `e(b)` (skipping `Tm1` on
      csdid >= 2.0), never negative event times; an R file that runs HonestDiD on `did::att_gt` sets
      `base_period = "universal"`;
  F12 a run with a shift-share report carries a shock-level jackknife (a line naming the shock-level jackknife or
      CV3) or a line `Shock-level jackknife: not applicable — <reason>`;
  F13 a run with an IV-diagnostics report carries the Montiel Olea–Pflueger effective F (a line naming `effective F`,
      `F_eff`, `Montiel Olea`, `MOP`, or `weakivtest`), or a line `Effective-F: not applicable — <reason>`.
  F14 every R call to `fixest`'s uniform-kernel Conley estimator (`vcov_conley(...)`, `conley(...)`, or
      `vcov = "conley"` / `~conley` / `vcov_conley`) carries the comment tag `conley-uniform-robustness`,
      marking it as a diagnostic or a reproduction whose SE is not reported as a result. Reported Conley
      SEs come from `assets/conley_bartlett.R`: the uniform kernel is not PSD, and fixest's default
      `vcov_fix = TRUE` eigen-repairs the matrix, which rewrites the focal variance. A call that passes
      `vcov_fix` to an estimation function (`feols`, `feglm`, `fepois`, `femlm`, `fenegbin`, `feNmlm`,
      `feols.fit`, `feglm.fit`) fails even when tagged: fixest ignores it there and still repairs; it belongs
      in `vcov()`, `summary()`, `se()`, `coeftable()` or `vcov_conley()`. A tagged call without
      `vcov_fix = FALSE` is a WARN (its SE is the repaired one).
  A module that did not fire has no report (code-and-data/SKILL.md: its reason goes on its module-walk row), so
  F4, F7, F12 and F13 have nothing to read. Where a report exists all the same and carries a line
  `Status: NOT_APPLICABLE — <reason>`, as in older reviews, it owes none of the four; check_manifest.py fails
  such a report on a module the walk marks fired.
  F5  `inference-superseded.csv` (path,reason,replaced_by), if present, is well formed: every row names an
      existing path, a reason, and an existing replacement. Listed scripts are skipped by the script checks
      (F1, F2, F6, F11, F14, F15, WARN): they are historical runs whose numbers no report cites as primary inference
      (a replacement battery recomputes them). Report text (F3) is never exempt.
Skipped as the authors' deposited code or third-party code: pkg/ and pkg_*/ (the deposit,
copies of it run under a variant, patch folders), ado/ and ado_*/ (installed Stata packages),
04_replication_*; and a copy of the skills a job carries (_skill/) and bulk scratch (_bulk/).
Review-run bootstraps belong in work/scripts/.
WARN:
  - hand-written wild bootstraps in Python/R (Webb/Rademacher draws) that never mention the jackknife: confirm
    the DGP is WCR-S, or tag the file as robustness;
  - hand-written cluster-jackknife / CV3 loops that demean or partial out fixed effects once outside the loop
    instead of re-estimating them in each leave-out fit;
  - R `ur.df()` calls in cointegration / residual checks that do not call `urca:::.urcval` for MacKinnon
    response-surface critical values;
  - R `spatial_prewhiten()` calls without a non-NULL `fe` argument in a file that fits fixed effects;
  - tagged `fixest` uniform-kernel Conley calls (F14) that keep the eigen repair (no `vcov_fix = FALSE`).

Usage: python3 check_inference.py --root <job> [--list]
"""
import argparse, re, sys
from pathlib import Path

SKIP_DIRS = {"pkg", "ado", "lit", "downloads", "__pycache__", ".git", "dl", "_skill", "_bulk"}
SKIP_PREFIXES = ("pkg_", "ado_", "04_replication")
VTF_TAG = re.compile(r"VtF-CR1-robustness", re.I)
CONLEY_TAG = re.compile(r"conley-uniform-robustness", re.I)
VCOV_FIX_ARG = re.compile(r"^\s*vcov_fix\s*=")
VCOV_FIX_FALSE_ARG = re.compile(r"^\s*vcov_fix\s*=\s*(?:FALSE|F)\s*$")
# fixest estimation functions: they take `...` and ignore `vcov_fix` (with only a warning), so the
# eigen repair still runs; checked against fixest 0.14.2 on 2026-11-23.
FIXEST_ESTIMATORS = {"feols", "feglm", "fepois", "femlm", "fenegbin", "feNmlm", "feols.fit", "feglm.fit"}
ROBUST_TAG = re.compile(r"(WCU(-[BCSV])?|WCR-[BCV]|WRE)-robustness", re.I)
# F4's not-applicable line. The reason is fixed: only a design defended on the shares margin is exempt.
PLACEBO_NA = re.compile(
    r"Placebo-shock rejection rates[*_`]*[ \t]*:[ \t*_`]*not applicable[*_`]*[ \t]*[—–-]+[ \t*_`]*shares margin\b",
    re.I)
NA_STUB = re.compile(r"^[ \t>#*_`]*Status[*_`]*[ \t]*:[ \t*_`]*NOT_APPLICABLE[*_`]*[ \t]*[—–:-]+[ \t]*\w", re.M)
REPORT_GLOBS = ["SYNTHESIS.md", "ISSUES.md", "review/*.md", "review/**/*.md", "analysis/**/*.md", "analysis/**/*.csv"]


def skipped(parts):
    return any(x in SKIP_DIRS or x.startswith(SKIP_PREFIXES) for x in parts)


QUOTED_SPAN = re.compile(r'(?<![\w"])"(?=[^\s"])[^"]*(?<=\S)"(?!\w)|“[^”]*”')
PAPER_COLUMNS = ("claim", "strongest_defence")      # of claim-ledger.csv
LINE_BREAKS = "\n\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029"


def csv_cells(text):
    """[[(start, end, quoted), …], …]: the offsets of each cell's content, row by row, split as the csv
    module splits them; None when the text ends inside a quoted cell, since the cells are then unknown."""
    rows, row, i, n = [], [], 0, len(text)
    while i < n:
        if text[i] == '"':
            start = i = i + 1
            while True:
                i = text.find('"', i)
                if i == -1:
                    return None
                if text[i + 1:i + 2] != '"':
                    break
                i += 2
            row.append((start, i, True))
            i += 1
            while i < n and text[i] not in ",\r\n":      # stray text after the closing quote: read, never skipped
                i += 1
        else:
            start = i
            while i < n and text[i] not in ",\r\n":
                i += 1
            row.append((start, i, False))
        if i < n and text[i] == ",":
            i += 1
            if i == n or text[i] in "\r\n":
                row.append((i, i, False))
            else:
                continue
        rows.append(row)
        row = []
        while i < n and text[i] in "\r\n":
            i += 1
    if row:
        rows.append(row)
    return rows


def blank(chars, a, b):
    """Overwrite chars[a:b] with spaces, keeping the line breaks, so that line numbers hold."""
    for k in range(a, b):
        if chars[k] not in LINE_BREAKS:
            chars[k] = " "


REPORT_QUOTED_SPAN = re.compile(r'(?<![\w"])"(?=[^\s"])[^"]*(?<=\S)"(?!\w)|“[^“”]*”')
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})")
BLOCK_QUOTE = re.compile(r" {0,3}>")
# A line that starts a block of its own: a heading, a table row, a list item.
NEW_BLOCK = re.compile(r"\s*(?:#{1,6}\s|\||[-*+]\s|\d+[.)]\s)")


def report_own_words(text):
    """A Markdown report with quoted spans and block quotes blanked. A span is looked for within one paragraph,
    list item or table row, so that an unclosed mark cannot reach a quotation further down and hide what stands
    between; fenced code is never a quotation, whatever marks or prompts it holds."""
    out = list(text)
    pos, start, fence = 0, 0, None          # start: where the current paragraph began

    def close(end):
        for m in REPORT_QUOTED_SPAN.finditer(text[start:end]):
            blank(out, start + m.start(), start + m.end())

    for line in text.splitlines(keepends=True):
        end, fm = pos + len(line), FENCE.match(line)
        if fence:
            if fm and fm.group(1).startswith(fence) and not line[fm.end():].strip():
                fence = None
            start = end
        elif fm or BLOCK_QUOTE.match(line) or not line.strip():
            close(pos)
            if fm:
                fence = fm.group(1)
            elif line.strip():
                blank(out, pos, end)
            start = end
        elif NEW_BLOCK.match(line):
            close(pos)
            start = pos
        pos = end
    close(pos)
    return "".join(out)


def own_words(text, is_ledger):
    """(text without the ledger's columns of the paper's words, the same without quoted spans too), each with
    the skipped characters blanked, so that line numbers hold. Where the cells cannot be told apart (an
    unclosed quotation mark, a row with more or fewer cells than the header) nothing is skipped by column."""
    rows = csv_cells(text)
    if not rows:
        return text, text

    head = [text[a:b].strip().lstrip("\ufeff").lower() for a, b, _ in rows[0]]
    skip = [i for i, h in enumerate(head) if h in PAPER_COLUMNS] if is_ledger else []
    by_column, unquoted = list(text), list(text)
    for row in rows[1:]:
        if len(row) == len(head):
            for i in skip:
                blank(by_column, *row[i][:2])
                blank(unquoted, *row[i][:2])
        for a, b, quoted in row:
            cell = text[a:b].replace('""', '"\x02') if quoted else text[a:b]
            for m in QUOTED_SPAN.finditer(cell):
                blank(unquoted, a + m.start(), a + m.end())
    return "".join(by_column), "".join(unquoted)


def walk(root, suffixes):
    for p in root.rglob("*"):
        if p.suffix.lower() in suffixes and p.is_file():
            if skipped(p.relative_to(root).parts[:-1]):
                continue
            yield p


PREFIX = r"((cap(t|tu|tur|ture)?|qui(e|et|etl|etly)?|n(o|oi|ois|oisi|oisil|oisily)?)\s+)*"
JK_OPT = re.compile(r"\b(jk|jack|jackk|jackkn|jackkni|jackknif|jackknife)\b")
NONULL_OPT = re.compile(r"\bnonull\b", re.I)
AR_TAG = re.compile(r"AR-boottest-robustness", re.I)
STATA_EST_BOUNDARY = re.compile(
    PREFIX + r"(?:boottest|reg(?:ress)?|reghdfe|ivreghdfe|ivreg2|ivregress|"
    r"areg|xtreg|ppmlhdfe|logit|probit|glm|qreg|summclust|jackknife|jknife)\b"
)
JK_CLUSTER_OPT = re.compile(r"\bcl(?:u(?:s(?:t(?:e(?:r)?)?)?)?)?\s*\(")
JK_HDFE_CMD = re.compile(r":\s*" + PREFIX + r"(?:reghdfe|ivreghdfe|ppmlhdfe)\b")
N_REPS_ASSERT = re.compile(
    PREFIX + r"assert\b.*(?:\be\s*\(\s*N_reps\s*\)\s*==|==\s*e\s*\(\s*N_reps\s*\))"
)


def strip_stata_comments(line):
    s = re.sub(r"/\*.*?\*/", " ", line).strip()
    if s.startswith("*") or s.startswith("//"):
        return ""
    return re.sub(r"(^|\s)//.*$", "", s).strip()


def has_nreps_assert(after_lines):
    """True when `assert e(N_reps) == <clusters>` follows before the next estimation command."""
    for l in after_lines:
        s = strip_stata_comments(l)
        if not s:
            continue
        if STATA_EST_BOUNDARY.match(s):
            return False
        if N_REPS_ASSERT.match(s):
            return True
    return False


def strip_string_literals(code):
    """Blank single- and double-quoted string contents while preserving newlines."""
    out, i, n, quote = [], 0, len(code), None
    while i < n:
        ch = code[i]
        if quote:
            if ch == "\\" and i + 1 < n:
                out.append("  ")
                i += 2
                continue
            if ch == quote:
                quote = None
                out.append(ch)
            elif ch == "\n":
                out.append("\n")
            else:
                out.append(" ")
            i += 1
        elif ch in ("'", '"'):
            quote = ch
            out.append(ch)
            i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def extract_section(text, title_re):
    m = re.search(rf"^(#+)\s*{title_re}\b", text, re.M | re.I)
    if not m:
        return None
    lvl = len(m.group(1))
    rest = text[m.end():]
    end = re.search(rf"^#{{1,{lvl}}}\s", rest, re.M)
    return rest[:end.start()] if end else rest


def cmd_calls(text, cmd):
    """Yield (lineno, last line index, logical line) for Stata `cmd` calls, joining /// continuations,
    skipping comment lines."""
    lines = text.splitlines(); i = 0
    pat = re.compile(PREFIX + cmd + r"\b")
    while i < len(lines):
        raw = lines[i]; start = i
        while raw.rstrip().endswith("///") and i + 1 < len(lines):
            i += 1; raw = raw.rstrip()[:-3] + " " + lines[i]
        s = raw.strip()
        if not s.startswith("*") and not s.startswith("//") and pat.match(s):
            yield start + 1, i, raw
        i += 1


def stata_calls(text):
    """Yield (lineno, logical line) for boottest calls."""
    for ln, _, raw in cmd_calls(text, "boottest"):
        yield ln, raw


def vtf_calls(text):
    """Yield (lineno, logical line) for Stata vtf calls."""
    for ln, _, raw in cmd_calls(text, "vtf"):
        yield ln, raw


def raw_options(call):
    """The option list of a Stata call: comments removed, text after the first top-level comma."""
    s = re.sub(r"/\*.*?\*/", " ", call)
    s = re.sub(r"(^|\s)//.*$", " ", s)
    depth = 0
    for k, ch in enumerate(s):
        depth += ch in "([{"; depth -= ch in ")]}"
        if ch == "," and depth == 0:
            return s[k + 1:]
    return ""


def options(call):
    """The option list of a Stata call with parenthesised arguments blanked (so `cluster(jk)` is not `jk`)."""
    s = raw_options(call)
    prev = None
    while prev != s:
        prev, s = s, re.sub(r"\([^()]*\)", "()", s)
    return s


def strip_r_comments(text):
    """Strip R `#` comments outside single/double quotes while preserving line numbers."""
    out, i, n, quote = [], 0, len(text), None
    while i < n:
        ch = text[i]
        if quote:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                i += 1
                out.append(text[i])
            elif ch == quote:
                quote = None
            i += 1
        elif ch in ("'", '"'):
            quote = ch
            out.append(ch)
            i += 1
        elif ch == "#":
            while i < n and text[i] != "\n":
                i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def r_call_span(code, start):
    """(start, end) indices of the R call starting at `start`, through its closing paren."""
    k = code.find("(", start)
    if k == -1:
        return start, len(code)
    depth, quote, i, n = 0, None, k, len(code)
    while i < n:
        ch = code[i]
        if quote:
            if ch == "\\" and i + 1 < n:
                i += 1
            elif ch == quote:
                quote = None
        elif ch in ("'", '"'):
            quote = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return start, i + 1
        i += 1
    return start, n


def r_call_args(code, start):
    """Text of the R call whose name starts at `start`, through its balanced closing paren."""
    s, e = r_call_span(code, start)
    return code[s:e]


def enclosing_r_call_span(code, pos):
    """(name, start, end) of the innermost enclosing named R call containing `pos`, or None."""
    stack, quote, i = [], None, 0
    while i < pos:
        ch = code[i]
        if quote:
            if ch == "\\" and i + 1 < pos:
                i += 1
            elif ch == quote:
                quote = None
        elif ch in ("'", '"'):
            quote = ch
        elif ch == "(":
            j = i - 1
            while j >= 0 and code[j].isspace():
                j -= 1
            name_end = j + 1
            while j >= 0 and (code[j].isalnum() or code[j] in "_.:"):
                j -= 1
            name_start = j + 1
            stack.append((code[name_start:name_end], name_start))
        elif ch == ")" and stack:
            stack.pop()
        i += 1
    for name, name_start in reversed(stack):
        if name:
            s, e = r_call_span(code, name_start)
            return name, s, e
    return None


def split_top_args(call_text):
    """Top-level comma-separated argument strings inside an R function call."""
    k = call_text.find("(")
    if k == -1:
        return []
    inner = call_text[k + 1:-1] if call_text.endswith(")") else call_text[k + 1:]
    args, cur, depth, quote, i, n = [], [], 0, None, 0, len(inner)
    while i < n:
        ch = inner[i]
        cur.append(ch)
        if quote:
            if ch == "\\" and i + 1 < n:
                i += 1
                cur.append(inner[i])
            elif ch == quote:
                quote = None
        elif ch in ("'", '"'):
            quote = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth = max(0, depth - 1)
        elif ch == "," and depth == 0:
            cur.pop()
            args.append("".join(cur))
            cur = []
        i += 1
    tail = "".join(cur)
    if tail.strip() or args:
        args.append(tail)
    return args


def has_nonnull_fe_arg(call_text):
    """True when spatial_prewhiten() receives a non-NULL `fe` argument (named or 6th positional)."""
    args = split_top_args(call_text)
    for idx, arg in enumerate(args):
        if re.match(r"^\s*fe\s*=", arg):
            rhs = arg.split("=", 1)[1].strip()
            return bool(rhs and rhs != "NULL")
        if idx == 5 and "=" not in arg:
            rhs = arg.strip()
            return bool(rhs and rhs != "NULL")
    return False


_VJK_NA = re.compile(r"[*_`]*(?:VtF|AR|Anderson.?Rubin)[- ]*jackknife[*_`]*:\s*not applicable", re.I)
_VJK = re.compile(
    r"VtF.*(jackknif|CV3)|(jackknif|CV3).*VtF|"
    r"boottest[^\n]*(?:\bar\b[^\n]*\bjk\b|\bjk\b[^\n]*\bar\b)|"
    r"(?:jackknif|CV3|WCR-S|delete-one-shock|delete-one-cluster|randomi[sz]ation\s+inference|permutation|\bRI\b).*(?:Anderson.?Rubin|\bAR\b(?!\s*\(\s*[0-9pq]\b))|"
    r"(?:Anderson.?Rubin|\bAR\b(?!\s*\(\s*[0-9pq]\b)).*(?:jackknif|CV3|WCR-S|delete-one-shock|delete-one-cluster|randomi[sz]ation\s+inference|permutation|\bRI\b)",
    re.I,
)
_VJK_NEG = re.compile(
    r"\b(?:was|were|is|are)\s+(?:not(?:\s+yet)?|never)\s+(?:computed|run|estimated|calculated|constructed|reported|available|feasible|possible|performed|produced|obtained|inverted)\b|"
    r"\b(?:wasn't|weren't|isn't|aren't)\s+(?:computed|run|estimated|calculated|constructed|reported|available|feasible|possible|performed|produced|obtained|inverted)\b|"
    r"\b(?:has|have|had)\s+(?:not|never)\s+been\s+(?:computed|run|estimated|calculated|constructed|reported|performed|produced|obtained|inverted)\b|"
    r"\b(?:hasn't|haven't|hadn't)\s+been\s+(?:computed|run|estimated|calculated|constructed|reported|performed|produced|obtained|inverted)\b|"
    r"\b(?:not\s+(?:yet\s+)?(?:computed|run|estimated|calculated|constructed|reported|available|feasible|possible|performed|produced|obtained|inverted)|"
    r"never\s+(?:computed|run|estimated|calculated|constructed|reported|performed|produced|obtained|inverted)|uncomputed|unavailable|infeasible)\b|"
    r"\b(?:was|were|is|are|been)\s+(?:missing|omitted|skipped|blocked|absent)\b|"
    r":\s*(?:missing|omitted|skipped|blocked|none|n/?a|unavailable|infeasible|uncomputed)\b|"
    r":\s*[—–-]+\s*$|"
    r"\b(?:could\s+not|cannot|can't|couldn't|unable\s+to|failed\s+to|did\s+not|didn't|does\s+not|doesn't|do\s+not|don't|refused\s+to)\s+(?:be\s+)?"
    r"(?:computed?|run|estimated?|calculated?|construct(?:ed)?|obtain(?:ed)?|produced?|reported?|perform(?:ed)?|invert(?:ed)?)\b|"
    r"\b(?:no|without(?:\s+(?:a|an|any))?|lacks?|lacking)\s+(?:(?:null[- ]imposed|jackknife|CV3|WCR-S|delete-one-shock|delete-one-cluster|randomi[sz]ation|permutation|valid|robust)\s+){0,3}(?:VtF|AR|Anderson.?Rubin)\b|"
    r"\b(?:omit(?:s|ted|ting)?|skip(?:s|ped|ping)?)\s+(?:the\s+)?(?:(?:null[- ]imposed|jackknife|CV3|WCR-S|delete-one-shock|delete-one-cluster)\s+){0,3}(?:VtF|AR|Anderson.?Rubin)\b",
    re.I,
)
_F7_ABBREV = re.compile(
    r"\b(?:e\.g|i\.e|vs|al|eq|eqs|fig|figs|tab|sec|col|cols|no|pp|p|dr|mr|mrs|ms|st|app|supp|cf|ref|approx|est)\.$",
    re.I,
)
_F7_SENT_END = re.compile(r"[.!?]\s+(?=[A-Z`\"*_(\[])")
_F7_MD_SEP = re.compile(r"^\s*\|?(?:\s*:?-{2,}:?\s*\|)+\s*:?-{2,}:?\s*\|?\s*$")
_F7_CELL_NEG = re.compile(
    r"^\s*(?:not\s+(?:yet\s+)?(?:computed|run|estimated|calculated|constructed|reported|available|feasible|possible|performed|produced|obtained|inverted)|"
    r"never\s+(?:computed|run|estimated|calculated|constructed|reported|performed|produced|obtained|inverted)|"
    r"uncomputed|unavailable|infeasible|missing|omitted|skipped|blocked|none|n/?a|[—–-]+)?\s*$",
    re.I,
)
_F7_RESULT_TOKEN = re.compile(
    r"[\[(]\s*[-−–]?(?:\d*\.?\d+|∞|inf(?:inity)?)\s*,\s*[-−–]?(?:\d*\.?\d+|∞|inf(?:inity)?)\s*[\])]|"
    r"\b(?:unbounded|empty(?:\s+set)?|entire\s+real\s+line)\b|"
    r"\bp(?:-value)?\s*[=<>≤≥]\s*[0-9.]",
    re.I,
)
_F7_OTHER_STAT = re.compile(r"\b(?:VtF|AR|Anderson.?Rubin|effective\s+F|F[_~]?eff|MOP)\b", re.I)


def _f7_clauses(text):
    """Split a line into clauses on semicolons and sentence breaks (skipping common abbreviations)."""
    out = []
    for part in text.split(";"):
        start = 0
        for m in _F7_SENT_END.finditer(part):
            if part[m.start()] == "." and _F7_ABBREV.search(part[start:m.start() + 1]):
                continue
            seg = part[start:m.start() + 1].strip()
            if seg:
                out.append(seg)
            start = m.end()
        tail = part[start:].strip()
        if tail:
            out.append(tail)
    return out


def _f7_clause_ok(text):
    return any(_VJK_NA.search(c) or (_VJK.search(c) and not _VJK_NEG.search(c)) for c in _f7_clauses(text))


def _f7_following_cells_ok(cells, start_idx):
    """Verify value cells after a table cell naming an F7 check without an inline result."""
    saw_value = False
    for nxt in cells[start_idx:]:
        if _F7_OTHER_STAT.search(nxt):
            return saw_value
        if _F7_CELL_NEG.match(nxt) or _VJK_NEG.search(nxt):
            return False
        if _F7_RESULT_TOKEN.search(nxt):
            return True
        saw_value = True
    return saw_value


def f7_report_ok(txt):
    """True when an IV-diagnostics report carries a non-negated jackknife/WCR-S AR or jackknife VtF result
    (or an explicit `not applicable` waiver), evaluated per clause and per Markdown table cell/column."""
    lines = txt.splitlines()
    headers = None
    for idx, line in enumerate(lines):
        if _VJK_NA.search(line):
            return True
        if line.lstrip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if _F7_MD_SEP.match(line):
                continue
            if idx + 1 < len(lines) and _F7_MD_SEP.match(lines[idx + 1]):
                headers = cells
                continue
            if headers:
                for h, val in zip(headers, cells):
                    if _VJK.search(h) and not _VJK_NEG.search(h) and not _F7_CELL_NEG.match(val) and not _VJK_NEG.search(val):
                        return True
            for i, cell in enumerate(cells):
                if _f7_clause_ok(cell):
                    if _F7_RESULT_TOKEN.search(cell) or _f7_following_cells_ok(cells, i + 1):
                        return True
                elif i + 1 < len(cells) and not _VJK_NEG.search(cell) and not _VJK_NEG.search(cells[i + 1]):
                    pair = f"{cell} {cells[i + 1]}"
                    if _VJK.search(pair) and not _VJK_NEG.search(pair):
                        if _f7_following_cells_ok(cells, i + 2):
                            return True
        else:
            headers = None
            if _f7_clause_ok(line):
                return True
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args(); root = Path(a.root).resolve()
    fails, warns = [], []
    superseded = []
    sup = root / "inference-superseded.csv"
    if sup.exists():
        import csv
        for i, r in enumerate(csv.DictReader(sup.open()), 2):
            path, reason, rep = (r.get("path") or "").strip(), (r.get("reason") or "").strip(), (r.get("replaced_by") or "").strip()
            if not path or not reason or not rep or not (root / path).exists() or not (root / rep).exists():
                fails.append(f"F5 inference-superseded.csv:{i}: needs an existing path, a reason and an existing replaced_by ({path!r})")
            else:
                superseded.append(path.rstrip("/"))
    def is_sup(p):
        rel = str(p.relative_to(root))
        return any(rel == s_ or rel.startswith(s_ + "/") for s_ in superseded)

    for p in walk(root, {".do"}):
        if is_sup(p):
            continue
        text = p.read_text(errors="ignore"); lines = text.splitlines(); rel = p.relative_to(root)
        for ln, _, call in cmd_calls(text, "boottest"):
            o = options(call)
            if ROBUST_TAG.search(call) or AR_TAG.search(call):
                continue
            if NONULL_OPT.search(o):
                fails.append(f"F1 {rel}:{ln}: boottest with `nonull` (unrestricted WCU) without robustness tag: {call.strip()[:120]}")
            elif not JK_OPT.search(o):
                fails.append(f"F1 {rel}:{ln}: boottest without `jk` (WCR-C default): {call.strip()[:120]}")

        for ln, last, call in cmd_calls(text, "(?:jackknife|jknife)"):
            stripped = strip_stata_comments(call)
            if ":" in stripped:
                head_jk, _ = stripped.split(":", 1)
                if JK_CLUSTER_OPT.search(head_jk) and JK_HDFE_CMD.search(stripped):
                    if not has_nreps_assert(lines[last + 1: last + 13]):
                        fails.append(
                            f"F15 {rel}:{ln}: jackknife, cluster(): reghdfe/ivreghdfe/ppmlhdfe without "
                            f"`assert e(N_reps) == <clusters>` (singleton drops silently omit leave-out replications): "
                            f"{call.strip()[:120]}"
                        )

        for ln, call in vtf_calls(text):
            if not VTF_TAG.search(call):
                fails.append(f"F6 {rel}:{ln}: vtf (CR1/HC1 variance only) without `VtF-CR1-robustness`: {call.strip()[:120]}")

        hd = list(cmd_calls(text, "honestdid"))
        if hd:
            for ln, _, call in cmd_calls(text, "csdid"):
                has_univ = bool(re.search(r"\blong2\b", options(call))) or bool(
                    re.search(r"\bbase_period\s*\(\s*universal\s*\)", raw_options(call), re.I)
                )
                if not has_univ:
                    fails.append(f"F11 {rel}:{ln}: csdid without `base_period(universal)` (or `long2`) in a file that runs honestdid: {call.strip()[:120]}")
            for ln, _, call in hd:
                if re.search(r"\b(pre|post)\s*\(\s*-", call):
                    fails.append(f"F11 {rel}:{ln}: honestdid pre()/post() given as event times; they are positions in e(b): {call.strip()[:120]}")

        if re.search(r"\b(cv3|cluster[._ -]?jackknif|leave[._ -]?one[._ -]?cluster)", text, re.I):
            do_code = "\n".join(strip_stata_comments(l) for l in lines)
            for lp in re.finditer(r"^\s*(foreach|forvalues)\b", do_code, re.M):
                if re.search(r"\b(reghdfe|areg)\b.*\bresid", do_code[:lp.start()], re.I) \
                        and not re.search(r"\b(reghdfe|areg|xtreg)\b|\bi\.", do_code[lp.start():], re.I):
                    warns.append(f"WARN {rel}: hand-written CV3/jackknife loop partials or demeans before `{lp.group(1)}` without re-estimating fixed effects inside the loop")
                    break

    for p in walk(root, {".r", ".py"}):
        if is_sup(p):
            continue
        t = p.read_text(errors="ignore"); rel = p.relative_to(root)
        code = "\n".join(l if not l.lstrip().startswith("#") else "" for l in t.splitlines())
        code = re.sub(r'(\'\'\'|""")(.|\n)*?\1', lambda m_: "\n" * m_.group(0).count("\n"), code)
        for m in re.finditer(r"(fwildclusterboot::)?\bboottest\s*\(|wildboottest\s*\(", code):
            seg = code[m.start(): m.start() + 600]
            line = code[: m.start()].count("\n") + 1
            if ROBUST_TAG.search(seg):
                continue
            if not re.search(r"bootstrap_type\s*=\s*['\"]31['\"]", seg):
                fails.append(f"F2 {rel}:{line}: wild bootstrap without bootstrap_type '31' (WCR-S)")
        if re.search(r"\b(HonestDiD|createSensitivityResults(_relativeMagnitudes)?|honest_did)\b", code):
            for m in re.finditer(r"(did::)?\batt_gt\s*\(", code):
                seg = r_call_args(code, m.start())
                line = code[: m.start()].count("\n") + 1
                if not re.search(r"base_period\s*=\s*['\"]universal['\"]", seg):
                    fails.append(f"F11 {rel}:{line}: att_gt without base_period = 'universal' in a file that runs HonestDiD")
        code_clean = strip_string_literals(code)
        if re.search(r"\b(webb|rademacher)\b", t, re.I) and re.search(r"wild|bootstrap", t, re.I) \
                and re.search(r"\b(?:rng|random|choice|sample|runif|rbinom|randint|dqrng|dqsample|product|wild|boot|bootstrap|rademacher|webb)\b", code_clean, re.I) \
                and not re.search(r"jackknif|WCR-S|wcr_s|bootstrap_type", t, re.I) and not ROBUST_TAG.search(t):
            warns.append(f"WARN {rel}: hand-written wild bootstrap with no jackknifed DGP; confirm WCR-S or tag as robustness")
        if re.search(r"\bur\.df\s*\(", code) and re.search(r"cointegrat|engle[._ -]?granger", t, re.I) \
                and not re.search(r"\.urcval\b", code):
            warns.append(f"WARN {rel}: ur.df() in a cointegration file without urca:::.urcval() (ur.df prints raw unit-root critical values, not MacKinnon cointegration response surfaces)")
        if re.search(r"\b(cv3|cluster[._ -]?jackknif|leave[._ -]?one[._ -]?cluster)", t, re.I):
            defines_resid = bool(re.search(r"^\s*def\s+resid\s*\(", code_clean, re.M))
            pre_pat = (r"demean|within_transform|feols|reghdfe"
                       if (p.suffix.lower() == ".py" and defines_resid)
                       else r"demean|within_transform|(?<!def\s)\bresid\(|feols|reghdfe")
            for lp in re.finditer(r"^[ \t]*for\b", code_clean, re.M):
                indent = len(lp.group(0)) - len(lp.group(0).lstrip())
                pre_lines = code_clean[:lp.start()].splitlines()
                scope_pre = []
                for pl in reversed(pre_lines[-20:]):
                    if re.match(r"^\s*def\s+", pl):
                        break
                    scope_pre.append(pl)
                pre_block = "\n".join(reversed(scope_pre))
                if not re.search(pre_pat, pre_block, re.I):
                    continue
                post_lines = code_clean[lp.start():].splitlines()
                loop_lines = [post_lines[0]]
                for pl in post_lines[1:]:
                    if pl.strip() and (len(pl) - len(pl.lstrip())) <= indent and not pl.lstrip().startswith(("}", ")")):
                        break
                    loop_lines.append(pl)
                loop_body = "\n".join(loop_lines)
                if not re.search(r"feols|plm|lfe::felm|Absorb|C\(|factor\(|lstsq", loop_body):
                    warns.append(f"WARN {rel}: hand-written CV3/jackknife loop partials or demeans before `for` without re-estimating fixed effects inside the loop")
                    break
        if p.suffix.lower() == ".r":
            r_code = strip_r_comments(t)
            raw_lines = t.splitlines()
            checked_conley_spans = []
            def check_conley_call(span_start, span_end, call_pos, owner):
                for s0, e0 in checked_conley_spans:
                    if s0 <= call_pos < e0:
                        return
                checked_conley_spans.append((span_start, span_end))
                call_text = r_code[span_start:span_end]
                s_ln = r_code[:span_start].count("\n") + 1
                e_ln = r_code[:span_end].count("\n") + 1
                tag_window = "\n".join(raw_lines[s_ln - 1:e_ln])
                ln = r_code[:call_pos].count("\n") + 1
                own = (owner or "").split("::")[-1]
                top = split_top_args(call_text)
                if own in FIXEST_ESTIMATORS and any(VCOV_FIX_ARG.match(a) for a in top):
                    fails.append(f"F14 {rel}:{ln}: `vcov_fix` passed to {own}(), which ignores it, so fixest still "
                                 "eigen-repairs; pass `vcov_fix = FALSE` to vcov(), summary(), se(), coeftable() or vcov_conley()")
                elif not CONLEY_TAG.search(tag_window):
                    fails.append(f"F14 {rel}:{ln}: untagged fixest uniform-kernel Conley; report Conley SEs from "
                                 "assets/conley_bartlett.R, or tag `conley-uniform-robustness` if this call is a diagnostic "
                                 "or a reproduction whose SE is not reported as a result")
                elif not any(VCOV_FIX_FALSE_ARG.match(a) for a in top):
                    warns.append(f"WARN {rel}:{ln}: tagged fixest uniform-kernel Conley keeps the eigen repair "
                                 "(no `vcov_fix = FALSE`): its SE is the repaired one and is never a reported result")
            for m in re.finditer(r"(?:fixest::)?\bvcov_conley\s*\(", r_code):
                s, e = r_call_span(r_code, m.start())
                check_conley_call(s, e, m.start(), "vcov_conley")
            for m in re.finditer(r"(?:fixest::)?\bconley\s*\(", r_code):
                s, e = r_call_span(r_code, m.start())
                owner = "conley"
                enc = enclosing_r_call_span(r_code, m.start())
                if enc and enc[0].split("::")[-1] not in ("list", "c"):
                    s, e = enc[1], enc[2]
                    owner = enc[0]
                check_conley_call(s, e, m.start(), owner)
            for m in re.finditer(r"\bvcov\s*=\s*(?:['\"]conley['\"]|~\s*conley\b|(?:fixest::)?vcov_conley\b(?!\s*\())", r_code):
                enc = enclosing_r_call_span(r_code, m.start())
                owner = ""
                if enc:
                    s, e = enc[1], enc[2]
                    owner = enc[0]
                else:
                    s = r_code.rfind("\n", 0, m.start()) + 1
                    nxt = r_code.find("\n", m.end())
                    e = len(r_code) if nxt == -1 else nxt
                check_conley_call(s, e, m.start(), owner)
            has_fe = bool(re.search(r"\bfixef\s*(?:\(|=)", r_code)) or any(
                re.search(r"(?<!\|)\|(?!\|)", r_call_args(r_code, m.start()))
                for m in re.finditer(r"(?:fixest::)?\bfeols\s*\(", r_code)
            )
            if has_fe:
                for m in re.finditer(r"\bspatial_prewhiten\s*\(", r_code):
                    args = r_call_args(r_code, m.start())
                    if not has_nonnull_fe_arg(args):
                        ln = r_code[:m.start()].count("\n") + 1
                        warns.append(f"WARN {rel}:{ln}: spatial_prewhiten() called without `fe` in a file that fits fixed effects")

    excluded = set()                              # HANDOFF.md `## excluded` entries are not evidence: not scanned
    hp = root / "HANDOFF.md"
    if hp.exists():
        sec = re.search(r"^## excluded[ \t]*$(.*?)(?=^## |\Z)", hp.read_text(errors="ignore"), re.M | re.S)
        if sec:
            for line in sec.group(1).splitlines():
                m_ = re.match(r"^\s*-\s*`?([^|`]+?)`?\s*\|", line)
                if m_:
                    excluded.add(m_.group(1).strip())

    def is_excluded(p):                           # an entry may name a folder: everything beneath it
        rel = p.relative_to(root).as_posix()
        return any(rel == e.rstrip("/") or rel.startswith(e.rstrip("/") + "/") for e in excluded)

    bare_wcr = re.compile(r"\bWCR\b(?![-‑–]\s?[BCSV]\b)", re.I)
    bare_phrase = re.compile(r"wild(?:\s+cluster)?\s+bootstrap", re.I)
    variant = re.compile(r"\b(WCR[-‑–][BCSV]|WCU([-‑–][BCSV])?|WRE)\b", re.I)
    seen = set()
    for g in REPORT_GLOBS:
        for p in root.glob(g):
            if p in seen or not p.is_file() or skipped(p.relative_to(root).parts[:-1]) \
                    or is_excluded(p):
                continue
            seen.add(p)
            rel_s = str(p.relative_to(root))
            in_plain_prose = (rel_s == "ISSUES.md")
            text = own = p.read_text(errors="ignore")
            if p.suffix.lower() == ".csv":
                text, own = own_words(text, p.name == "claim-ledger.csv")
            else:
                own = report_own_words(text)
            for i, (line, own_line) in enumerate(zip(text.splitlines(), own.splitlines()), 1):
                if rel_s == "SYNTHESIS.md" and line.startswith("## "):
                    in_plain_prose = bool(re.match(r"^##\s+What the paper establishes\b", line, re.I))
                hit = bare_wcr.search(own_line) or (not in_plain_prose and bare_phrase.search(own_line))
                if hit and not variant.search(line):
                    fails.append(f"F3 {rel_s}:{i}: wild bootstrap cited without its variant")

    def stub(p):
        return bool(NA_STUB.search(p.read_text(errors="ignore")))
    ss = [p for p in (list(root.glob("analysis/code-and-data/shift-share*REPORT.md")) + list(root.glob("review/*shift-share*.md")))
          if not is_excluded(p) and not stub(p)]
    sjk = re.compile(r"shock[- ]level\s+jackknif|delete-one-shock|jackknif.*shock|shock.*jackknif|CV3.*shock|shock.*CV3|Shock-level jackknife:\s*not applicable", re.I)
    for p in ss:
        rel = str(p.relative_to(root))
        txt = p.read_text(errors="ignore")
        sec = extract_section(txt, r"Placebo-shock rejection rates")
        if any(PLACEBO_NA.search(l) for l in txt.splitlines()):
            pass
        elif sec is None:
            fails.append("F4 shift-share report present but no 'Placebo-shock rejection rates' section "
                         "(or, for a design defended on the shares, the line "
                         f"'Placebo-shock rejection rates: not applicable — shares margin'): {rel}")
        elif not re.search(r"randomi[sz]ation|permutation|\bRI\b", sec, re.I):
            fails.append(f"F4 shift-share 'Placebo-shock rejection rates' section without randomization/permutation p of the actual statistic: {rel}")
        if not any(sjk.search(l) for l in txt.splitlines()):
            fails.append(f"F12 shift-share report without a shock-level jackknife (CV3): {rel}")

    ivr_cands = list(root.glob("analysis/code-and-data/iv-diagnostics*REPORT.md")) + list(root.glob("analysis/code-and-data/iv-REPORT.md")) + list(root.glob("review/*iv-diagnostics*.md"))
    ivr = []
    for p in ivr_cands:
        if p not in ivr and not is_excluded(p) and not stub(p):
            ivr.append(p)
    eff = re.compile(r"(?:(?i:effective\s+F|F[_~]?eff\b|Montiel\s+Olea|Olea.{0,20}Pflueger|weakivtest|Effective-F:\s*not applicable)|\bMOP\b)")
    for p in ivr:
        rel = str(p.relative_to(root))
        txt = p.read_text(errors="ignore")
        if not f7_report_ok(txt):
            fails.append(f"F7 IV-diagnostics report without a jackknife/WCR-S Anderson-Rubin or jackknife VtF set: {rel}")
        if not any(eff.search(l) for l in txt.splitlines()):
            fails.append(f"F13 IV-diagnostics report without Montiel Olea-Pflueger effective F: {rel}")

    by = {}
    for f in fails:
        k = f.split()[0]; by[k] = by.get(k, 0) + 1
    for f in (fails if a.list else fails[:40]): print(f)
    if len(fails) > 40 and not a.list: print(f"... {len(fails) - 40} more (use --list)")
    for w in warns: print(w)
    print(f"check_inference: {len(fails)} FAIL ({', '.join(f'{k} {v}' for k, v in sorted(by.items(), key=lambda kv: (int(kv[0][1:]), kv[0]))) or 'none'}), {len(warns)} WARN")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
