/* Harborlight Studio Desk — Vue 3.5.48 options-API frontend (no build step, vendored runtime). */
(function () {
  'use strict';
  const { createApp } = Vue;

  class ApiError extends Error {
    constructor(code, message, status) { super(message); this.name = 'ApiError'; this.code = code || 'HTTP_ERROR'; this.status = status || 0; }
  }

  async function api(path, options) {
    const opts = Object.assign({ headers: { 'Content-Type': 'application/json' } }, options || {});
    let res;
    try { res = await fetch(path, opts); }
    catch (e) { throw new ApiError('NETWORK', 'The desk server is not reachable. Is Spring Boot running on :8080?', 0); }
    let data = null;
    try { data = await res.json(); } catch (e) { data = null; }
    if (!res.ok) throw new ApiError(data && data.error, (data && data.message) || ('Request failed with HTTP ' + res.status), res.status);
    return data;
  }

  function timeOptions() {
    const out = [];
    for (let m = 8 * 60; m <= 22 * 60; m += 30) out.push(String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0'));
    return out;
  }
  const EMPTY_SUMMARY = () => ({ date: '', confirmedCount: 0, confirmedMinutes: 0, confirmedRevenueCents: 0, cancelledCount: 0, cancellationFeesCents: 0, refundCents: 0, netRevenueCents: 0 });

  createApp({
    data() {
      return {
        rooms: [], date: '2026-12-28', reservations: [], summary: EMPTY_SUMMARY(),
        form: { roomId: '', start: '09:00', end: '11:00', guest: '', partySize: 2 },
        timeOptions: timeOptions(), loading: true, submitting: false, cancellingId: null,
        error: '', toast: ''
      };
    },
    computed: {
      selectedRoom() { return this.rooms.find((r) => r.id === this.form.roomId) || null; },
      dateLabel() {
        const d = new Date(this.date + 'T12:00:00');
        if (Number.isNaN(d.getTime())) return this.date;
        return d.toLocaleDateString('en-GB', { weekday: 'short', day: '2-digit', month: 'long', year: 'numeric' });
      },
      isTodayLabel() { return this.dateLabel; }
    },
    methods: {
      money(c) { return '€' + ((Number(c) || 0) / 100).toFixed(2); },
      roomName(id) { const r = this.rooms.find((x) => x.id === id); return r ? r.name : id; },
      roomColor(id) { const r = this.rooms.find((x) => x.id === id); return r ? r.color : '#aaa'; },
      statusText(s) { return s === 'CANCELLED' ? 'Cancelled' : 'Confirmed'; },
      async loadRooms() {
        this.rooms = await api('/api/rooms');
        if (!this.form.roomId && this.rooms.length) this.form.roomId = this.rooms[0].id;
      },
      async loadReservations() {
        this.reservations = await api('/api/reservations?date=' + encodeURIComponent(this.date));
      },
      async loadReport() {
        this.summary = await api('/api/report?date=' + encodeURIComponent(this.date));
      },
      async loadAll() {
        this.loading = true;
        try { await this.loadRooms(); await Promise.all([this.loadReservations(), this.loadReport()]); }
        catch (e) { this.error = e.message; }
        finally { this.loading = false; }
      },
      async dateChanged() {
        this.error = ''; this.toast = '';
        try { await Promise.all([this.loadReservations(), this.loadReport()]); }
        catch (e) { this.error = e.message; }
      },
      async book() {
        this.error = ''; this.toast = '';
        this.submitting = true;
        try {
          const body = { roomId: this.form.roomId, date: this.date, start: this.form.start, end: this.form.end, guest: this.form.guest, partySize: this.form.partySize };
          const created = await api('/api/reservations', { method: 'POST', body: JSON.stringify(body) });
          await this.loadReservations();
          await this.loadReport();
          this.form.guest = '';
          this.toast = 'Saved ' + created.code + ' for ' + created.guest + '. The room is held for ' + created.start + '–' + created.end + '.';
        } catch (e) { this.error = e.message; }
        finally { this.submitting = false; }
      },
      async cancel(r) {
        this.error = ''; this.toast = '';
        this.cancellingId = r.id;
        try {
          const out = await api('/api/reservations/' + r.id + '/cancel', { method: 'POST' });
          await this.loadReservations();
          await this.loadReport();
          this.toast = 'Cancelled ' + out.code + '. ' + this.money(out.refundCents) + ' will be returned to ' + out.guest + '.';
        } catch (e) { this.error = e.message; }
        finally { this.cancellingId = null; }
      }
    },
    mounted() { this.loadAll(); }
  }).mount('#app');
})();
