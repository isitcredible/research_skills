---
name: challenge
description: >-
  Fourth review stage, run by a fresh agent: test the review's evidence and its
  reasoning in both directions — where the review errs against the authors and
  where it errs in their favour. Read the paper, rebuild the evidence from the
  pristine deposit and the printed page, test whether each finding follows from
  it, and rule on each element: STANDS, STANDS WITH CHANGES, WRONG or ADD, with
  proposed wording and every adverse result the stage's own scripts produced.
---

# Challenge

A fresh agent, which wrote none of the earlier work, tests the review in **both** directions. It asks two things of every finding and every graded claim: is the evidence what the review says it is, and does the finding follow from that evidence? The first is answered by rebuilding the numbers from the pristine deposit and the printed page. The second is answered by reading the paper and testing the argument (`../references/soundness.md`). A finding whose numbers rebuild exactly can still be wrong, and rebuilding the numbers does not show otherwise.

Weigh the authors' case and the reader's, then rule on the evidence and the reasoning, never as an advocate for either side. The stage assigns no severity; `verdict` decides what survives.

**Rulings:**
- `STANDS`: the evidence rebuilds and the finding follows from it.
- `STANDS WITH CHANGES`: it stands once reworded, narrowed, or put on a different ground; give the wording.
- `WRONG`: contradicted by evidence you rebuilt, by the printed page read in full, or because the conclusion does not follow from the premises. The last two need no rebuilt number: cite the page, or state the premises and the gap.
- `ADD`: a fault the review missed, in either direction.

## Inputs (supplied by the coordinator)

