# Making a replication package fast

How to build the fast copy the code-and-data stage runs in place of the deposit. The
stage says what the copy must pass (it reproduces the printed results or the
deposit's shipped outputs); this file is
the catalogue of where the time goes and what to put in its place. Every pattern
below has cost a live run hours or a night.

The rule throughout: change how a number is computed, never what is computed. Same
sample, specification, estimator, variance estimator, resampling level and number of
replications. Anything else is a variant (review rule 6), not a speed repair.

## Find the hot spot before rewriting

- Time each script on a slice, or for one pass of its main loop (one regression, one
  bootstrap draw, one placebo), and multiply by the loop counts read from the code.
  Stata: `timer on/off`, `set rmsg on`. R: `system.time()`, `Rprof()` or `profvis`.
  Python: `cProfile`, `time.perf_counter()`.
- Record peak memory on the same slice and scale it. A process that the kernel kills
  for memory late in a run wastes the whole run; size it before launching.
- Fix every inefficiency you find, starting with the calls that carry the time.
  Rewrite freely, in another language if that is faster (for Stata or MATLAB, use
  the `code-translator` skill); what has to stay fixed is what is computed, not how.

## Swapping an estimator

Rewrite the scripts directly, or, where the slow command is called from many places,
use a wrapper with
the same name and syntax as the slow command, placed first on the search path
(Stata: a `reghdfe.ado` in a directory added with `adopath ++` at the top of the
driver; R: a function of the same name defined before the script is sourced), which
calls the fast implementation and returns results in the same form (`e()` scalars and
matrices, the same coefficient names, the same stored objects).

- **Fail loud on options the wrapper does not implement.** A wrapper that silently
  passes through an option it ignores (a `residuals()`, an unusual `vce()`, a
  `groupvar()`) produces wrong numbers that look right. Stop with a message naming the
  option, and run that call with the original command.
- **Parametrisation differences are not discrepancies, but say so.** Two HDFE
  implementations can report different constants (mean-adjusted against base
  category) while every slope agrees to machine precision. Where the constant is
  printed or read downstream, reproduce the authors' parametrisation.
- **Thread counts.** Fast HDFE and bootstrap libraries often take every core by
  default and ignore the usual environment variables. Cap them (`threads()`, CPU
  affinity with `taskset`, `setFixest_nthreads()`), or several jobs on one machine
  will thrash.

## Catalogue

| Slow pattern | Fast replacement | Check |
|---|---|---|
| `reghdfe` with many absorbed effects or slopes on a large panel (minutes to an hour per call) | `fixest::feols` in R, `pyfixest` in Python, or a faster HDFE command in Stata; the `code-translator` skill's mapping table gives the small-sample and singleton conventions | Printed or shipped coefficients, SEs and N |
| A bootstrap whose statistic refits a full model object (`lm`, `glm`, `regress`) every draw | Precompute the model matrix once; refit with `qr.coef(qr(X[i, ]), y[i])`, `lm.fit`, or `.lm.fit`; in Stata, `mata` on the kept sample | Same B and resampling unit; distributions compared, not draws |
| A bootstrap of a difference in means or proportions, called in a loop | Vectorized resampling (a matrix of indices, or multinomial counts per unit, which give the same distribution); report the analytic SE beside it as a sanity check | Distribution and interval endpoints against the original routine |
| Retry loops: when a bootstrap or its interval fails, lower B or add draws and rerun the whole thing | Keep the authors' retry rule in the fast copy, since the rule decides which draws enter the interval and so is part of what is computed; speed up the draws themselves and log each failure (count and share). The run-once interval on the finite draws, which the code-and-data stage's resampling audit requires, goes beside it as a labelled variant | Distribution and interval endpoints against the original routine; the failure count is reported, because it is information about the original, which hid it |
| Independent iterations (distances, thresholds, subsamples, placebo units) run serially | Run them in parallel (`parallel::mclapply` or `future` with L'Ecuyer streams; `joblib`; Stata jobs launched side by side), seeded per worker | Outputs identical for deterministic steps; distributions for stochastic ones |
| Data read, reshaped or merged inside a loop | Do it once before the loop and cache the result | Byte-identical intermediate |
| `read.csv` or `pd.read_csv` defaults on files of hundreds of megabytes | `data.table::fread`, `pyarrow` or explicit column types; read only the columns used | Row count, column types and a checksum of the used columns |
| Objects grown in a loop (`rbind`, `append`, `c()`) | Preallocate, or collect in a list and bind once | Identical result |
| `preserve`/`restore`, `estimates save` or graph export inside every iteration | Move outside the loop, or drop where nothing reads the output | Identical stored results |
| Deprecated simulation wrappers (Zelig and similar) | Direct draws from the coefficient distribution (`MASS::mvrnorm(n, coef, vcov)`) with the same number of simulations | Quantities of interest by distribution |
| Row-wise `apply` over a data frame | Vectorized column operations or a grouped operation | Identical result |
| A memory-heavy step that dies late | Keep only needed columns and rows before the heavy call; one heavy job per machine; check the machine's memory before launching | The step finishes; outputs as above |

## Randomness

- A package with no seed gets one in the fast copy, recorded in `EQUIVALENCE.md`.
  The printed numbers were one unseeded draw, so a printed stochastic number is
  compared with the range of seeded runs (the code-and-data stage's rule for an
  unseeded number), not with a single draw.
- Parallel streams do not reproduce serial draws even with the same seed, so a seeded
  original and its parallel rewrite are compared by distribution, never draw by draw.

## Defects travel with the code

A bug found while rewriting stays in the fast copy, so that its output matches the
authors'. Fix it in a separate, labelled variant built as rule 6 requires, and record
it as a finding. A faster routine that happens to compute the interval correctly
where the original did not (an order-statistic index taken as a bound, say) has
silently repaired a defect and hidden it: reproduce the original's output first, then
add the corrected column beside it.
