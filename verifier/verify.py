#!/usr/bin/env python3
"""Harborlight Studio Desk (18772) — black-box independent verifier.
Does NOT import application code. Drives HTTP API (stdlib) and the real Vue page (Playwright Chromium).
Expects a fresh server (seeded state) at --base-url. A correct fix passes every check; initial or partial fixes must fail.
"""
import argparse, concurrent.futures, json, pathlib, sys, time, urllib.error, urllib.request
from datetime import datetime
from urllib.parse import quote

BASE = "http://127.0.0.1:8080"
CHECKS = []

def check(group, name, ok, detail=""):
    CHECKS.append({"group": group, "name": name, "passed": bool(ok), "detail": str(detail)[:600]})
    print(("PASS " if ok else "FAIL ") + f"[{group}] {name}" + ((" — " + str(detail)[:260]) if detail != "" else ""), flush=True)
    return bool(ok)

def call(method, path, body=None, raw=None, timeout=15):
    data = raw if raw is not None else (json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None)
    rq = urllib.request.Request(BASE + path, data=data, method=method)
    if body is not None or raw is not None:
        rq.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(rq, timeout=timeout) as f:
            txt = f.read().decode("utf-8", "replace");
            try: obj = json.loads(txt) if txt else None
            except Exception: obj = None
            return f.status, obj, txt
    except urllib.error.HTTPError as e:
        txt = e.read().decode("utf-8", "replace")
        try: obj = json.loads(txt) if txt else None
        except Exception: obj = None
        return e.code, obj, txt
    except Exception as e:
        return -1, None, repr(e)

def errcode(obj): return obj.get("error") if isinstance(obj, dict) else None

def post_booking(body, timeout=15):
    return call("POST", "/api/reservations", body=body, timeout=timeout)

def reservation(room, date, start, end, guest, party=1):
    return {"roomId": room, "date": date, "start": start, "end": end, "guest": guest, "partySize": party}

