package com.harborlight.desk;

public record Reservation(
        long id, String code, String roomId, String date, String start, String end,
        String guest, int partySize, String status, int priceCents,
        Integer feeCents, Integer refundCents, String createdAt, String cancelledAt) {

    public Reservation withCancellation(int fee, int refund, String at) {
        return new Reservation(id, code, roomId, date, start, end, guest, partySize,
                "CANCELLED", priceCents, fee, refund, createdAt, at);
    }
}
