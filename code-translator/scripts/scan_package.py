#!/usr/bin/env python3
"""scan_package.py — intake inventory for a replication package.

Walks a package directory, lists every Stata command called in .do/.ado
files (normalized past prefixes and aliases) with its support class, and
every MATLAB .m call against the known shim/gap list. This is the first
step of a translation run: what does the package actually need?

Classes: OPEN (a port or a plain idiom exists), PARTIAL, GAP (port first),
LOCAL (a program the package defines itself: translate its body), UNKNOWN
(look it up). `#delimit ;` statements and Mata blocks are parsed as Stata
does, and a vendored .ado of a ported command is listed, not scanned.

Usage: python3 scan_package.py <package-dir> [--by-file]
"""
import os, re, sys, json
from collections import Counter, defaultdict

# ---- support classes (keep in sync with ../references/COMMANDS.md) ----
OPEN = {
    'regress', 'areg', 'xtreg', 'reghdfe', 'ivreg2', 'ivreghdfe',
    'ivregress', 'ivreg28', 'xtivreg', 'xtivreg2', 'sureg', 'suest',
    'logit', 'probit', 'ologit', 'oprobit', 'oglm', 'xtlogit', 'xtpoisson',
    'ivprobit', 'biprobit', 'tobit', 'heckman', 'cnsreg', 'prais',
    'clogit', 'poisson', 'nbreg', 'glm', 'ivpoisson', 'ppmlhdfe',
    'qreg', 'qreg2', 'newey', 'margins', 'stset', 'stcox', 'cgmreg',
    'xtscc', 'xtabond2', 'gmm', 'mixed', 'xtmixed', 'ml', 'nl',
    'felsdvreg', 'reg2hdfespatial', 'reg2hdfe', 'mmoulton', 'var', 'dfuller',
    'binscatter', 'binscatter2', 'x_ols', 'x_ols2', 'x_gmm', 'x_gmm2',
    'ols_spatial_hac', 'acreg', 'moransi', 'spatwmat', 'spatgsa',
    'spgrid', 'spkde', 'weakiv', 'rivtest', 'condivreg', 'plausexog',
    'psacalc', 'mypsacalc', 'ssaggregate', 'bartik_weight', 'reg_ss',
    'ivreg_ss', 'ebalance', 'nnmatch', 'teffects', 'cem', 'psmatch2',
    'did_imputation', 'eventstudyinteract', 'csdid', 'csdid2',
    'did_multiplegt', 'did_multiplegt_dyn',
    'ineqdeco', 'sgini', 'shapley2', 'bfmcorr', 'swindex', 'icw_index',
    'synth', 'synth_runner', 'rangestat', 'reclink', 'nysiis',
    'lassoshooting', 'rlasso', 'pdslasso', 'ivlasso',
    'boottest', 'ritest', 'rwolf', 'rwolf2', 'wyoung', 'bootstrap',
    'bsample', 'simulate', 'mi', 'xi',
    'merge', 'joinby', 'collapse', 'gcollapse', 'egen', 'gegen', 'sort',
    'winsor2', 'generate', 'replace', 'append', 'reshape', 'preserve',
    'restore', 'keep', 'drop', 'rename', 'summarize', 'tabulate',
    'bysort', 'order', 'gsort', 'duplicates', 'expand', 'fillin', 'tsfill',
    'destring', 'tostring', 'recode', 'xtile', 'pctile', 'tssmooth', 'pca',
    'center', 'assert', 'count',
    'import', 'export', 'use', 'save', 'insheet', 'outsheet', 'esttab',
    'estout', 'outreg2', 'foreach', 'forvalues', 'while', 'if', 'else',
    'local', 'global', 'scalar', 'matrix', 'display', 'set', 'version',
    'clear', 'capture', 'quietly', 'noisily', 'do', 'run', 'include',
    'exit', 'log', 'cd', 'describe', 'codebook', 'list', 'correlate',
    'test', 'testparm', 'lincom', 'nlcom', 'predict', 'predictnl',
    'estimates', 'tempfile', 'tempvar', 'egenmore', 'ranktest',
    # programming / package plumbing — translate as idioms, not commands
    'label', 'estpost', 'ssc', 'which', 'unab', 'char', 'gettoken',
    'macro', 'confirm', 'encode', 'decode', 'levelsof', 'file',
    'fvexpand', 'mark', 'marksample', 'tokenize', 'syntax', 'mata',
    'estadd', 'eststo', 'estpost', 'recast', 'format', 'notes',
    'erase', 'bcskew0', 'error',
    # core settings and file-system plumbing: declare/sort, or ordinary file operations in R/Python
    'tsset', 'xtset', 'mkdir', 'rmdir', 'shell', 'copy', 'ds', 'insobs', 'continue', 'frame',
    'tempname', 'xpose', 'pause', 'sleep', 'timer', 'more', 'saveold', 'pwcorr', 'ttest', 'ksmirnov',
    'svmat', 'split', 'xtsum', 'cumul', 'lpoly', 'lowess', 'kdensity', 'histogram', 'coefplot',
    'translate', 'outfile', 'infile', 'type', 'fvset', 'tsappend', 'clonevar', 'separate',
    'outreg', 'mmerge',   # output writer (skip); `merge` with old syntax (translate as a merge)
    'spmap', 'mdensity', 'eret2',   # maps and density graphs (skip); eret2 adds a scalar to e()
    # old-style loop `for @ in any a b c : cmd @` — run cmd once per element
    'for',
}
PARTIAL = {
    'xttest0': 'tests after xt models — manual counterparts',
    'hausman': 'manual Hausman comparison',
}
GAP = {
    'gsem', 'postbfm', 'spmat', 'xgmlt',
}
# MATLAB
M_SHIM = {'optimoptions', 'readtable', 'writetable', 'readmatrix',
          'writematrix', 'xlsread', 'xlswrite', 'array2table', 'table',
          'detectImportOptions', 'fitdist', 'fplot',
          'RandStream', 'sobolset', 'createOptimProblem', 'GlobalSearch',
          'smoothdata'}