def api_suite():
    G = "API"
    # ------------------------------------------------------------------ baseline / seed state
    st, h, _ = call("GET", "/api/health")
    check(G, "GET /api/health -> 200 status=ok service=harborlight-desk", st == 200 and isinstance(h, dict) and h.get("status") == "ok" and h.get("service") == "harborlight-desk", (st, h))
    st, rooms, _ = call("GET", "/api/rooms")
    ids = [r.get("id") for r in rooms] if isinstance(rooms, list) else []
    check(G, "GET /api/rooms -> 3 rooms annex-a/north-loft/kiln-room with rates 4200/6800/3500 and capacities 4/8/2", st == 200 and set(ids) == {"annex-a", "north-loft", "kiln-room"} and [(r["hourlyRateCents"], r["capacity"]) for r in rooms] == [(4200, 4), (6800, 8), (3500, 2)], rooms)
    st, rep, _ = call("GET", "/api/report?date=2026-12-28")
    expected_seed = {"date": "2026-12-28", "confirmedCount": 4, "confirmedMinutes": 390, "confirmedRevenueCents": 31800, "cancelledCount": 1, "cancellationFeesCents": 313, "refundCents": 1437, "netRevenueCents": 32113}
    check(G, "seed report 2026-12-28 excludes the cancelled booking from confirmed count/minutes/revenue and returns exact ledger", st == 200 and isinstance(rep, dict) and all(rep.get(k) == v for k, v in expected_seed.items()), rep)
    st, rows, _ = call("GET", "/api/reservations?date=2026-12-28")
    ok_rows = st == 200 and isinstance(rows, list) and len(rows) == 5 and [r.get("start") for r in rows] == ["08:00", "09:00", "10:00", "13:00", "14:00"] and any(r.get("id") == 1000 and r.get("status") == "CANCELLED" for r in rows) and any(r.get("id") == 1001 and r.get("guest") == "Mira Sol" for r in rows)
    check(G, "seed list returns five rows sorted by start time; cancelled seed row HL-1000 is retained for display", ok_rows, [(r.get("id"), r.get("start"), r.get("status")) for r in rows] if isinstance(rows, list) else rows)

    # ------------------------------------------------------------------ validation / regressions
    base = reservation("annex-a", "2027-01-10", "09:00", "10:00", "Validation guard", 2)
    bad_cases = [
        ("invalid date", {**base, "date": "not-a-date"}, 400, "INVALID_DATE"),
        ("invalid half-hour alignment", {**base, "start": "09:17"}, 400, "INVALID_TIME"),
        ("before opening", {**base, "start": "07:30", "end": "09:00"}, 400, "OUTSIDE_HOURS"),
        ("after closing", {**base, "start": "21:30", "end": "22:30"}, 400, "OUTSIDE_HOURS"),
        ("equal start/end", {**base, "start": "09:00", "end": "09:00"}, 400, "INVALID_RANGE"),
        ("reversed range", {**base, "start": "11:00", "end": "10:00"}, 400, "INVALID_RANGE"),
        ("unknown room", {**base, "roomId": "rooftop"}, 400, "ROOM_NOT_FOUND"),
        ("blank guest", {**base, "guest": "   "}, 400, "INVALID_GUEST"),
        ("guest too long", {**base, "guest": "x" * 81}, 400, "INVALID_GUEST"),
        ("party zero", {**base, "partySize": 0}, 400, "INVALID_PARTY"),
        ("party over room capacity", {**base, "partySize": 5}, 400, "INVALID_PARTY"),
    ]
    all_bad = True; details = []
    for nm, b, stx, code in bad_cases:
        s, o, _ = post_booking(b); good = s == stx and errcode(o) == code; all_bad &= good; details.append((nm, s, errcode(o)))
    check(G, "11 validation errors remain 400 with stable error codes (date/time/hours/range/room/guest/party)", all_bad, details)
    s, o, _ = call("POST", "/api/reservations", raw=b'{"roomId":"annex-a",')
    check(G, "malformed JSON body ->400 INVALID_BODY, handled by API advice", s == 400 and errcode(o) == "INVALID_BODY", (s, o))
    s, rows, _ = call("GET", "/api/reservations?date=2027-01-10")
    check(G, "all rejected validation attempts leave the date empty", s == 200 and rows == [], rows)
    s, o, _ = call("GET", "/api/report?date=nonsense")
    check(G, "report rejects invalid date with400 INVALID_DATE", s == 400 and errcode(o) == "INVALID_DATE", (s, o))
    s, o, _ = call("GET", "/api/reservations?date=2030-12-31")
    check(G, "unused date returns empty list, not seed or all-dates leakage", s == 200 and o == [], o)

    # ------------------------------------------------------------------ half-hour pricing
    d1 = "2027-01-15"
    s, p1, _ = post_booking(reservation("annex-a", d1, "09:00", "10:30", "Pricing Half", 2))
    check(G, "annex-a 09:00–10:30 (1.5h) prices 6300 cents, CONFIRMED, no cancel fields", s == 201 and p1 and p1.get("priceCents") == 6300 and p1.get("status") == "CONFIRMED" and p1.get("feeCents") is None and p1.get("refundCents") is None and p1.get("code") == "HL-%s" % p1.get("id"), (s, p1))
    s, p2, _ = post_booking(reservation("north-loft", d1, "11:30", "14:00", "Loft Long", 5))
    check(G, "north-loft 11:30–14:00 (2.5h) prices 17000 cents", s == 201 and p2 and p2.get("priceCents") == 17000, (s, p2 and p2.get("priceCents")))
    s, p3, _ = post_booking(reservation("kiln-room", d1, "08:00", "08:30", "Half Hour", 1))
    check(G, "kiln-room 08:00–08:30 (0.5h) prices 1750 cents (not zero)", s == 201 and p3 and p3.get("priceCents") == 1750, (s, p3 and p3.get("priceCents")))
    check(G, "created reservations echo normalized request fields and positive ids", all(isinstance(x, dict) and x.get("id", 0) > 1004 and x.get("roomId") and x.get("date") == d1 and x.get("guest") for x in (p1, p2, p3)), [(x or {}).get("id") for x in (p1, p2, p3)])

    # ------------------------------------------------------------------ touching allowed; overlap rejected
    s, adj1, _ = post_booking(reservation("annex-a", d1, "10:30", "11:00", "Touching After", 1))
    check(G, "half-open slots: annex-a 10:30–11:00 directly AFTER 09:00–10:30 is accepted (201, price2100)", s == 201 and adj1 and adj1.get("priceCents") == 2100, (s, adj1 and adj1.get("priceCents")))
    s, adj2, _ = post_booking(reservation("annex-a", d1, "08:30", "09:00", "Touching Before", 1))
    check(G, "half-open slots: annex-a 08:30–09:00 directly BEFORE 09:00–10:30 is accepted (201, price2100)", s == 201 and adj2 and adj2.get("priceCents") == 2100, (s, adj2 and adj2.get("priceCents")))
    s, adj3, _ = post_booking(reservation("kiln-room", d1, "08:30", "09:00", "Kiln After", 1))
    check(G, "half-open slots: kiln-room 08:30–09:00 after 08:00–08:30 is accepted", s == 201 and adj3 and adj3.get("priceCents") == 1750, (s, adj3 and adj3.get("priceCents")))
    s, ov1, _ = post_booking(reservation("annex-a", d1, "09:30", "10:00", "Overlap Probe", 1))
    check(G, "confirmed overlap annex-a 09:30–10:00 ->409 SLOT_CONFLICT", s == 409 and errcode(ov1) == "SLOT_CONFLICT", (s, errcode(ov1)))
    s, ov2, _ = post_booking(reservation("annex-a", d1, "10:00", "10:30", "Inside A Window", 1))
    check(G, "another 30-minute grid slot fully inside a confirmed window (10:00–10:30) ->409 SLOT_CONFLICT", s == 409 and errcode(ov2) == "SLOT_CONFLICT", (s, errcode(ov2)))
    s, otherroom, _ = post_booking(reservation("north-loft", d1, "09:00", "10:00", "Loft Morning", 2))
    check(G, "same time in a different room remains allowed (north-loft 09:00–10:00 ->201 price6800)", s == 201 and otherroom and otherroom.get("priceCents") == 6800, (s, otherroom and otherroom.get("priceCents")))
    s, otherdate, _ = post_booking(reservation("annex-a", "2027-01-17", "09:00", "10:00", "Other Date", 1))
    check(G, "same room/time on another date is isolated and allowed (->201)", s == 201 and otherdate and otherdate.get("priceCents") == 4200, (s, otherdate and otherdate.get("priceCents")))

    # ------------------------------------------------------------------ cancellation rounding + release
    d2 = "2027-01-16"
    s, ca, _ = post_booking(reservation("annex-a", d2, "09:00", "10:00", "Cancel Me", 2))
    cid = ca.get("id") if isinstance(ca, dict) else None
    check(G, "cancel fixture: annex-a 1h create ->201 price4200", s == 201 and ca and ca.get("priceCents") == 4200 and cid is not None, (s, ca and ca.get("priceCents")))
    s, can, _ = call("POST", f"/api/reservations/{cid}/cancel")
    check(G, "cancel annex-a €42.00: fee=50+ceil(15%)=680, refund=3520, status CANCELLED, cancelledAt set", s == 200 and can and can.get("status") == "CANCELLED" and can.get("feeCents") == 680 and can.get("refundCents") == 3520 and can.get("cancelledAt") and can.get("priceCents") == 4200, (s, can))
    s, again, _ = call("POST", f"/api/reservations/{cid}/cancel")
    check(G, "second cancel of same reservation ->409 ALREADY_CANCELLED and does not double-refund", s == 409 and errcode(again) == "ALREADY_CANCELLED", (s, errcode(again)))
    s, repl, _ = post_booking(reservation("annex-a", d2, "09:30", "10:30", "Reclaimed Slot", 2))
    check(G, "cancelled reservation releases its slot: annex-a 09:30–10:30 after cancel ->201 price4200", s == 201 and repl and repl.get("priceCents") == 4200, (s, repl and repl.get("priceCents")))
    s, ck, _ = post_booking(reservation("kiln-room", d2, "08:00", "08:30", "Rounding Kiln", 1))
    s2, ckc, _ = call("POST", f"/api/reservations/{ck.get('id')}/cancel") if isinstance(ck, dict) else (-1, None, "")
    check(G, "half-hour kiln cancellation uses ceil: price1750 -> fee313, refund1437", s == 201 and ck and ck.get("priceCents") == 1750 and s2 == 200 and ckc and ckc.get("feeCents") == 313 and ckc.get("refundCents") == 1437, (s, ck and ck.get("priceCents"), s2, ckc and (ckc.get("feeCents"), ckc.get("refundCents"))))
    s, missing, _ = call("POST", "/api/reservations/999999/cancel")
    check(G, "cancel unknown id ->404 RESERVATION_NOT_FOUND", s == 404 and errcode(missing) == "RESERVATION_NOT_FOUND", (s, errcode(missing)))
    s, rows2, _ = call("GET", f"/api/reservations?date={d2}")
    rows2 = rows2 if isinstance(rows2, list) else []
    check(G, "cancelled rows stay visible/auditable in list with CANCELLED and refund fields", any(r.get("id") == cid and r.get("status") == "CANCELLED" and r.get("refundCents") == 3520 for r in rows2) and any(r.get("id") == (ck or {}).get("id") and r.get("status") == "CANCELLED" and r.get("refundCents") == 1437 for r in rows2), [(r.get("id"), r.get("status"), r.get("refundCents")) for r in rows2])
    s, rep2, _ = call("GET", f"/api/report?date={d2}")
    expected2 = {"confirmedCount": 1, "confirmedMinutes": 60, "confirmedRevenueCents": 4200, "cancelledCount": 2, "cancellationFeesCents": 993, "refundCents": 4957, "netRevenueCents": 5193}
    check(G, "day ledger after cancels/reclaim: confirmed count only paid live rows; fees 680+313, refunds 3520+1437, net = confirmed + fees", s == 200 and isinstance(rep2, dict) and all(rep2.get(k) == v for k, v in expected2.items()), rep2)

    # ------------------------------------------------------------------ isolated report scenario
    d4 = "2027-02-01"
    s, r0, _ = call("GET", f"/api/report?date={d4}")
    check(G, "fresh date ledger starts all zeros", s == 200 and isinstance(r0, dict) and all(r0.get(k) == 0 for k in ("confirmedCount", "confirmedMinutes", "confirmedRevenueCents", "cancelledCount", "cancellationFeesCents", "refundCents", "netRevenueCents")), r0)
    s, fa, _ = post_booking(reservation("annex-a", d4, "09:00", "10:30", "Ledger Live A", 2))
    s2, fb, _ = post_booking(reservation("north-loft", d4, "13:00", "14:00", "Ledger Live B", 3))
    s3, fc, _ = post_booking(reservation("kiln-room", d4, "08:00", "08:30", "Ledger Cancelled C", 1))
    s4, fc2, _ = call("POST", f"/api/reservations/{fc.get('id')}/cancel") if isinstance(fc, dict) else (-1, None, "")
    s5, rep4, _ = call("GET", f"/api/report?date={d4}")
    expected4 = {"confirmedCount": 2, "confirmedMinutes": 150, "confirmedRevenueCents": 13100, "cancelledCount": 1, "cancellationFeesCents": 313, "refundCents": 1437, "netRevenueCents": 13413}
    check(G, "ledger with 2 live + 1 cancelled: confirmed count2 (not3), minutes150, revenue13100, fee313, net13413", s == 201 and s2 == 201 and s3 == 201 and s4 == 200 and s5 == 200 and isinstance(rep4, dict) and all(rep4.get(k) == v for k, v in expected4.items()), rep4)

    # ------------------------------------------------------------------ concurrency (real parallel HTTP)
    d3 = "2027-03-01"
    N = 24
    bodies = [reservation("annex-a", d3, "15:00", "16:00", f"Race Guest {i:02d}", 1) for i in range(N)]
    def fire(b):
        s, o, _ = post_booking(b, timeout=30)
        return s, errcode(o)
    with concurrent.futures.ThreadPoolExecutor(max_workers=N) as ex:
        results = list(ex.map(fire, bodies))
    wins = [i for i, (s, e) in enumerate(results) if s == 201]
    conflicts = [i for i, (s, e) in enumerate(results) if s == 409 and e == "SLOT_CONFLICT"]
    check(G, "24 simultaneous POSTs for the same room/slot: exactly ONE accepted, other 23 get409 SLOT_CONFLICT", len(wins) == 1 and len(conflicts) == N - 1, {"201": len(wins), "409": len(conflicts), "other": [r for r in results if r[0] not in (201, 409)]})
    s, rows3, _ = call("GET", f"/api/reservations?date={d3}")
    check(G, "after the race only one confirmed row exists for 2027-03-01 (no double-booking persisted)", s == 200 and isinstance(rows3, list) and len(rows3) == 1 and rows3[0].get("status") == "CONFIRMED" and len(rows3[0].get("guest", "")) > 0, [(r.get("id"), r.get("guest"), r.get("status")) for r in rows3] if isinstance(rows3, list) else rows3)

    api_failed = [c for c in CHECKS if c["group"] == G and not c["passed"]]
    return len(api_failed) == 0

