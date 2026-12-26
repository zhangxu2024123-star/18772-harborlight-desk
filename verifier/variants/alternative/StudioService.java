package com.harborlight.desk;

import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.Instant;
import java.time.LocalDate;
import java.time.format.DateTimeParseException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicLong;
import java.util.concurrent.locks.ReentrantLock;
import java.util.function.Supplier;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

@Service
public class StudioService {
    public static final String CONFIRMED = "CONFIRMED";
    public static final String CANCELLED = "CANCELLED";
    public static final int OPEN_MINUTES = 8 * 60;
    public static final int CLOSE_MINUTES = 22 * 60;
    private static final Pattern HHMM = Pattern.compile("^([01]\\d|2[0-3]):([0-5]\\d)$");

    private final Map<String, Room> rooms = new LinkedHashMap<>();
    private final Map<Long, Reservation> reservations = new LinkedHashMap<>();
    private final AtomicLong sequence = new AtomicLong(1004);
    private final ReentrantLock gate = new ReentrantLock();

    private <T> T locked(Supplier<T> work) { gate.lock(); try { return work.get(); } finally { gate.unlock(); } }

    public StudioService() {
        rooms.put("annex-a", new Room("annex-a", "Annex A · Photo Bay", "North light / seamless paper / 4 strobes", 4, 4200, "#e8a45c"));
        rooms.put("north-loft", new Room("north-loft", "North Loft", "Top-floor daylight studio for rehearsals & shoots", 8, 6800, "#67c9d8"));
        rooms.put("kiln-room", new Room("kiln-room", "Kiln Room", "Quiet sound-treated room for podcasts & ceramics", 2, 3500, "#b88be8"));
        seed(1000, "kiln-room", "2026-12-28", "08:00", "08:30", "Noor Vale", 1, CANCELLED, 1750, 313, 1437, "2026-12-20T08:00:00Z", "2026-12-21T10:00:00Z");
        seed(1001, "annex-a", "2026-12-28", "09:00", "11:00", "Mira Sol", 3, CONFIRMED, 8400, null, null, "2026-12-20T08:05:00Z", null);
        seed(1002, "north-loft", "2026-12-28", "13:00", "15:00", "Devon Pike", 6, CONFIRMED, 13600, null, null, "2026-12-20T08:11:00Z", null);
        seed(1003, "annex-a", "2026-12-28", "14:00", "15:30", "June Alabaster", 2, CONFIRMED, 6300, null, null, "2026-12-20T08:17:00Z", null);
        seed(1004, "kiln-room", "2026-12-28", "10:00", "11:00", "Ari Feng", 2, CONFIRMED, 3500, null, null, "2026-12-20T08:22:00Z", null);
    }

    private void seed(long id, String roomId, String date, String start, String end, String guest, int party,
                      String status, int price, Integer fee, Integer refund, String createdAt, String cancelledAt) {
        Reservation r = new Reservation(id, "HL-" + id, roomId, date, start, end, guest, party, status, price, fee, refund, createdAt, cancelledAt);
        reservations.put(id, r);
    }

    public List<Room> rooms() { return locked(() -> List.copyOf(rooms.values())); }

    public Reservation find(long id) { return locked(() -> findLocked(id)); }

    private Reservation findLocked(long id) {
        Reservation r = reservations.get(id);
        if (r == null) throw new ApiException(HttpStatus.NOT_FOUND, "RESERVATION_NOT_FOUND", "No reservation with id " + id);
        return r;
    }

    public List<Reservation> list(String date) { return locked(() -> listLocked(date)); }

    private List<Reservation> listLocked(String date) {
        String d = validDate(date);
        List<Reservation> out = new ArrayList<>();
        for (Reservation r : reservations.values()) if (r.date().equals(d)) out.add(r);
        out.sort((a, b) -> {
            int c = Integer.compare(minutes(a.start()), minutes(b.start()));
            if (c != 0) return c;
            c = a.roomId().compareTo(b.roomId());
            return c != 0 ? c : Long.compare(a.id(), b.id());
        });
        return out;
    }

    public Reservation create(CreateDto body) { return locked(() -> createLocked(body)); }

    private Reservation createLocked(CreateDto body) {
        if (body == null) throw new ApiException(HttpStatus.BAD_REQUEST, "INVALID_BODY", "A JSON reservation body is required");
        String roomId = trim(body.roomId);
        Room room = rooms.get(roomId);
        if (room == null) throw new ApiException(HttpStatus.BAD_REQUEST, "ROOM_NOT_FOUND", "Unknown room: " + roomId);
        String date = validDate(body.date);
        int a = validClock(body.start, "start");
        int b = validClock(body.end, "end");
        if (b <= a) throw new ApiException(HttpStatus.BAD_REQUEST, "INVALID_RANGE", "end must be later than start");
        String guest = trim(body.guest);
        if (guest.isEmpty()) throw new ApiException(HttpStatus.BAD_REQUEST, "INVALID_GUEST", "Guest name is required");
        if (guest.length() > 80) throw new ApiException(HttpStatus.BAD_REQUEST, "INVALID_GUEST", "Guest name is too long");
        if (body.partySize < 1 || body.partySize > room.capacity())
            throw new ApiException(HttpStatus.BAD_REQUEST, "INVALID_PARTY", "partySize must be 1.." + room.capacity());
        String s = clock(a);
        String e = clock(b);

        List<Reservation> conflicts = conflicts(roomId, date, s, e);
        if (!conflicts.isEmpty())
            throw new ApiException(HttpStatus.CONFLICT, "SLOT_CONFLICT", "That room is already booked in the selected slot");

        long id = sequence.incrementAndGet();
        int price = price(room, a, b);
        Reservation r = new Reservation(id, "HL-" + id, roomId, date, s, e, guest, body.partySize, CONFIRMED, price, null, null, Instant.now().toString(), null);
        reservations.put(id, r);
        return r;
    }