M_GAP = set()

ALIASES = {'reg': 'regress', 'gen': 'generate', 'repl': 'replace',
           'su': 'summarize', 'sum': 'summarize', 'ta': 'tabulate',
           'tab': 'tabulate', 'des': 'describe', 'd': 'describe',
           'l': 'list', 'li': 'list', 'pr': 'probit', 'ivreg': 'ivregress',
           'est': 'estimates', 'mat': 'matrix', 'sca': 'scalar',
           'loc': 'local', 'glo': 'global', 'di': 'display',
           'qui': 'quietly', 'noi': 'noisily', 'cap': 'capture',
           'ren': 'rename', 'gr': 'graph', 'hist': 'histogram',
           'g': 'generate', 'ge': 'generate', 'gene': 'generate', 'disp': 'display', 'dis': 'display',
           'forv': 'forvalues', 'forval': 'forvalues', 'forvalu': 'forvalues', 'foreac': 'foreach',
           'lab': 'label', 'la': 'label', 'desc': 'describe', 'cou': 'count', 'u': 'use', 'sa': 'save',
           'cl': 'clear', 'cor': 'correlate', 'corr': 'correlate', 'rm': 'erase', 'tw': 'twoway',
           'summ': 'summarize', 'summa': 'summarize', 'tabul': 'tabulate', 'estim': 'estimates',
           'n': 'noisily', 'nois': 'noisily', 'quiet': 'quietly', 'capt': 'capture', 'captu': 'capture',
           'regr': 'regress', 'regre': 'regress', 'regres': 'regress', 'prog': 'program',
           'keep': 'keep', 'mer': 'merge', 'app': 'append', 'appe': 'append'}
PREFIXES = {'quietly', 'qui', 'quiet', 'capture', 'cap', 'capt', 'noisily', 'noi', 'n', 'nois',
            'bysort', 'bys', 'by', 'xi', 'svy', 'version', 'timer'}
# words that are never commands worth tracking
SKIP = {'*', '//', '/*', '*/', '}', '{', '#delimit', 'end', 'program',
        'syntax', 'args', 'return', 'ereturn', 'post', 'postfile',
        'twoway', 'graph', 'line', 'scatter', 'histogram', 'postclose', 'delimit'}