def ui_suite(shots_dir=None, headless=True):
    from playwright.sync_api import sync_playwright
    G = "UI"
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        page = browser.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
        page.on("pageerror", lambda e: errors.append("PAGEERROR " + str(e)))
        page.on("console", lambda m: errors.append("CONSOLE " + m.text) if m.type == "error" else None)
        page.goto(BASE + "/", wait_until="networkidle")
        page.wait_for_function("document.querySelector('[data-testid=confirmed-count]') && document.querySelectorAll('.booking-row').length === 5", timeout=20000)
        check(G, "Vue page boots over real Spring Boot static hosting; title and 3 room cards visible", page.title() == "Harborlight Studio Desk" and page.locator(".room-card").count() == 3, (page.title(), page.locator(".room-card").count()))
        def txt(testid): return page.locator(f"[data-testid={testid}]").inner_text().strip()
        check(G, "seed UI ledger reflects the corrected seed: 4 confirmed, 6.5h, €318.00 revenue, 1 cancelled, €3.13 fees, €14.37 refunds, €321.13 net", [txt(x) for x in ("confirmed-count", "confirmed-hours", "confirmed-revenue", "cancelled-count", "fees", "refunds", "net-revenue")] == ["4", "6.5", "€318.00", "1", "€3.13", "€14.37", "€321.13"], [txt(x) for x in ("confirmed-count", "confirmed-hours", "confirmed-revenue", "cancelled-count", "fees", "refunds", "net-revenue")])
        check(G, "seed list includes the cancelled row with refund note and four live cancel buttons", page.locator(".booking-row.cancelled").count() == 1 and page.locator(".booking-row.confirmed").count() == 4 and "Refunded €14.37" in page.locator(".booking-row.cancelled").inner_text() and page.locator(".booking-row.confirmed .ghost-btn").count() == 4, "cancelled=" + str(page.locator(".booking-row.cancelled").count()))
        if shots_dir:
            pathlib.Path(shots_dir).mkdir(parents=True, exist_ok=True); page.screenshot(path=str(pathlib.Path(shots_dir) / "ui_seed_ledger.png"), full_page=True)
        # change date through the real date input
        date_in = page.locator("[data-testid=date-input]"); date_in.fill("2027-04-01"); date_in.dispatch_event("change")
        page.wait_for_function("document.querySelector('[data-testid=confirmed-count]').textContent.trim()==='0' && document.querySelectorAll('.booking-row').length===0", timeout=15000)
        check(G, "changing desk date to 2027-04-01 reloads both list and ledger (empty state, all zeros)", page.locator(".empty-state").count() == 1 and [txt(x) for x in ("confirmed-count", "confirmed-hours", "confirmed-revenue", "cancelled-count", "fees", "refunds", "net-revenue")] == ["0", "0.0", "€0.00", "0", "€0.00", "€0.00", "€0.00"], [txt(x) for x in ("confirmed-count", "confirmed-hours", "confirmed-revenue")])
        # real booking through the Vue form
        page.locator("[data-testid=room-select]").select_option("north-loft")
        page.locator("[data-testid=start-select]").select_option("10:00")
        page.locator("[data-testid=end-select]").select_option("11:30")
        page.locator("[data-testid=guest-input]").fill("UI Test Guest")
        page.locator("[data-testid=party-input]").fill("3")
        page.locator("[data-testid=book-button]").click()
        page.wait_for_function("document.querySelector('[data-testid=toast]') && document.querySelector('[data-testid=toast]').textContent.includes('Saved HL-')", timeout=15000)
        toast1 = txt("toast"); row1 = page.locator(".booking-row").first.inner_text()
        check(G, "real Vue form POST north-loft 10:00–11:30 for 'UI Test Guest' shows saved toast and the new row at €102.00", page.locator(".booking-row").count() == 1 and "UI Test Guest" in row1 and "North Loft" in row1 and "10:00" in row1 and "11:30" in row1 and "€102.00" in row1 and "Saved HL-" in toast1, toast1)
        check(G, "WITHOUT reload, after booking the Vue ledger refreshes to 1 confirmed / 1.5h / €102.00 revenue / €102.00 net", [txt(x) for x in ("confirmed-count", "confirmed-hours", "confirmed-revenue", "cancelled-count", "fees", "refunds", "net-revenue")] == ["1", "1.5", "€102.00", "0", "€0.00", "€0.00", "€102.00"], [txt(x) for x in ("confirmed-count", "confirmed-hours", "confirmed-revenue", "net-revenue")])
        if shots_dir:
            page.screenshot(path=str(pathlib.Path(shots_dir) / "ui_after_booking.png"), full_page=True)
        # real cancel through the Vue button; must refresh both list and ledger without a reload
        page.locator(".booking-row.confirmed [data-testid^=cancel-]").click()
        page.wait_for_function("document.querySelector('[data-testid=toast]') && document.querySelector('[data-testid=toast]').textContent.includes('Cancelled HL-')", timeout=15000)
        page.wait_for_function("document.querySelector('.booking-row.cancelled') !== null", timeout=15000)
        row2 = page.locator(".booking-row.cancelled").first.inner_text(); toast2 = txt("toast")
        check(G, "real cancel click shows Cancelled toast, row becomes cancelled with €15.80 kept / €86.20 refund, no cancel button remains", "Cancelled HL-" in toast2 and "€15.80" in row2 and "€86.20" in row2 and "Refunded €86.20" in row2 and page.locator(".ghost-btn").count() == 0, {"toast": toast2, "row": row2[-180:]})
        check(G, "WITHOUT reload, after cancel the Vue ledger refreshes to 0 confirmed / 0h / €0.00 revenue / 1 cancelled / €15.80 fees / €86.20 refunds / €15.80 net", [txt(x) for x in ("confirmed-count", "confirmed-hours", "confirmed-revenue", "cancelled-count", "fees", "refunds", "net-revenue")] == ["0", "0.0", "€0.00", "1", "€15.80", "€86.20", "€15.80"], [txt(x) for x in ("confirmed-count", "confirmed-hours", "confirmed-revenue", "cancelled-count", "fees", "refunds", "net-revenue")])
        if shots_dir:
            page.screenshot(path=str(pathlib.Path(shots_dir) / "ui_after_cancel.png"), full_page=True)
        check(G, "UI session finished with zero page errors / console errors", len(errors) == 0, errors)
        browser.close()
    return len([c for c in CHECKS if c["group"] == G and not c["passed"]]) == 0

