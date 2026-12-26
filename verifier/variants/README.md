# Mutant / alternative implementations used to review the verifier

These are review fixtures, not learner starter code.

## alternative (correct, must pass)

Take a temp copy of `../../solution/workspace`, replace `src/main/java/com/harborlight/desk/StudioService.java` with `alternative/StudioService.java`, then run `run_workspace.py`. The alternate uses an explicit `ReentrantLock gate` + `Supplier<T>` helper for all shared-state operations (no `synchronized` keyword remains), and computes price/fee with `BigDecimal` (`HALF_UP` price, `CEILING` fee) instead of integer formulas. External behavior is equivalent. **VM result: 41/41 passed** (`reports/alternative.json`).

## incomplete_ui_stale (incomplete fix, must fail)

Take a temp copy of `../../solution/workspace` and overwrite `src/main/resources/static/app.js` with `incomplete_ui_stale/app.js` (the original frontend that omits ledger reload after create/cancel while backend is fully fixed). **VM result: 39/41, exactly the two no-reload ledger refresh checks fail** (`reports/incomplete_ui_stale.json`). This demonstrates a backend-only / forgotten-front-end-link fix does not pass.

## Initial baseline

`../../initial` itself is the original buggy state: **21/41 pass, 20 fail** (`reports/initial.json`). The verifier transcripts include actual failed values (seed report5/420/33550/33863; half-hour prices4200/13600/0; adjacent slots409; fee0; race multiple accepted; stale UI etc.).

Build evidence for variants is in `../../reports/*.json/.build.log/.server.log/.verify.log`. All are original task code or simple correct alternative; no hardcoded oracle responses.
