"""`make check` — the four things that silently rot.

1. **Coverage.** Every `run_id` in `paths.RUN_IDS` has a module, JSON, notebook, figures and report.
2. **Relative links.** Every `](target)` in markdown and in the notebooks' markdown cells
   points at a file that exists (external `http(s)://` links are skipped).
3. **Tables.** Every table has the same number of columns in the header, the separator and the rows
   (respeitando `\\|` dentro de células e ignorando blocos de código).
4. **Bidirectional link.** Report → notebook and notebook → report.

Exits with code 1 if anything fails, so it can run in a hook or in CI.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import paths as P

FAIL = []


def fail(where, msg):
    FAIL.append(f'{where}: {msg}')


def md_files_real():
    out = [P.ROOT / 'README.md', P.DATA / 'README.md']
    out += sorted(P.REPORTS.glob('*.md')) + sorted((P.ROOT / 'docs').glob('*.md'))
    return [p for p in out if p.exists()]


# ------------------------------------------------------------------ 1. cobertura
def check_coverage():
    reports = {p.name: p for p in P.REPORTS.glob('*.md')}
    by_run = {rid: [n for n in reports if n.startswith(rid)] for rid in P.RUN_IDS}
    for rid in P.RUN_IDS:
        for label, p in (('módulo', P.RUNS / f'run_{rid}.py'),
                         ('JSON', P.METRICS / f'{rid}.json'),
                         ('notebook', P.NOTEBOOKS / f'{rid}.ipynb')):
            if not p.exists():
                fail(rid, f'falta o {label} ({P.rel(p)})')
        figs = sorted((P.FIG / rid).glob('*.png')) if (P.FIG / rid).is_dir() else []
        if not figs:
            fail(rid, f'no figures in figures/{rid}/')
        if len(by_run[rid]) != 1:
            fail(rid, f'expected 1 report, found {len(by_run[rid])}: {by_run[rid]}')
        j = P.METRICS / f'{rid}.json'
        if j.exists():
            try:
                json.loads(j.read_text())
            except json.JSONDecodeError as e:
                fail(rid, f'{P.rel(j)} is not valid JSON: {e}')
    # a report that does not belong to a run must be declared here, not appear by accident
    ALLOWED = {'2026-12-29_USV_campaign_synthesis.md'}
    extra = [n for n in reports
             if not any(n.startswith(r) for r in P.RUN_IDS) and n not in ALLOWED]
    if extra:
        fail('reports/', f'files with no recognised run_id: {extra}')
    print(f'cobertura: {len(P.RUN_IDS)} corridas × 5 artefactos')


# ---------------------------------------------------------------------- 2. links
LINK = re.compile(r'!?\[[^\]]*\]\(([^)\s]+)\)')


def check_links():
    n = 0
    for f in md_files_real():
        targets = [(f, t) for t in LINK.findall(f.read_text())]
        for where, t in targets:
            n += 1
            if re.match(r'^[a-z]+://|^mailto:|^#', t):
                continue
            if not (where.parent / t.split('#')[0]).exists():
                fail(where.relative_to(P.ROOT), f'link quebrado: {t}')
    for nb in sorted(P.NOTEBOOKS.glob('*.ipynb')):
        cells = json.loads(nb.read_text())['cells']
        for c in cells:
            if c['cell_type'] != 'markdown':
                continue
            for t in LINK.findall(''.join(c['source'])):
                n += 1
                if re.match(r'^[a-z]+://|^mailto:|^#', t):
                    continue
                if not (nb.parent / t.split('#')[0]).exists():
                    fail(nb.relative_to(P.ROOT), f'link quebrado: {t}')
    print(f'links: {n} verificados')


# -------------------------------------------------------------------- 3. tabelas
SEP = re.compile(r'^\|[\s:\-|]+\|\s*$')


def table_ok(path, text):
    lines = text.splitlines()
    fence = False
    block = []

    def ncols(row):
        return len(row.replace(r'\|', '\x00').strip().strip('|').split('|'))

    def flush(block):
        if not block:
            return
        head = ncols(block[0])
        if len(block) < 2 or not SEP.match(block[1]):
            return                     # not a table (e.g. a line starting with |Δ|)
        if ncols(block[1]) != head:
            fail(path, f'separator with {ncols(block[1])} columns, header with {head}')
        for row in block[2:]:
            if ncols(row) != head:
                fail(path, f'row with {ncols(row)} columns (expected {head}): {row[:60]}')

    for line in lines:
        if line.lstrip().startswith('```'):
            fence = not fence
            continue
        if fence:
            continue
        if line.strip().startswith('|'):
            block.append(line)
        else:
            flush(block)
            block = []
    flush(block)


def check_tables():
    n = 0
    for f in md_files_real():
        table_ok(f.relative_to(P.ROOT), f.read_text())
        n += f.read_text().count('\n|')
    for nb in sorted(P.NOTEBOOKS.glob('*.ipynb')):
        for c in json.loads(nb.read_text())['cells']:
            if c['cell_type'] == 'markdown':
                table_ok(nb.relative_to(P.ROOT), ''.join(c['source']))
    print(f'tabelas: {n} linhas verificadas')


# ------------------------------------------------------------- 4. bidirecional
def check_crosslinks():
    for rid in P.RUN_IDS:
        rep = [p for p in P.REPORTS.glob(f'{rid}*.md')]
        nb = P.NOTEBOOKS / f'{rid}.ipynb'
        if not rep or not nb.exists():
            continue
        rtext = rep[0].read_text()
        if f'../notebooks/{rid}.ipynb' not in rtext:
            fail(rep[0].name, f'no link to ../notebooks/{rid}.ipynb')
        ntext = ''.join(''.join(c['source']) for c in json.loads(nb.read_text())['cells']
                        if c['cell_type'] == 'markdown')
        if f'../reports/{rep[0].name}' not in ntext:
            fail(nb.name, f'no link to ../reports/{rep[0].name}')
    print(f'ligações bidirecionais: {len(P.RUN_IDS)} pares')


def main():
    check_coverage()
    check_links()
    check_tables()
    check_crosslinks()
    if FAIL:
        print(f'\n{len(FAIL)} problema(s):')
        for f in FAIL:
            print('  ✗', f)
        return 1
    print('\nOK — all consistent')
    return 0


if __name__ == '__main__':
    sys.exit(main())