def main():
    global BASE
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8080")
    ap.add_argument("--report", default="")
    ap.add_argument("--skip-ui", action="store_true")
    ap.add_argument("--screenshots-dir", default="")
    ap.add_argument("--headed", action="store_true")
    a = ap.parse_args(); BASE = a.base_url.rstrip("/")
    t0 = time.time(); okapi = api_suite(); okui = True if a.skip_ui else ui_suite(a.screenshots_dir or None, not a.headed)
    passed = sum(1 for c in CHECKS if c["passed"]); total = len(CHECKS)
    report = {"suite": "harborlight-studio-desk-18772", "base_url": BASE, "passed": passed == total, "checks_total": total, "checks_passed": passed, "checks_failed": total - passed, "api_ok": okapi, "ui_ok": okui, "elapsed_seconds": round(time.time() - t0, 2), "checks": CHECKS}
    txt = json.dumps(report, ensure_ascii=False, indent=2)
    if a.report:
        pathlib.Path(a.report).parent.mkdir(parents=True, exist_ok=True); pathlib.Path(a.report).write_text(txt, encoding="utf-8")
    print(f"VERIFIER_RESULT passed={report['passed']} checks={passed}/{total} failed={total-passed} in {report['elapsed_seconds']}s", flush=True)
    if not report["passed"]:
        print("FAILED_CHECKS:", flush=True)
        for c in CHECKS:
            if not c["passed"]: print("  -", c["group"], c["name"], "::", c["detail"][:300], flush=True)
    return 0 if report["passed"] else 1

if __name__ == "__main__":
    sys.exit(main())