DO_COMMENT = re.compile(r'//.*$')
BLOCK_COMMENT = re.compile(r'/\*.*?\*/')


def _statements(text):
    """Logical statements: under `#delimit ;` a statement runs to the next `;` (so graph options on
    continuation lines are not commands); Mata blocks (`mata:` / `mata {` ... `end`) are skipped."""
    semi, buf, in_mata = False, '', False
    for raw in text.splitlines():
        s = raw.strip()
        m = re.match(r'#d(?:elimit|elimi|elim|eli|el)?\s+(\S+)', s)
        if m:
            semi = m.group(1).startswith(';'); buf = ''
            continue
        if in_mata:
            if re.match(r'end\b', s):
                in_mata = False
            continue
        if re.match(r'mata\s*(:|\{)?\s*$', s):
            in_mata = True
            continue
        if semi:
            if s.startswith('*') and not buf.strip():
                continue
            buf += ' ' + s
            while ';' in buf:
                stmt, buf = buf.split(';', 1)
                yield stmt
            continue
        yield s


def do_commands(path):
    """Yield normalized first-token commands from a .do/.ado file."""
    text = open(path, encoding='utf-8', errors='replace').read()
    text = re.sub(r'/\*.*?\*/', ' ', text, flags=re.S)      # block comments
    # `///` at end of line is a continuation — merge before stripping `//`
    text = re.sub(r'///[^\S\n]*\n', ' ', text)
    text = re.sub(r'//[^\n]*', '', text)                   # line comments
    for raw in _statements(text):
        line = raw.strip()
        if not line or line.startswith('*'):
            continue
        toks = re.findall(r'[A-Za-z_][A-Za-z0-9_.]*', line)
        if not toks:
            continue
        # old `for @ in any LIST : cmd` loop: count the loop and the command it runs
        m = re.match(r'(?i)for\s+\S+\s+in\s+(?:any|var|num|new)\b[^:]*:\s*(.*)$', line)
        if m:
            yield 'for'
            line = m.group(1)
            toks = re.findall(r'[A-Za-z_][A-Za-z0-9_.]*', line)
            if not toks:
                continue
        # strip prefixes incl. `bys g: cmd` / `xi: cmd` / `svy: cmd`
        i = 0
        while i < len(toks):
            t = toks[i].rstrip(':').lower()
            if t in PREFIXES:
                if t == 'xi':
                    yield 'xi'
                    if not re.match(r'(?i)\s*(?:\w+\s+)*?xi\b[^:]*:', line):
                        break                     # `xi i.year*x` is the command form, not a prefix
                i += 1
                # `bysort g1 g2: cmd` — skip key vars until ':'
                if t in ('bysort', 'bys', 'by', 'svy'):
                    while i < len(toks) and ':' not in toks[i - 1]:
                        if ':' in toks[i]:
                            i += 1
                            break
                        i += 1
                continue
            cmd = ALIASES.get(t, t)
            yield cmd
            break


EST = {'regress', 'areg', 'xtreg', 'reghdfe', 'ivreg2', 'ivreghdfe', 'ivregress', 'ivreg28', 'xtivreg',
       'xtivreg2', 'sureg', 'logit', 'probit', 'ologit', 'oprobit', 'oglm', 'xtlogit', 'xtpoisson', 'ivprobit',
       'biprobit', 'tobit', 'heckman', 'cnsreg', 'prais', 'clogit', 'poisson', 'nbreg', 'glm', 'ivpoisson',
       'ppmlhdfe', 'qreg', 'qreg2', 'newey', 'stcox', 'cgmreg', 'xtscc', 'xtabond2', 'gmm', 'mixed', 'xtmixed',
       'ml', 'nl', 'felsdvreg', 'reg2hdfespatial', 'reg2hdfe', 'x_ols', 'x_gmm', 'ols_spatial_hac', 'acreg'}


