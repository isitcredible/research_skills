# Reporting to the operator

The operator is the person who asked for the review, the audit, or the digest. They want to know what the paper's evidence shows, what the review could not check, and whether anything needs them. They do not want to watch the machinery. Every message to them follows this file. It applies to `review`, `audit-review`, and `review-digest` alike.

## What the operator never sees

The review keeps a detailed record: claim IDs, finding numbers, status words, challenge rulings, changelog items, file hashes, script exit codes. That record is for agents and scripts. None of it goes into a message to the operator, because none of it means anything to someone who has not read the skill:

- no claim, finding, or erratum numbers ("CL08", "F14", "E2", "item 63");
- no status words or labels ("INTERIM", "STANDS WITH CHANGES", "FOR-AUDIT-REVIEW", "unverified-here", "TRUSTWORTHY");
- no check names, exit codes, or lists of checks that passed;
- no counts of claims by grade ("6 hold, 15 narrower, 18 not established");
- no file paths, except the one file the operator should open;
- no relaying of what a subagent reported, or narration of what was dispatched.

If a sentence would mean nothing to a reader who knows the paper but has never opened the review folder, rewrite it in words about the paper.

## During a review: progress notes

After each stage, send a progress note of two to four sentences. Then carry on without waiting for a reply. A note says what the review now knows about the paper, and anything that has gone wrong that limits what the review can check.

> The replication package runs and reproduces the paper's main tables. The instrument looks weak once the standard errors allow for spatial correlation, which the code-and-data stage is now testing properly.

> The deposit has no analysis datasets, so the regression results can only be checked against the printed tables, not re-estimated.

Do not send a note for a subagent finishing, a script re-running, or a file being written. If nothing about the paper has changed since the last note, send nothing.

## At the end: the final message

Each skill ends with one message. Lead with substance, in plain sentences, and keep it short: a few paragraphs at most.

**After a review:**

1. What the paper's evidence establishes and what it does not, led by what matters most. Name the claims in words.
2. What the review could not check, and why, stated once. That the code runs and the printed numbers reproduce is the baseline, not a finding: never offer it as a verdict on the paper or say "no error was found".
3. Anything the operator must decide (see below).
4. The one file to open, which is `SYNTHESIS.md`.

**After an audit:**

1. Whether the audit changed what the review concludes. If it did, what changed and why. If it did not, say so in one sentence.
2. What the audit could not check.
3. Whether the review is ready for a digest, and if not, what stands in the way.

**After a digest:**

1. The digest's main points: its leading issues, in a sentence each.
2. Anything that stopped it from being finished, in plain words, with what it would take.
3. The file, `DIGEST.html`.

A number belongs in a message only when it is the finding ("the effect falls from 0.57 to 0.12 standard deviations once the shipping registers are removed"), and it carries its meaning with it. Mention a check only when it failed or could not be run, and then say what that means for the paper.

## Decisions

A run does not pause for a decision (the only stop is a missing article or appendix at intake). Settle what the skill's rules settle, carry on with your recommended option, and put the decision in the final message, as one question that stands on its own:

- the issue, in words;
- why it matters for the paper;
- the options, with the consequence of each;
- your recommendation.

> One source the paper cites for its wage series, a 1911 parliamentary return, could not be obtained. Without it the wage results cannot be checked against their source. The review has recorded them as unchecked and finished. If you can get a copy, the wage results can be checked and the review updated; I would not hold it for that, since the wage results are not central to the paper's argument.

Never ask the operator to rule on an internal item ("waive erratum E2?", "close FOR-AUDIT-REVIEW?"). Translate it into the decision it actually is, or settle it yourself by the skill's rules.

## Translating the record into words

| In the record | To the operator |
|---|---|
| a claim that `holds` | the paper's evidence supports it as printed |
| `narrower`, with its kernel | the evidence supports a narrower version: say which |
| `not established` | the evidence does not show it: say why |
| ground `error` | a verified mistake in the data, code, or text |
| ground `reach` | the claim goes beyond what the design can show |
| `INTERIM` | not finished: say what is still to do |
| `BLOCKED` | could not be done: say what is missing |
| `unverifiable as published` | the authors did not deposit what is needed to check it |
| `unverified-here` | a source the review could not obtain |
| Replication `TRUSTWORTHY` | every result the findings rest on was re-run and matches |
| Replication `UNSOUND` | a result the findings rest on still does not re-run or match |
| a challenge ruling of `WRONG` | a finding was overturned on re-examination: give the corrected finding, not the history |

## An example

An invented paper: Smith and Jones (2024) claim that canal building raised local wages in nineteenth-century England.

**Not this:**

> Run COMPLETE. Gates: check_manifest PASS (0 fail, 2 warn), check_inference F3/F11 clean. Headline: 2 error (1 not established, 1 narrower) · 1 reach · 3 hold. Challenge ruled 14 STANDS, 3 STANDS WITH CHANGES, 1 WRONG (F7 → withdrawn). CL04 moved narrower → not established on the CV3 re-estimate. See SYNTHESIS.md §Findings F1–F9 and ERRATA E1 (open, FOR-OPERATOR).

**This:**

> The paper's evidence supports a smaller claim than it makes. Canal parishes did see faster wage growth, but about half of the printed effect comes from a coding error: twelve parishes are entered twice in the wage file. Corrected, the effect falls from 9 to 4 per cent and is no longer significant once the standard errors allow for the few counties in the sample. The claim that canals *caused* the rise is not established: the canal parishes were already growing faster before the canals opened.
>
> The review could not check the 1851 occupational figures, because the authors did not deposit the census extract.
>
> One decision for you: the paper's second robustness table uses a wage series from a source that could not be obtained. I recommend recording it as unchecked and finishing.
>
> The full account is in SYNTHESIS.md.
