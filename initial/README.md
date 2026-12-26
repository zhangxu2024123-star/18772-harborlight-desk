# Harborlight Studio Desk — initial workspace (18772)

Spring Boot **3.3.5** / Java **17** backend + Vue **3.5.48** frontend (vendored global runtime; no npm build) for a small studio room-reservation desk. This is the **buggy starting workspace** for a defect-fix task. Read `../PROBLEM.md` for the reported defects, business rules and acceptance criteria.

## Run

```bash
cd initial
export PATH="$HOME/.local/bin:$PATH"
mvn -q -DskipTests package
java -jar target/harborlight-desk-1.4.0.jar --server.port=8080
# open http://127.0.0.1:8080/   (health: GET /api/health)
```
The Spring Boot app serves the Vue page and `/api/*` from the same origin. No database / external services are required: `StudioService` owns seeded in-memory data (rooms, five demo reservations on `2026-12-28`, one already cancelled). Restarting resets state. Maven dependencies come from the configured Aliyun mirror (`~/.m2/settings.xml` on the delivered VM); Maven Central/npmmirror are the upstream sources. Vue runtime is local in `src/main/resources/static/vendor/vue.global.prod.js` with MIT license file.

## Layout

```
pom.xml
src/main/java/com/harborlight/desk/
  HarborlightApplication.java   Spring Boot entry
  StudioService.java            seeded in-memory domain logic (pricing/overlap/cancel/report/concurrency)
  StudioController.java         REST endpoints + error advice
  ApiException.java, Room.java, Reservation.java
src/main/resources/application.properties
src/main/resources/static/
  index.html                    Vue template (rooms, schedule, booking form, day ledger)
  app.js                        Vue 3 options API frontend (fetch, ledger refresh)
  styles.css                    responsive design system (1440 desktop + <=820 mobile)
  vendor/vue.global.prod.js     Vue 3.5.48 official build (MIT), vendored
  vendor/VUE_LICENSE.md
```
Key endpoints: `GET /api/health`, `GET /api/rooms`, `GET /api/reservations?date=YYYY-MM-DD`, `POST /api/reservations`, `POST /api/reservations/{id}/cancel`, `GET /api/report?date=YYYY-MM-DD`. Error bodies are `{error,message,status}`; errors are meant to remain stable. 

## Seeded demo data (date 2026-12-28)

`HL-1000` kiln 08:00–08:30 Noor Vale **CANCELLED** (already had a €3.13 fee / €14.37 refund), `HL-1001` annex-a 09:00–11:00 Mira Sol, `HL-1002` north-loft 13:00–15:00 Devon Pike, `HL-1003` annex-a 14:00–15:30 June Alabaster, `HL-1004` kiln 10:00–11:00 Ari Feng. Three rooms: annex-a €42.00/h cap4; north-loft €68.00/h cap8; kiln-room €35.00/h cap2. UI opens on this date. 

Do not edit tests to hide defects. The independent verifier (`../verifier/verify.py`) and `solution/` are intentionally not part of this initial workspace.