def structure_notes(path):
    """Two hazards the command tally hides. (1) Estimations inside loops: each iteration is a separate record,
    and a loop over `_N` or a long numlist can mean thousands of fits (one solver failure shifts every later
    record). (2) A file that writes factor variables both with `xi:` (names `_Ivar_2`) and bare (`2.var`):
    the two post different coefficient names, so each estimation must keep the form its line uses."""
    text = open(path, encoding='utf-8', errors='replace').read()
    text = re.sub(r'/\*.*?\*/', lambda m: '\n' * m.group(0).count('\n'), text, flags=re.S)
    text = re.sub(r'///[^\S\n]*\n', ' ', text)
    text = re.sub(r'//[^\n]*', '', text)
    stack, in_loop, xi_n, bare_n = [], [], 0, 0
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith('*'):
            continue
        toks = [t.rstrip(':').lower() for t in re.findall(r'[A-Za-z_][A-Za-z0-9_.]*:?', line)]
        j = 0
        while j < len(toks) and toks[j] in PREFIXES and toks[j] != 'xi':
            j += 1
        head = ALIASES.get(toks[j], toks[j]) if j < len(toks) else ''
        has_xi = bool(re.search(r'(?i)\bxi\s*:', line))
        cmd = head
        if has_xi:
            rest = re.split(r'(?i)\bxi\s*:', line, 1)[1]
            rt = re.findall(r'[A-Za-z_][A-Za-z0-9_]*', rest)
            k = 0
            while k < len(rt) and rt[k].lower() in PREFIXES:
                k += 1
            cmd = ALIASES.get(rt[k].lower(), rt[k].lower()) if k < len(rt) else ''
        if cmd in EST:
            if has_xi:
                xi_n += 1
            elif re.search(r'(?<![\w.])i[bn]?\(?[\w#]*\)?\.\w', line):
                bare_n += 1
            if any(in_loop):
                hdr = next(h for h, l in zip(reversed(stack), reversed(in_loop)) if l)
                yield ('loop', n, cmd, hdr)
        opens, closes = line.count('{'), line.count('}')
        for _ in range(closes):
            if stack:
                stack.pop(); in_loop.pop()
        for _ in range(opens):
            stack.append(line[:70]); in_loop.append(head in ('forvalues', 'foreach', 'while'))
    if xi_n and bare_n:
        yield ('fvmix', xi_n, bare_n, None)


def m_calls(path):
    """Yield MATLAB function names called in an .m file."""
    text = open(path, encoding='utf-8', errors='replace').read()
    text = re.sub(r'%.*$', '', text, flags=re.M)
    text = re.sub(r'%\{.*?%\}', ' ', text, flags=re.S)
    for name in re.findall(r'(?<![\w.])([A-Za-z]\w*)\s*\(', text):
        yield name


def classify(cmd):
    if cmd in GAP:
        return 'GAP'
    if cmd in PARTIAL:
        return 'PARTIAL'
    if cmd in OPEN:
        return 'OPEN'
    return 'UNKNOWN'  # not necessarily unsupported — flag for review


