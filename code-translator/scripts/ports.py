#!/usr/bin/env python3
"""ports.py: the code-translator skill's knowledge base. Stata commands, R/Python ports, conventions and waiver classes live in
SQLite (references/ports.sqlite); COMMANDS.md and CONVENTIONS.md are views generated from it.

Query (what agents use):
  ports.py cmd <stata-command>     everything about one command: its route to R, the ports, the conventions that apply
  ports.py search <words>          full-text search over conventions and commands
  ports.py show <id>               one convention (e.g. A1, F7, L6) or waiver class (K3)
  ports.py package <author|key>    what a replication package or paper established (conventions citing it)
Maintain:
  ports.py propose --package ID --by NAME --text "..."   record a convention learned (status: proposed)
  ports.py proposals               list proposals awaiting a decision
  ports.py render                  regenerate references/COMMANDS.md and references/CONVENTIONS.md
  ports.py dump | load             write references/ports.sql from the database / rebuild the database from it
  ports.py import-md               one-off: build the database from the current markdown files
The database is canonical. Commit ports.sql with it: git can diff and merge text, not SQLite.
"""
import argparse, datetime as dt, json, re, sqlite3, sys
from pathlib import Path

REF = Path(__file__).resolve().parents[1] / 'references'
DB, SQL = REF / 'ports.sqlite', REF / 'ports.sql'

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS commands (
  cmd TEXT PRIMARY KEY,          -- as written in the command map, e.g. "areg y x, absorb(fe) vce(cluster fe)"
  keyword TEXT NOT NULL,         -- the Stata command word(s) it covers, space-separated, e.g. "areg"
  section TEXT NOT NULL,         -- Estimation | Data commands | MATLAB
  class TEXT NOT NULL,           -- OPEN | PARTIAL | GAP | SHIM
  target TEXT, notes TEXT, position INTEGER);
CREATE TABLE IF NOT EXISTS ports (
  name TEXT NOT NULL,            -- R function name
  location TEXT NOT NULL,        -- "common.R" (shared library) or "<package>:<file>:<line>" (package-local)
  status TEXT NOT NULL,          -- library | package-local
  keywords TEXT,                 -- Stata command words it implements
  note TEXT,                     -- the catalogue row's description cell
  grp TEXT, row_loc TEXT, position INTEGER,  -- catalogue grouping, as rendered
  PRIMARY KEY (name, location, position));
CREATE TABLE IF NOT EXISTS conventions (
  id TEXT PRIMARY KEY,           -- A1 ... L12, or K1..K6 for waiver classes
  topic TEXT NOT NULL,           -- section letter + title
  title TEXT NOT NULL,           -- the one-line rule
  body TEXT NOT NULL,            -- the full entry, markdown
  confidence TEXT,               -- CONFIRMED | TENTATIVE | mixed
  kind TEXT NOT NULL DEFAULT 'convention',  -- convention | waiver-class
  position INTEGER);
CREATE TABLE IF NOT EXISTS sources (
  key TEXT PRIMARY KEY,          -- e.g. "nunn-puga-2012"
  cite TEXT NOT NULL,            -- the in-text form used in convention bodies, e.g. "Nunn and Puga 2012"
  reference TEXT NOT NULL,       -- the full Chicago author-date entry (markdown), with article and package DOIs
  sort TEXT NOT NULL);           -- ordering key for the reference list
CREATE TABLE IF NOT EXISTS convention_packages (convention TEXT, package TEXT, PRIMARY KEY (convention, package));  -- package = sources.key
CREATE TABLE IF NOT EXISTS convention_keywords (convention TEXT, keyword TEXT, PRIMARY KEY (convention, keyword));
CREATE TABLE IF NOT EXISTS proposals (
  id INTEGER PRIMARY KEY AUTOINCREMENT, package TEXT, by TEXT, text TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'proposed',  -- proposed | accepted (became a convention) | rejected
  decided_note TEXT, created TEXT);
