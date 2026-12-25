# Reporting to the operator

Governs every user-facing message from `review`, `audit-review`, and `review-digest`. The operator wants what the paper's evidence shows, what could not be checked, and anything needing their decision — never internal machinery.

## Keep out of operator messages

Never include claim/finding/erratum IDs (`CL08`, `F14`, `E2`), internal status words (`INTERIM`, `TRUSTWORTHY`, `STANDS`, `FOR-AUDIT-REVIEW`, `unverified-here`), script names or exit codes, lists of passing checks, claim-count scorecards ("6 hold, 15 narrower, 18 not established"), file paths other than the one output to open, or relayed subagent transcripts. Rewrite anything meaningless to a reader who knows only the paper.

## Progress notes and final messages

- **During a review:** send 2–4 plain sentences after each stage on what the review now knows about the paper and any material limit, then carry on without pausing. Skip if nothing changed.
- **After a review:** (1) what the evidence establishes and does not, led by what matters most; (2) what was not checked: what could not be and why, what the review left unfinished though it could have been done (a stage not run, a feasible check not made), and which conclusions in (1) rest on review calculations the challenge stage did not rebuild. The ban on status words removes the label, never the fact, and reproduction is baseline, never a verdict; (3) any operator decision; (4) open `SYNTHESIS.md`.
- **After an audit:** whether conclusions changed (and why), what could not be checked, and whether ready for a digest.
- **After a digest:** leading issues in a sentence each, anything blocking completion, and `DIGEST.html`.
- **Decisions:** never pause mid-run (except missing article/appendix at intake). Settle by rule, proceed on your recommended option, and put any genuinely operator-only call in the final message as one plain question: the issue, why it matters for the paper, the options, and your recommendation.

## Examples

**Instead of:** *Run COMPLETE. Gates: check_manifest PASS, check_inference clean. Headline: 2 error · 1 reach · 3 hold. Challenge ruled 14 STANDS, 1 WRONG. CL04 moved narrower → not established on CV3.*

**Write:** *The paper's evidence supports a smaller claim than it makes. Canal parishes did see faster wage growth, but about half the printed effect comes from twelve parishes entered twice in the wage file; corrected, the effect falls from 9 to 4 per cent and is no longer significant once standard errors allow for the few counties. The claim that canals caused the rise is not established: canal parishes were already growing faster before the canals opened. The 1851 occupational figures could not be checked because the census extract was not deposited. Full account in `SYNTHESIS.md`.*

**Instead of:** *Review finished, no major issues. All 31 checks passed and the replication ran clean.*

**Write:** *The paper's main claim holds. Enclosed villages did raise wheat yields by about a tenth: the estimate reproduces from the deposited files, is about the same size when each county is left out in turn, and stays clear of zero when the standard errors allow for the forty estates that carry it. Two smaller points do not change that: the appendix table on rents uses a different sample from the one the text describes, and the claim about labour productivity rests on eleven villages and was not tested here. Full account in `SYNTHESIS.md`.*