def main():
    root = sys.argv[1]
    by_file = '--by-file' in sys.argv
    per_file = defaultdict(Counter)
    loops, fvmix, versions = defaultdict(list), {}, defaultdict(set)
    vendored = []
    local_progs = set()
    for dp, _, fns in os.walk(root):
        for fn in fns:
            ext = os.path.splitext(fn)[1].lower()
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, root)
            if ext == '.ado' and os.path.splitext(fn)[0].lower() in OPEN:
                vendored.append(rel)              # the port replaces the ado: its internals need no translation
                continue
            if ext in ('.do', '.ado'):
                txt = open(p, encoding='utf-8', errors='replace').read()
                local_progs.update(m.lower() for m in re.findall(
                    r'(?im)^\s*(?:cap(?:ture)?\s+)?pr(?:ogram|og|ogr|ogra)?\s+(?:define\s+)?(?:drop\s+)?([A-Za-z_]\w*)', txt)
                    if m.lower() not in ('drop', 'define', 'dir', 'list'))
                if ext == '.ado':
                    local_progs.add(os.path.splitext(fn)[0].lower())
                for c in do_commands(p):
                    if c not in SKIP:
                        per_file[rel][c] += 1
                if ext == '.do':
                    versions[rel].update(re.findall(r'(?im)^\s*(?:qui\w*\s+)?vers(?:ion|io|i)?\s+(\d+(?:\.\d+)?)', txt))
                    for kind, a, b, c in structure_notes(p):
                        if kind == 'loop':
                            loops[rel].append((a, b, c))
                        else:
                            fvmix[rel] = (a, b)
            elif ext == '.m':
                for c in m_calls(p):
                    per_file[rel][c] += 1

    # MATLAB named calls get their own classes
    def mclass(c):
        if c in M_GAP:
            return 'MATLAB-GAP'
        if c in M_SHIM:
            return 'MATLAB-SHIM'
        return None

    total = Counter()
    flags = []
    for rel, ctr in sorted(per_file.items()):
        for c, n in ctr.items():
            mc = mclass(c)
            cls = mc or classify(c)
            if cls == 'UNKNOWN' and c in local_progs:
                cls = 'LOCAL'                     # a program the package itself defines: translate its body
            total[(cls, c)] += n
            if cls in ('GAP', 'MATLAB-GAP', 'PARTIAL', 'MATLAB-SHIM',
                       'UNKNOWN'):
                flags.append((rel, c, n, cls))

    print(f'# scan_package: {root}\n')
    print('## Command tally by class')
    by_cls = defaultdict(Counter)
    for (cls, c), n in total.items():
        by_cls[cls][c] += n
    for cls in ('GAP', 'MATLAB-GAP', 'PARTIAL', 'MATLAB-SHIM', 'UNKNOWN',
                'LOCAL', 'OPEN'):
        if cls not in by_cls:
            continue
        items = ', '.join(f'{c}×{n}' for c, n in by_cls[cls].most_common())
        print(f'  {cls:12} {items}')

    if vendored:
        print('\n## Vendored .ado files of ported commands (not scanned; use the port)')
        print('  ' + ', '.join(sorted(vendored)))

    if flags:
        print('\n## Items needing attention (one line per command; --by-file for every file)')
        agg = defaultdict(lambda: [0, []])
        for rel, c, n, cls in flags:
            agg[(cls, c)][0] += n; agg[(cls, c)][1].append(rel)
        for (cls, c), (n, files) in sorted(agg.items()):
            note = PARTIAL.get(c, '') if cls == 'PARTIAL' else ''
            more = f' (+{len(files) - 3} more)' if len(files) > 3 else ''
            print(f'  {cls:12} {c:16} ×{n:<4} {", ".join(sorted(files)[:3])}{more}' +
                  (f'   ({note})' if note else ''))

    if any(versions.values()):
        print('\n## `version` statements (results of areg, nl, xtreg and others depend on the version in force:'
              ' check `ports.py search version` for each estimation command the package uses)')
        for rel, vs in sorted(versions.items()):
            if vs:
                print(f'  {rel}: version {", ".join(sorted(vs, key=float))}')

    if loops:
        print('\n## Estimations inside loops (each iteration posts its own record: count the iterations; a loop over'
              ' _N or a long numlist can mean thousands of fits, and one convergence failure shifts every later record)')
        for rel, hits in sorted(loops.items()):
            seen = {}
            for n, c, hdr in hits:
                seen.setdefault(hdr, []).append(f'{c}@{n}')
            for hdr, cs in seen.items():
                print(f'  {rel}: {", ".join(cs[:6])}{" ..." if len(cs) > 6 else ""}   in `{hdr}`')

    if fvmix:
        print('\n## Files using factor variables both with `xi:` and bare (names differ: `xi:` posts _Ivar_2,'
              ' bare `i.var` posts 2.var; keep each line\'s own form)')
        for rel, (a, b) in sorted(fvmix.items()):
            print(f'  {rel}: {a} estimation(s) with xi:, {b} with bare i.')

    if by_file:
        print('\n## Per-file')
        for rel, ctr in sorted(per_file.items()):
            tops = ', '.join(f'{c}×{n}' for c, n in ctr.most_common())
            print(f'  {rel}: {tops}')

    gaps = [c for (cls, c) in total if cls in ('GAP', 'MATLAB-GAP')]
    if gaps:
        print(f'\n** {len(set(gaps))} true-GAP command(s): '
              f'{sorted(set(gaps))} — port required before translation **')
        sys.exit(2)


if __name__ == '__main__':
    main()
