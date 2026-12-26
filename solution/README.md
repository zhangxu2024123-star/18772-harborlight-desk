# 18772 · Reference solution — Harborlight Studio Desk

This directory contains the worked answer. `workspace/` is the complete corrected project (runnable with the same commands as `../initial/`). `reference.patch` is a `git apply` compatible LF unified diff against the pristine `../initial/` tree; it changes only two files.

```bash
# from an untouched copy of initial/
git apply --check ../solution/reference.patch       # clean on delivered initial
git apply ../solution/reference.patch
# or just use solution/workspace/
```

## Root causes fixed

### A. Backend `StudioService.java`
1. **Pricing truncation** — legacy `hourlyRateCents * (durationMinutes / 60)` dropped every half-hour remainder and priced 30-minute bookings at €0. Replaced by `hourlyRateCents * halfHours / 2` where `halfHours = (end-start)/30` (all room rates are even cents so exact integer cents: annex 1.5h 6300, loft 2.5h 17000, kiln 0.5h 1750).
2. **Overlap used closed intervals** — `a1 <= b2 && b1 <= a2` rejected legal back-to-back windows at a shared boundary. Half-open `[start,end)` means conflict only when `a1 < b2 && b1 < a2`.
3. **Cancelled rows still blocked** — conflict scan did not filter status. Now only `CONFIRMED` rows can conflict; cancelled rows stay auditable but release their slot.
4. **Cancellation charged no fee** — legacy returned full price. Policy is `fee = min(price, 50 + ceil(price*15/100))`, `refund = price - fee`; tested with annex €42 → fee680/refund3520, kiln €17.50 → fee313/refund1437, loft €102 → fee1580/refund8620. Second cancel stays 409 `ALREADY_CANCELLED`.
5. **Ledger mixed cancelled into confirmed** — report now only adds `CONFIRMED` rows to confirmedCount/Minutes/Revenue, only `CANCELLED` rows to cancelledCount/fees/refunds, and `netRevenueCents = confirmedRevenueCents + cancellationFeesCents`. Seed becomes 4 / 390 / 31800 / 1 / 313 / 1437 / 32113.
6. **Race on create** — original check-then-act between conflict scan and map put was unprotected and included a 35ms legacy settle sleep that amplified the window. Reference makes `create` (and all shared-state read/cancel/report methods) `synchronized` on the single service instance and removes the artificial sleep. Under the verifier's 24 concurrent same-slot POSTs exactly one gets201 and 23 get409; no 500/duplicate. No test-only/hardcoded date logic.
7. **Vue `static/app.js`** — after a successful create the old handler awaited only `loadReservations()`, and after cancel likewise. Added `await this.loadReport()` in both paths so the Day Ledger refreshes without a reload. Existing toast/list/error behavior and date-change reload kept. This is the separate "page↔API linkage" defect; a backend-only fix fails the UI checks.

## Alternative correct implementation (passes verifier)

`../verifier/variants/alternative/StudioService.java` replaces every `synchronized` method with an explicit `ReentrantLock` gate + lambda helper and computes price/fee with `java.math.BigDecimal` + `RoundingMode.HALF_UP/CEILING`. Same external behavior, different implementation; `reports/alternative.json` = **41/41**. Verifier reads only HTTP and browser DOM, not class names/method modifiers.

## Incomplete fix (must fail)

`../verifier/variants/incomplete_ui_stale/app.js` is the original frontend used with the fully corrected backend. `reports/incomplete_ui_stale.json` = **39/41**, failing exactly the two "WITHOUT reload, ledger refreshes" checks after booking/cancel. This demonstrates the verifier catches a partial fix.

## Files changed vs initial
- `src/main/java/com/harborlight/desk/StudioService.java`
- `src/main/resources/static/app.js`
Nothing else. Vendor/runtime/pom/UI template/CSS/seed data unchanged. No compiled jars or metadata are shipped in the source reference (target absent).
