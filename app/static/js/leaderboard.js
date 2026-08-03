/**
 * Scoreboard Alpine component.
 *
 * Sprint 6: realtime leaderboard memakai Server-Sent Events
 * ke /api/v1/leaderboard/stream?event_id=... (bukan WebSocket, per CLAUDE.md).
 * Fallback polling /api/v1/leaderboard dipakai bila SSE gagal/terputus.
 *
 * @param {Array<{id:string, rank:number, name:string, school:string, votes:number, trend:string}>} initial
 * @param {{live:boolean, eventId:string}} opts
 */
function scoreboard(initial, opts = {}) {
  const { live = true, eventId = null } = opts;
  return {
    teams: initial.map((t) => ({ ...t, justUpdated: false })),
    _source: null,
    _pollTimer: null,
    _eventId: eventId,
    _live: live,

    init() {
      if (!this._live) return;
      if (this._eventId) {
        this._connectSSE();
        // Jaga-jaga: polling berkala sebagai fallback konsistensi.
        this._pollTimer = setInterval(() => this._poll(), 30000);
      }
    },

    destroy() {
      this._disconnect();
    },

    _disconnect() {
      if (this._source) {
        this._source.close();
        this._source = null;
      }
      if (this._pollTimer) {
        clearInterval(this._pollTimer);
        this._pollTimer = null;
      }
    },

    _connectSSE() {
      this._disconnect();
      const url = `/api/v1/leaderboard/stream?event_id=${encodeURIComponent(this._eventId)}`;
      const source = new EventSource(url);
      this._source = source;

      source.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          if (msg.type === "leaderboard" && Array.isArray(msg.data?.entries)) {
            this._apply(msg.data.entries);
          }
        } catch (e) {
          /* payload tidak valid — abaikan */
        }
      };
      source.onerror = () => {
        // Browser akan auto-reconnect EventSource; polling tetap jalan sebagai backup.
      };
      window.addEventListener("beforeunload", () => this._disconnect(), { once: true });
    },

    async _poll() {
      try {
        const res = await fetch(`/api/v1/leaderboard?event_id=${encodeURIComponent(this._eventId)}`);
        if (!res.ok) return;
        const body = await res.json();
        if (body.success && Array.isArray(body.data?.entries) && this._source?.readyState === EventSource.CLOSED) {
          this._apply(body.data.entries);
        }
      } catch (e) {
        /* jaringan — biarkan SSE reconnect */
      }
    },

    _apply(entries) {
      const prev = new Map(this.teams.map((t) => [t.id, t.rank]));
      this.teams = entries.map((entry) => {
        const oldRank = prev.get(entry.team_id);
        const trend = oldRank === undefined ? "same" : entry.rank < oldRank ? "up" : entry.rank > oldRank ? "down" : "same";
        return {
          id: entry.team_id,
          rank: entry.rank,
          name: entry.name,
          school: entry.school || "",
          votes: entry.votes,
          trend,
          justUpdated: true,
        };
      });
      // Matikan animasi flash setelah render.
      this.teams.forEach((t) => {
        t.justUpdated = true;
        setTimeout(() => { t.justUpdated = false; }, 650);
      });
    },

    tierAttr(rank) {
      return rank <= 3 ? String(rank) : "other";
    },

    formatVotes(n) {
      return Number(n).toLocaleString("id-ID");
    },
  };
}
