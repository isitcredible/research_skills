# Legacy-run migration rules

Apply these rules from `../SKILL.md` only when auditing a review run created before the v0.8 five-stage truth-ledger layout.

## v0.4 and earlier (six-stage layout)

Audit the run against the current `review` spec, mapping its six stage reports to the first three current stages and passing its ledger paths explicitly to the audit scripts:

- `version-diff` + `research-design` → `paper`
- `spec-accuracy` + `fragility-battery` + `data-audit` → `code-and-data`
- `check-story` → `claims`

Where the run lacks `challenge` or `verdict` stages, add them as completeness work under step 1 of `../SKILL.md`.

## v0.6.2–v0.7.x (stress reports, re-derivations, adjudications, severity ledgers)

Runs made under v0.6.2–v0.7.x hold stress reports, re-derivations, and adjudications, and a claim ledger carrying severities instead of `holds` and `ground`:

1. Read the stress reports as challenge reports (ignoring their proposed severity ratings).
2. Have the `claims` stage add `centrality`, `holds`, and `ground` to every claim-ledger row (plus `analysis/claims/chain-map.md` per current spec).
3. List the legacy re-derivations, adjudications, and stress checks as `superseded` in `HANDOFF.md` (`## excluded`).
4. Run the `verdict` stage fresh to write `SYNTHESIS.md` and synchronize `analysis/claims/claim-ledger.csv`.
