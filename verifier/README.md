# 18772 · Verifier — independent black-box acceptance

## Use

```bash
export PATH="$HOME/.local/bin:$HOME/.local/toolchain/node-v22.24.0-linux-x64/bin:$HOME/.local/bin:$PATH"
cd ~/b2_20261226/18772
python3 verifier/run_workspace.py --workspace <path-to-candidate-workspace> --report reports/<name>.json
# optional: --skip-ui   --screenshots-dir renders/<name>
# direct against an already-running fresh server:
python3 verifier/verify.py --base-url http://127.0.0.1:8080 --report /tmp/out.json
```

`run_workspace.py` runs `mvn -q -DskipTests package`, finds the runnable jar, launches it on a free random port, waits for `/api/health`, runs `verify.py`, prints the TAP-like PASS/FAIL transcript, writes JSON including `workspace`,`port`,`build_seconds`, terminates the JVM. It requires Java17 + Maven3.9.9 and Python Playwright Chromium on the delivered VM. `verify.py --skip-ui` only needs stdlib HTTP (but default runs full API+UI).

## Independence

- `verify.py` imports only stdlib + (inside ui_suite) `playwright.sync_api`. **No imports of application code**, no Java class/method inspection. Oracle values are hand-derived from PROBLEM.md; candidate gets fresh state via new JVM/random port. 
- API checks use stdlib `urllib.request` including real 24-thread concurrent POSTs. UI checks use real Chromium160 headless viewport1440×1000, real date input fill/change, native `<select>`/`fill`/click, DOM text reads, pageerror/console error capture. No calling Vue internal hooks.
- It returns exit0 only when all 41 checks pass. JSON has per-check group/name/passed/detail, so failures are inspectable.
- **41 checks** = 32 API + 9 UI. Full matrix and rationale: `REPORT.md`.

## Files

- `verify.py` — oracle and checks.
- `run_workspace.py` — build/boot/run/stop harness.
- `REPORT.md` — independent design review, coverage, 4-variant results, escape analysis, limits.
- `variants/alternative/StudioService.java` — correct alternate implementation (explicit ReentrantLock + BigDecimal; no `synchronized`) that gets41/41.
- `variants/incomplete_ui_stale/app.js` — original frontend used with corrected backend; gets39/41 (catches missing ledger reload after booking/cancel).
- `variants/README.md` — how to reconstruct variants in a temp copy of the reference workspace.
- `../reports/` — VM raw reports/logs for initial/reference/alternative/incomplete.
- `../renders/` — real UI screenshots.