- **The paper.** Read the published article in full before opening the review's files, and the appendix where a finding turns on it. An agent that meets the paper through the review's account of it will read the paper the review's way.
- `work/challenge/evidence-under-test.md` (for a group built with `--rows`, `--findings`, or `--module`, a file named for them; the script prints the path), built mechanically by `../scripts/build_challenge_packet.py`: `claim-ledger.csv`, the stage and module findings, `chain-map.md`, the calculations the review built, and the Section 3b sensitivity diagnostics, which print each test row's `row_role` and the `matters:`, `movement:`, and `case:` its notes record. The packet gives headings; open the named reports for the full text of any finding you rule on. It shows each finding's `paper's answer:` line, or a note that none was recorded. It also gives the kind recorded for each claim, and names any finding that sat outside a Findings section. It is built by rule and leaves out baseline rows and untagged reproductions of printed cells that no finding cites: read `battery-manifest.csv`, and test or list under **(d)** any calculation a finding rests on that the packet lacks.
- The pristine packet (`01_…`, `02_…`, `04_replication_*/`), and `work/challenge/<group>/` for your scripts (`s1…`) and logs (a folder of your own, so that parallel groups cannot overwrite each other's `s1`).

Keep each agent under about 100 tool calls, because every step re-reads the agent's whole context and a long-lived agent costs more with each call. At the limit, list what is left under **(d)** and return; the coordinator starts another group for it. The limit is never a reason to rule on something untested. The coordinator splits a large review by `--rows` into groups, each with its own packet file and each reporting in `review/challenge-REPORT-<group>.md`.

**One group owns the whole argument.** When the review is split, one challenge agent is given, besides its rows, the unsplit packet (every group's findings) and the questions no single group can answer: whether the review's account of what kind of argument the paper makes is right, whether the chain map fits that argument (`../references/chain-map-protocol.md`), whether findings in different groups contradict each other or count one point twice, and which finding removes most from the paper's main claims. It reports them under **(h)**. An unsplit challenge answers them itself.

## Rules

1. **READ THE REVIEW'S SCRIPTS/LOGS TO SEE WHAT IT DID; NEVER RUN ITS SCRIPTS OR CITE ITS `results.csv`, LOGS, OR DERIVED DATA AS EVIDENCE.** The stage is an independent test, and a number produced by the review's own scripts only repeats the review. Rebuild every number you rule on from the pristine deposit and print; where there is no deposit, from the print alone, listing under **(d)** what could not be rebuilt. Raw third-party files recorded with hashes in `lit/ACQUISITION.md` count as raw inputs; verify digitizations of vector PDFs independently. Reproduce anchors before variants; run shipped code only on a copy under `work/challenge/`; write re-runnable scripts that accept an output directory and log their command line.
2. **What you did not test is listed, and marked.** Weaken a row only on evidence you rebuilt, on the printed page, or on a failure of reasoning you state. List every finding you neither rebuilt nor tested for soundness under **(d)**, in both directions, so that the verdict stage knows it has not been independently checked. Removing one invalid criticism never removes the valid ones beside it.
3. **Every number cites `script:line` in your log or a printed page and cell.** `../SKILL.md`, `../claims/SKILL.md`, and `../references/claim-grading-cases.md` bind you.
4. **Check every PDF title page** and cite printed pages.

## What to test in both directions

### Soundness of every finding and graded claim

Apply the questions of `../references/soundness.md` to each element. They are the first test, because a finding that fails them is wrong whatever its numbers do.

- **Reading.** Read each quoted or attributed claim in its whole sentence and paragraph on the printed page. Confirm that the ledger's `claim` text is the paper's sentence and not a paraphrase that strengthens or weakens it, and that labels such as "hedged", "conditional", or "unqualified" describe what the sentence says.
- **Reasoning.** State the finding's premises and conclusion. Rule whether the conclusion follows if the premises are true, and test the named defect both ways (`soundness.md`, question 2): alone, with every other objection met, would it defeat or narrow the claim; if not alone, would it together with the other verified defects, computed jointly where they can be; and cured, would the claim then be established. A defect that passes the first is kept even where another fault would sink the claim anyway, and defects that pass only together are kept as one finding.
- **Fit.** Name the kind of claim and whether it owes the test applied to it (`../references/design-matrix.md`, "What each kind of claim owes").
- **Reply.** Write the strongest answer the paper itself gives, with the page, and rule whether the finding survives it.
- **Strength and scope.** Untested, not established, and contradicted are different rulings; check that each row and finding uses the right one, in both directions (a claim a verified fact excludes is contradicted, not merely "not established"), and keeps its qualifiers. Check too that the kind recorded for the claim is the kind the paper's sentence asserts: a causal claim filed as a description escapes the tests it owes.
- **Holding rows.** For each `headline` and `supporting` row graded `holds`, name the test you rebuilt that could have failed, or list the row under (d) as not tested.

### Errors against the authors

- A test that is mis-specified, or that this kind of claim does not owe.
- A repair by the review that moves the baseline: diff it against the unmodified deposit.
- Observed (post-hoc) power computed at an estimate's own point value, which only restates its *p*-value, as does a minimum detectable effect set against that same estimate; and a low-power or degenerate test described as a "collapse" or "refutation". Whether a variant moved the estimate is judged on the paired difference, never on whether its interval covers the baseline (`../SKILL.md` Rule 8). State plainly what the data cannot show. The claim is still `not established` where the burden is the paper's, and a correction of the paper's own estimand is exempt unless it is mislabelled.
- A statistically significant estimate read as refuting a claim of negligibility when its 90 per cent equivalence interval lies inside ±δ (`../references/claim-grading-cases.md` §5).
- Reviewer degrees of freedom in the Section 3b diagnostics (`../references/construction-validity.md`): `stacked` rows without their parents, selective reporting within a `perturbation_group`, added controls that are post-treatment or contemporaneous and not annotated, nested subsamples, exclusions of several units without paired interactions, inflated standard errors called a collapse, and a variant the table shows as not tested that a finding describes as stable or as having moved. Check the two labels that decide what a row counts for: a `rebuttal` label on a row that perturbs the estimate the claim needs, which would keep its result out of the grade whichever way it came out; and a recorded case that its own interval contradicts or, where `matters:` is given in words, does not bear out. Apply these symmetrically, without softening a real bug.
- A claim misquoted or stripped of its qualifier; an author's justification or disclosure treated as an omission or as the review's discovery.
- A hedged conditional estimate graded as a formal bound (`claim-grading-cases.md` §2); a conjecture graded as an assertion (§1); a measurement or an interpretation graded for lacking identification (§§3, 6).
- A descriptive share from the chain map, or an untested alternative story, treated as a `tested` break.

### Errors in the authors' favour

- A lower evidentiary bar: the wrong inference level, an uninformative test, inference borrowed from another specification.
- An unbounded weak-instrument-robust set, or an insignificant first stage, carrying a causal sign or magnitude. Decode carefully: inverted bounds or an infinite standard error mean an unbounded set whose accepted values lie outside the printed endpoints, so check where zero falls. If zero lies in the rejected gap, the test rejects no effect while fixing neither sign nor size; if not, zero is not rejected. Such an estimator is never described as "identified by" its dominant units.
- A claim of equivalence or no effect accepted without a 90 per cent interval set against a threshold that was sourced and fixed before the interval was computed (`claim-grading-cases.md` §5).
- Concessions softened from one specification to the next; adverse results in the logs that the review omitted.
- A variant recorded *stable*, and counted as a passed check, on which the effect is lost as Rule 8 defines it (`../SKILL.md`); the packet flags the rows whose estimates show it.
- A stack that moved, set aside because no single component moved: it is judged like any other variant, and counts against the claim where each component is at least as defensible as the baseline (`../references/construction-validity.md`).
- A `holds` row whose `test:` names only checks the claim did not pass: an undecided or adverse row, a `rebuttal` row, or a plain reproduction of the printed estimate.
- Wording of `holds` or `narrower` more generous than the evidence; a finding buried under minor rows; a rescue that carries the same defect as the thing it rescues; a break in the chain that no single report shows (`ADD`).

### Traps in both directions

A descriptive share is not causal importance. A proxy that is sensitive to a threshold is not "exact". A ratio of point estimates is not a bound. Equal numbers are not the same quantity. Fixing the inference does not fix the weighting. One adverse or significant draw needs the denominator of its family. An error is not fabrication: intent needs documentary evidence.

## Calculations the review built

For each calculation the review built that a finding rests on, state from the paper and the deposit what it must satisfy *before* opening the review's script (the packet's row for the calculation says what it is meant to estimate, which you need in order to know what to require, and is read first), and save the list as `work/challenge/<group>/requirements-<finding id>.md` before you open it, so that the order can be seen afterwards (one list for a calculation that several findings share, named for the first of them). Then rebuild it and mark each requirement `met` or `failed`, where it is met for one use the review makes of the calculation and not for another, `failed` with the use named (`../references/construction-validity.md`: sample loss, post-treatment over-control, one-sided screens, sensitivity of the construction, reconciliation with the printed N, resampling consistent with assignment). Scrutinize rescues and kills alike. Record for each one whether the review's files name it as the review's calculation and not the paper's, and which way it cuts: whether it strengthens or weakens the paper's claim.

## Output: `review/challenge-REPORT.md`

If file writes are barred, return the full report text for the coordinator to save unchanged.

- **Header:** the scope of the evidence under test (packet path and counts; do not paste the packet), what each PDF's title page shows it to be (rule 4), the files read, and the pages of the paper read.
- **(a) Claim rulings:** for each claim `STANDS`, `STANDS WITH CHANGES`, or `WRONG`, with the substance in both directions and what survives. No severity.
- **(b) Element table:** `# | element (verbatim) | direction (against/for) | ruling | ground (evidence / reading / reasoning / fit / reply) | evidence | proposed wording`. `direction` is which way the element's conclusion cuts for the paper, not which way its numbers lean or the review erred (`neutral` where it cuts neither way; a point about a work the paper disputes is entered by what it does to the paper's own claim). A heading that overstates a sound text or calculation is `STANDS WITH CHANGES`, and is not a failed requirement of the calculation. Restatements share one row, which names each of them, unless they are ruled differently.
- **(c) Strongest case** for and against the authors, point by point, with the paper's own answers and their pages.
- **(d) Not tested:** every finding you neither rebuilt nor tested for soundness, per row, and why.
- **(e) Adverse results:** every result in your logs that cuts against the authors (`script:line`), used or not.
- **(f) Calculations the review built:** requirements met and failed, attribution, and direction.
- **(g) Counts:** element rulings by direction and ruling, counting rows of the element table and giving beside the total the number of packet findings those rows cover; claim rulings from (a); requirements met and failed.
- **(h) The whole argument** (the owning group, or an unsplit challenge): the kind of argument and whether the review's tests fit it; whether the chain map applies and its findings follow; contradictions and double counting between findings; and which finding removes most from the paper's main claims, with the reason it outranks the next.

Findings only; no narration of procedure.