    public Reservation cancel(long id) { return locked(() -> cancelLocked(id)); }

    private Reservation cancelLocked(long id) {
        Reservation r = reservations.get(id);
        if (r == null) throw new ApiException(HttpStatus.NOT_FOUND, "RESERVATION_NOT_FOUND", "No reservation with id " + id);
        if (!CONFIRMED.equals(r.status()))
            throw new ApiException(HttpStatus.CONFLICT, "ALREADY_CANCELLED", "Reservation is not confirmed");
        int fee = Math.min(r.priceCents(), new BigDecimal(50).add(new BigDecimal(r.priceCents()).multiply(new BigDecimal("0.15")).setScale(0, RoundingMode.CEILING)).intValueExact());
        int refund = r.priceCents() - fee;
        Reservation next = r.withCancellation(fee, refund, Instant.now().toString());
        reservations.put(id, next);
        return next;
    }

    public Summary report(String date) { return locked(() -> reportLocked(date)); }

    private Summary reportLocked(String date) {
        String d = validDate(date);
        int confirmedCount = 0, confirmedMinutes = 0, confirmedRevenue = 0;
        int cancelledCount = 0, fees = 0, refunds = 0;
        for (Reservation r : reservations.values()) {
            if (!r.date().equals(d)) continue;
            if (CONFIRMED.equals(r.status())) {
                confirmedCount++;
                confirmedMinutes += minutes(r.end()) - minutes(r.start());
                confirmedRevenue += r.priceCents();
            } else if (CANCELLED.equals(r.status())) {
                cancelledCount++;
                fees += r.feeCents() == null ? 0 : r.feeCents();
                refunds += r.refundCents() == null ? 0 : r.refundCents();
            }
        }
        return new Summary(d, confirmedCount, confirmedMinutes, confirmedRevenue, cancelledCount, fees, refunds, confirmedRevenue + fees);
    }

    public record Summary(String date, int confirmedCount, int confirmedMinutes, int confirmedRevenueCents,
                          int cancelledCount, int cancellationFeesCents, int refundCents, int netRevenueCents) {}

    public static class CreateDto {
        public String roomId;
        public String date;
        public String start;
        public String end;
        public String guest;
        public int partySize;
    }

    private List<Reservation> conflicts(String roomId, String date, String start, String end) {
        List<Reservation> out = new ArrayList<>();
        for (Reservation r : reservations.values()) {
            if (CONFIRMED.equals(r.status()) && r.roomId().equals(roomId) && r.date().equals(date)
                    && overlaps(start, end, r.start(), r.end())) out.add(r);
        }
        return out;
    }

    private static boolean overlaps(String startA, String endA, String startB, String endB) {
        int a1 = minutes(startA), a2 = minutes(endA), b1 = minutes(startB), b2 = minutes(endB);
        return a1 < b2 && b1 < a2;
    }

    private static int price(Room room, int startMinute, int endMinute) {
        return new BigDecimal(room.hourlyRateCents()).multiply(new BigDecimal(endMinute - startMinute)).divide(new BigDecimal(60), 0, RoundingMode.HALF_UP).intValueExact();
    }

    private static int validClock(String value, String field) {
        if (value == null) throw new ApiException(HttpStatus.BAD_REQUEST, "INVALID_TIME", field + " must be HH:mm");
        Matcher m = HHMM.matcher(value);
        if (!m.matches()) throw new ApiException(HttpStatus.BAD_REQUEST, "INVALID_TIME", field + " must be HH:mm");
        int hour = Integer.parseInt(m.group(1)), minute = Integer.parseInt(m.group(2));
        int total = hour * 60 + minute;
        if (minute != 0 && minute != 30) throw new ApiException(HttpStatus.BAD_REQUEST, "INVALID_TIME", "Bookings use 30-minute starts only");
        if (total < OPEN_MINUTES || total > CLOSE_MINUTES)
            throw new ApiException(HttpStatus.BAD_REQUEST, "OUTSIDE_HOURS", "The desk is open 08:00–22:00");
        return total;
    }

    private static String validDate(String value) {
        if (value == null || value.isBlank()) throw new ApiException(HttpStatus.BAD_REQUEST, "INVALID_DATE", "date must be YYYY-MM-DD");
        try { return LocalDate.parse(value.trim()).toString(); }
        catch (DateTimeParseException ex) { throw new ApiException(HttpStatus.BAD_REQUEST, "INVALID_DATE", "date must be YYYY-MM-DD"); }
    }

    private static int minutes(String hhmm) {
        String[] parts = hhmm.split(":");
        return Integer.parseInt(parts[0]) * 60 + Integer.parseInt(parts[1]);
    }

    private static String clock(int minutes) { return String.format("%02d:%02d", minutes / 60, minutes % 60); }
    private static String trim(String value) { return value == null ? "" : value.trim(); }
}
