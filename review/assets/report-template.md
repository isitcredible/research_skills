# [Stage] Report — [Paper Title]

Technical record of what the stage established, findings first. Every claim resolves to a script and log, ledger row, or printed cell with page. Do not narrate procedure. Internal labels stay out of operator messages (`../references/reporting-to-the-operator.md`).

## Status

Status (`COMPLETE`, `INTERIM` naming what is missing, or `BLOCKED` with exact evidence) plus one or two sentences on findings and evidence.

## Findings

Most important first, one block each (`P1` paper, `C1` code-and-data, `INV1` investigate, `L1` claims, `CH1` chain-map; module prefixes: `CTL`, `XS`, `DID`, `EXP`, `IV`, `MS`, `PAN`, `QM`, `RDD`, `SCL`, `SSH`, `SN`, `SC`, `TH`, `TS`, `WA`). A finding keeps its number once another file cites it: on a re-run or a re-audit a new block takes the next unused number, and a dropped one leaves a gap. A finding that repeats one an earlier stage or module has written cites that finding's ID and adds `counts once with <ID>`.

### [ID]. [Title]
bears on: [claims touched, named; once the ledger exists, with each claim id after its name, "the wage claim (CL01)"]
evidence: [script + log, ledger row, or page/cell]
paper's answer: [the strongest answer the paper itself gives, with page; or "none found" and the sections read; or "not applicable — <reason>" on a finding that faults nothing]

State: what differs (printed vs found), effect on the result (magnitude, significance, Shapley share of total variance — never of $R^2$ — or theorem consequence), and direction (noting defects that understate or leave results unchanged). Decompose multi-part rules; record blocked checks and justified `NOT_APPLICABLE` rows here.

## [Stage-specific sections]

Stage-required sections sit between Findings and Leads and hold supporting detail only (`code-and-data`: feasibility, discretionary choices, fast-copy timings, data-audit coverage and the ladder rung reached; `investigate`: `## Threads checked and cleared`; `claims`: driver decomposition, supportable story per family, and claim-test summary). Every result, a data error included, is a `### [ID]` block under `## Findings`: the challenge packet is built from those blocks. A `### [ID]` block in another section is still picked up, with a note, and `check_manifest.py` warns of it; a result written in any other form is not tested.

## Leads for later stages

Only what a later stage must still do: checks to run, variables to trace, and claims to test, each with its source. A result already in hand is a finding and goes under `## Findings`, the section the challenge packet is built from.

## Scope assumptions

Limits relied on ("deposit cannot run Table 3"), with evidence; later stages overturning one re-check dependent results.

## Coverage

Papers, data, code, and result families examined vs left open.