CREATE VIRTUAL TABLE IF NOT EXISTS search USING fts5(kind, id, title, body);
"""


def db():
    c = sqlite3.connect(DB)
    c.executescript(SCHEMA)
    return c


def split_row(line):
    """Split a markdown table row on | outside backtick code spans."""
    cells, cur, code = [], '', False
    for ch in line.strip().strip('|'):
        if ch == '`': code = not code
        if ch == '|' and not code:
            cells.append(cur.strip()); cur = ''
        else:
            cur += ch
    cells.append(cur.strip())
    return cells


def keywords_in(text):
    """Stata command words mentioned in backticks at the start of a code span (`areg`, `xtreg, fe`, `ivreg28` ...)."""
    out = set()
    for m in re.finditer(r'`([A-Za-z_][A-Za-z0-9_]*)', text):
        w = m.group(1)
        if len(w) >= 3 and w.islower() and not w.startswith(('st_', 'e_', 'r_')):
            out.add(w)
    return out


def reindex(c):
    c.execute('DELETE FROM search')
    for cid, title, body in c.execute('SELECT id, title, body FROM conventions').fetchall():
        c.execute('INSERT INTO search VALUES (?,?,?,?)', ('convention', cid, title, body))
    for cmd, target, notes in c.execute('SELECT cmd, target, notes FROM commands').fetchall():
        c.execute('INSERT INTO search VALUES (?,?,?,?)', ('command', cmd, cmd, f'{target or ""} {notes or ""}'))
    for name, kws, note in c.execute('SELECT name, keywords, note FROM ports').fetchall():
        c.execute('INSERT INTO search VALUES (?,?,?,?)', ('port', name, f'{name} [{kws or ""}]', note or ''))


# ------------------------------------------------------------------ import from the markdown (one-off)

def import_md(a):
    c = db()
    for t in ('commands', 'ports', 'conventions', 'convention_packages', 'convention_keywords'):
        c.execute(f'DELETE FROM {t}')
    # commands
    section, pos = None, 0
    for line in (REF / 'COMMANDS.md').read_text().splitlines():
        if line.startswith('## '):
            section = 'MATLAB' if 'MATLAB' in line else line[3:].strip()
        if not line.startswith('| `') and not line.startswith('| backslash'):
            continue
        cells = split_row(line)
        if len(cells) < 3: continue
        cmd, cls = cells[0], cells[1]
        target = cells[2] if len(cells) > 2 else ''
        notes = cells[3] if len(cells) > 3 else ''
        kws = ' '.join(sorted({m.split()[0].strip(',') for m in re.findall(r'`([^`]+)`', cmd) if m.split()}))
        pos += 1
        c.execute('INSERT OR REPLACE INTO commands VALUES (?,?,?,?,?,?,?)', (cmd, kws, section, cls, target, notes, pos))
    # conventions: preamble, entries, waiver table, ports tables
    text = (REF / 'CONVENTIONS.md').read_text()
    pre = text[:text.index('## A.')]
    c.execute('INSERT OR REPLACE INTO meta VALUES (?,?)', ('conventions_preamble', pre))
    ports_part = text[text.index('## Ports not yet in common.R'):]
    body_part = text[text.index('## A.'):text.index('## Ports not yet in common.R')]
    topic, pos = None, 0
    chunks = re.split(r'(?m)^(?=## [A-L]\. |\*\*[A-L]\d+\. )', body_part)
    for ch in chunks:
        if ch.startswith('## '):
            topic = ch.splitlines()[0][3:].strip()
            rest = '\n'.join(ch.splitlines()[1:]).strip()
            if topic.startswith('K.'):
                c.execute('INSERT OR REPLACE INTO meta VALUES (?,?)', ('waiver_intro', rest.split('| Id')[0].strip()))
                for row in re.findall(r'(?m)^\| (K\d) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|', rest):
                    kid, cls, where, conf = [x.strip() for x in row]
                    pos += 1
                    c.execute('INSERT OR REPLACE INTO conventions VALUES (?,?,?,?,?,?,?)',
                              (kid, topic, cls, f'Waived in: {where}', conf, 'waiver-class', pos))
                    for p in re.findall(r's\d{3}', where):
                        c.execute('INSERT OR IGNORE INTO convention_packages VALUES (?,?)', (kid, p))
            elif rest:
                c.execute('INSERT OR REPLACE INTO meta VALUES (?,?)', (f'intro:{topic}', rest))
            continue
        m = re.match(r'\*\*([A-L]\d+)\. (.*?)\*\*(.*)', ch, re.S)
        if not m: continue
        cid, title, body = m.group(1), m.group(2).strip(), m.group(3).strip()
        conf = 'CONFIRMED' if 'CONFIRMED' in body and 'TENTATIVE' not in body else \
               'TENTATIVE' if 'TENTATIVE' in body and 'CONFIRMED' not in body else 'mixed'
        pos += 1
        c.execute('INSERT OR REPLACE INTO conventions VALUES (?,?,?,?,?,?,?)', (cid, topic, title, body, conf, 'convention', pos))
        for p in set(re.findall(r'\bs\d{3}\b', body)):
            c.execute('INSERT OR IGNORE INTO convention_packages VALUES (?,?)', (cid, p))
        for k in keywords_in(title + ' ' + body):
            c.execute('INSERT OR IGNORE INTO convention_keywords VALUES (?,?)', (cid, k))
    intro = ports_part.replace('## Ports not yet in common.R (where each lives now)', '')
    intro = re.split(r'(?m)^(\*\*[^*]+\*\*|\| )', intro)[0].strip()
    c.execute('INSERT OR REPLACE INTO meta VALUES (?,?)', ('ports_intro', intro))
    cm_text = (REF / 'COMMANDS.md').read_text()
    foot = re.search(r'(?s)(\*Corpus basis:.*?\*)\s*\n', cm_text)
    c.execute('INSERT OR REPLACE INTO meta VALUES (?,?)', ('commands_footer', foot.group(1) if foot else ''))
    grp, ppos = '', 0
    for line in ports_part.splitlines():
        if re.match(r'^(\*\*[^*]+\*\*|\*[^*]+\*)\s*$', line.strip()) and 'Fixes needed' not in line:
            grp = line.strip(); continue
        if 'Fixes needed' in line: break
        if not line.startswith('| ') or line.startswith(('| Port', '|---', '| ---')): continue
        ppos += 1
        cells = split_row(line)
        if len(cells) < 2: continue
        names, loc = cells[0], cells[1]
        nms = re.findall(r'`([A-Za-z_.][\w.]*)', names) or [names]
        m = re.match(r'(s\d{3}[^:]*):([\w.]+):([\d,\s-]+)$', loc)
        lines = [x.strip() for x in m.group(3).split(',')] if m else []
        for i, nm in enumerate(nms):
            l = f'{m.group(1)}:{m.group(2)}:{lines[i]}' if m and len(lines) == len(nms) else loc
            c.execute('INSERT OR IGNORE INTO ports VALUES (?,?,?,?,?,?,?,?)', (nm, l, 'package-local', None, names, grp, loc, ppos))
    fix = re.search(r'\*\*Fixes needed in existing `common.R` functions:\*\*(.*)', ports_part, re.S)
    c.execute('INSERT OR REPLACE INTO meta VALUES (?,?)', ('library_fixes', fix.group(1).strip() if fix else ''))
    # library functions
    lib = Path(a.common_r) if a.common_r else None
    if lib and lib.exists():
        for nm in re.findall(r'(?m)^([A-Za-z_.][\w.]*)\s*<-\s*function', lib.read_text()):
            if not nm.startswith('.'):
                c.execute('INSERT OR REPLACE INTO ports VALUES (?,?,?,?,?,?,?,?)', (nm, 'common.R', 'library', None, None, None, None, 0))
    reindex(c); c.commit()
    n = lambda t: c.execute(f'SELECT count(*) FROM {t}').fetchone()[0]
    print(f'imported: {n("commands")} commands, {n("conventions")} conventions/waiver classes, {n("ports")} ports, '
          f'{n("convention_packages")} convention-package links, {n("convention_keywords")} convention-command links')


# ------------------------------------------------------------------ render the markdown views

def render(a=None):
    c = db()
    meta = dict(c.execute('SELECT key, value FROM meta').fetchall())
    out = [meta.get('conventions_preamble', '').rstrip(), '',
           '> Generated from `ports.sqlite` by `scripts/ports.py render`; edit the database, not this file. '
           'Query it with `scripts/ports.py cmd <command>` or `scripts/ports.py search <words>`.', '']
    topic = None
    for cid, tp, title, body, conf, kind in c.execute(
            'SELECT id, topic, title, body, confidence, kind FROM conventions ORDER BY position'):
        if tp != topic:
            topic = tp
            out += [f'## {tp}', '']
            if kind == 'waiver-class':
                out += [meta.get('waiver_intro', ''), '', '| Id | Class | Where it was waived | Confidence |', '|---|---|---|---|']
            elif meta.get(f'intro:{tp}'):
                out += [meta[f'intro:{tp}'], '']
        if kind == 'waiver-class':
            cell = ' '.join(l.strip() for l in body.replace('Waived in: ', '').splitlines() if l.strip())
            out.append(f'| {cid} | {title} | {cell.replace("|", "/")} | {conf} |')  # one table row, whatever the body
        else:
            out += [f'**{cid}. {title}**' + (' ' + body if not body.startswith('-') else '\n' + body), '']
    pkg_local = c.execute("SELECT grp, note, row_loc FROM ports WHERE status='package-local' "
                          "GROUP BY grp, note, row_loc ORDER BY min(position)").fetchall()
    if pkg_local:
        out += ['', '## Ports not yet in common.R (where each lives now)', '', meta.get('ports_intro', '')]
        g = None
        for grp, note, loc in pkg_local:
            if grp != g:
                g = grp; out += ['', grp or '', '', '| Port | Current location |', '|---|---|']
            out.append(f'| {note} | {loc} |')
    if meta.get('library_fixes'):
        out += ['', '**Fixes needed in existing `common.R` functions:**', meta['library_fixes']]
    refs = [r for r, in c.execute('SELECT reference FROM sources ORDER BY sort')]
    if refs:
        out += ['', '## References', ''] + ([meta['references_intro'], ''] if meta.get('references_intro') else [])
        for r in refs:
            out += [r, '']
    (REF / 'CONVENTIONS.md').write_text('\n'.join(out).rstrip() + '\n')
    cm = ['# Stata → open-target command map (corpus-measured)', '',
          '> Generated from `ports.sqlite` by `scripts/ports.py render`; edit the database, not this file.', '',
          'Support classes: **OPEN** (faithful equivalent exists), **PARTIAL** (exists but conventions/coverage differ — '
          'check before trusting), **GAP** (no faithful equivalent — a port is required), **SHIM** (MATLAB API shim).', '']
    for sec in ('Estimation', 'Data commands', 'MATLAB'):
        rows = c.execute('SELECT cmd, class, target, notes FROM commands WHERE section=? ORDER BY position', (sec,)).fetchall()
        if not rows: continue
        cm += [f'## {"MATLAB → Octave" if sec == "MATLAB" else sec}', '']
        cm += ['| MATLAB call | Class | Octave route |', '|---|---|---|'] if sec == 'MATLAB' else \
              ['| Stata command | Class | Target | Notes |', '|---|---|---|---|']
        esc = lambda t: (t or '').replace('|', '\\|')  # GFM: a bare | splits the cell, even inside a code span
        for cmd, cls, target, notes in rows:
            cm.append(f'| {esc(cmd)} | {esc(cls)} | {esc(target)} |' + ('' if sec == 'MATLAB' else f' {esc(notes)} |'))
        cm.append('')
    cm += [meta.get('commands_footer', ''), '', '*Convention details for each row, with working R code: `CONVENTIONS.md` (or `scripts/ports.py cmd <command>`).*']
    (REF / 'COMMANDS.md').write_text('\n'.join(cm) + '\n')
    print('rendered COMMANDS.md and CONVENTIONS.md')


# ------------------------------------------------------------------ queries

def cmd_cmd(a):
    c = db(); k = a.command.lower().strip('`').split(',')[0].split()[0].rstrip(':')
    rows = c.execute('SELECT cmd, class, target, notes FROM commands WHERE (" " || keyword || " ") LIKE ?', (f'% {k} %',)).fetchall()
    if not rows: print(f'{k}: not in the command map (treat as GAP: port it, or find an equivalent and test it)')
    for cmd, cls, target, notes in rows:
        print(f'{cmd}  [{cls}]\n  target: {target}\n  notes:  {notes}\n')
    # exact keyword first, then the command as a part of the function name, then the command quoted in a
    # note (`xi`, `xi:`); a bare substring match listed every port whose note says "maximiser" under xi
    quoted = re.compile(r'`' + re.escape(k) + r'[`\s:,(]')
    scored = []
    for i, (n, l, st, note, kws) in enumerate(c.execute(
            'SELECT name, location, status, note, keywords FROM ports').fetchall()):
        rank = (0 if k in (kws or '').lower().split() else 1 if k in n.lower().split('_')
                else 2 if quoted.search(note or '') else None)
        if rank is not None:
            scored.append((rank, i, n, l, st, note))
    ports = [r[2:] for r in sorted(scored)]
    if ports:
        print('ports:')
        for n, l, st, note in ports:
            print(f'  {n:28} {l}')
            # a library port's note says what it covers and where it stops
            if st == 'library' and note and not note.startswith('verified in the port library'):
                print(f'      {note}')
        print()
    conv = c.execute('SELECT c.id, c.title, c.confidence FROM conventions c JOIN convention_keywords k ON k.convention=c.id '
                     'WHERE k.keyword=? ORDER BY c.position', (k,)).fetchall()
    if conv:
        print('conventions (ports.py show <id> for the full entry):')
        for cid, t, conf in conv: print(f'  {cid:4} [{conf}] {t[:150]}')


def cmd_search(a):
    # each word quoted as an FTS5 string, so `ill-conditioned` or `e(N)` is a phrase, not a column filter
    c = db(); q = ' '.join('"' + w.replace('"', '""') + '"' for w in ' '.join(a.words).split())
    for kind, cid, title in c.execute('SELECT kind, id, title FROM search WHERE search MATCH ? ORDER BY rank LIMIT ?', (q, a.limit)):
        print(f'{kind:10} {cid:6} {title[:150]}')


def cmd_show(a):
    c = db()
    r = c.execute('SELECT id, topic, title, body, confidence FROM conventions WHERE id=?', (a.id.upper(),)).fetchone()
    if r:
        print(f'{r[0]} ({r[1]}) [{r[4]}]\n{r[2]}\n\n{r[3]}')
        return
    p = c.execute('SELECT name, location, status, keywords, note, grp FROM ports WHERE name=?', (a.id,)).fetchone()
    if p:
        print(f'{p[0]} ({p[5] or p[2]}, {p[1]})  keywords: {p[3] or ""}\n{p[4] or ""}')
        return
    sys.exit(f'no convention or port {a.id}')


def cmd_package(a):
    c = db()
    hits = c.execute('SELECT key, cite FROM sources WHERE key=? OR cite LIKE ? ORDER BY sort', (a.id, f'%{a.id}%')).fetchall()
    if not hits:
        sys.exit(f'no source matching {a.id}')
    for key, cite in hits:
        print(cite)
        for cid, t in c.execute('SELECT c.id, c.title FROM conventions c JOIN convention_packages p ON p.convention=c.id '
                                'WHERE p.package=? ORDER BY c.position', (key,)):
            print(f'  {cid:4} {t[:150]}')


def cmd_propose(a):
    c = db()
    c.execute('INSERT INTO proposals (package, by, text, created) VALUES (?,?,?,?)',
              (a.package, a.by, a.text, dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')))
    c.commit(); print('proposal recorded')


def cmd_proposals(a):
    c = db()
    for i, p, by, t, s in c.execute("SELECT id, package, by, text, status FROM proposals WHERE status='proposed' ORDER BY id"):
        print(f'#{i} {p} ({by}): {t[:300]}\n')


def cmd_dump(a):
    c = db()
    lines = [l for l in c.iterdump() if not l.startswith(('INSERT INTO "search', 'CREATE VIRTUAL TABLE', 'INSERT INTO sqlite_master'))
             and 'search_' not in l and '"search"' not in l]
    SQL.write_text('\n'.join(lines) + '\n'); print(f'wrote {SQL.name}')


def cmd_load(a):
    if DB.exists(): DB.unlink()
    c = sqlite3.connect(DB); c.executescript(SQL.read_text()); c.executescript(SCHEMA); reindex(c); c.commit()
    print(f'rebuilt {DB.name} from {SQL.name}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='c', required=True)
    p = sp.add_parser('cmd'); p.add_argument('command'); p.set_defaults(f=cmd_cmd)
    p = sp.add_parser('search'); p.add_argument('words', nargs='+'); p.add_argument('--limit', type=int, default=15); p.set_defaults(f=cmd_search)
    p = sp.add_parser('show'); p.add_argument('id'); p.set_defaults(f=cmd_show)
    p = sp.add_parser('package'); p.add_argument('id'); p.set_defaults(f=cmd_package)
    p = sp.add_parser('propose'); p.add_argument('--package', required=True); p.add_argument('--by', required=True)
    p.add_argument('--text', required=True); p.set_defaults(f=cmd_propose)
    sp.add_parser('proposals').set_defaults(f=cmd_proposals)
    sp.add_parser('render').set_defaults(f=render)
    sp.add_parser('dump').set_defaults(f=cmd_dump)
    sp.add_parser('load').set_defaults(f=cmd_load)
    p = sp.add_parser('import-md'); p.add_argument('--common-r'); p.set_defaults(f=import_md)
    a = ap.parse_args(); a.f(a)


if __name__ == '__main__':
    main()
