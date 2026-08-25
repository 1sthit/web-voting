# Move Countdown Hero from Leaderboard to Landing Page

## Goal
Move the countdown hero section (with event timer) from `leaderboard.html` to `landing.html`, positioned immediately below the landing page hero section.

## Context

### Current Structure
- **`landing.html`**: Hero section (lines 6-56) → How it works (lines 58-77) → Pricing (lines 80-108) → scripts include `leaderboard.js` (anomaly)
- **`leaderboard.html`**: Full hero with countdown (lines 11-201) → floating stats (lines 203-306) → sticky tabs (lines 308-340) → content sections → modal → footer

### Countdown Hero Component (from `leaderboard.html:78-199`)
```
<section class="relative overflow-hidden bg-slate-950 text-white">
  <div class="absolute inset-0 bg-gradient-to-br from-slate-900 via-slate-950 to-slate-900">
  <div class="absolute -top-48 -right-48 w-[500px] h-[500px] rounded-full bg-blue-600/10 blur-3xl">
  <div class="absolute -bottom-40 -left-40 w-[450px] h-[450px] rounded-full bg-cyan-400/10 blur-3xl">
  <div class="relative max-w-7xl mx-auto px-6 py-20">
    <a href="/events" class="back-link">
    <div class="mt-10 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-12">
      <div class="max-w-2xl">
        <span class="LIVE VOTING badge">
        <h1 x-text="event.name">LKBB MALAKA 2026</h1>
        <p>Pantau perkembangan voting secara realtime...</p>
      </div>
      <div class="bg-white/5 backdrop-blur-xl rounded-3xl border border-white/10 p-8 w-full lg:w-[420px]">
        <p>Voting Berakhir Dalam</p>
        <div class="grid grid-cols-4 gap-4">
          <div x-text="countdown.days">00 Hari</div>
          <div x-text="countdown.hours">00 Jam</div>
          <div x-text="countdown.minutes">00 Menit</div>
          <div x-text="countdown.seconds">00 Detik</div>
        </div>
      </div>
    </div>
  </div>
</section>
```

### Alpine.js Logic (`leaderboard.js`)
- `leaderboardPage({...event...}, {...leaderboard...})` initializes with: `event`, `leaderboard`, `countdown`, `countdownInterval`
- `countdown` computed from `event.closes_at` via `moment`/time math
- `countdown` object: `{ days, hours, minutes, seconds }` bound to DOM

### Landing Route Data
From `pages.py` (verified):
```python
async def landing(request, session):
    event = await _get_event_by_id_or_active(session, request)
    leaderboard = []  # built from event_service
    return TemplateResponse("pages/landing.html", {"event": event, "leaderboard": leaderboard})
```
- Route already provides `event` including `name`, `description`, `closes_at`

## Decision: Copy vs Move

**Decision: MOVE (not copy)** — remove from `leaderboard.html`, add to `landing.html`.

Rationale: Having countdown in both places creates redundant context. Landing page is the entry point — users need to see urgency immediately. Leaderboard page still has event context via page h1.

## Plan

### Step 1: Add countdown Alpine logic to `landing.js`

**File:** `app/static/js/landing.js` (create new or reuse existing)

Create new `landingPage({ event })` Alpine component:
- Accept `event` object as parameter
- Initialize `countdown = { days, hours, minutes, seconds }`
- Set up interval (1s) to update countdown from `event.closes_at`
- Format: `'00'` padded strings for display
- Handle edge: `event.closes_at` null/undefined → countdown displays `00`
- Handle: event not started or already closed → "Voting Berakhir Dalam" still shows but timer hits zero

```js
import { getEventById } from "../api/events.js";

const landingPage = (event) => ({
  event,
  countdown: { days: '00', hours: '00', minutes: '00', seconds: '00' },
  
  init() {
    if (this.event && this.event.closes_at) {
      this.updateCountdown();
      this.countdownInterval = setInterval(() => this.updateCountdown(), 1000);
    }
  },
  
  updateCountdown() {
    const closesAt = this.event.closes_at;
    const now = new Date();
    const target = new Date(closesAt);
    const diff = target - now;
    
    if (diff <= 0) {
      this.countdown = { days: '00', hours: '00', minutes: '00', seconds: '00' };
      clearInterval(this.countdownInterval);
      return;
    }
    
    const days = Math.floor(diff / (1000 * 60 * 60 * 24));
    const hours = Math.floor((diff % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
    const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60 * 60));
    const seconds = Math.floor((diff % (1000 * 60)) / 1000);
    
    this.countdown = {
      days: String(days).padStart(2, '0'),
      hours: String(hours).padStart(2, '0'),
      minutes: String(minutes).padStart(2, '0'),
      seconds: String(seconds).padStart(2, '0'),
    };
  }
});
```

> **⚠️ Risk:** Check if `landing.js` already exists and what's in it before creating new. Verify Alpine import pattern used in project (e.g., `Alpine.data('name', () => ...)` registration pattern).

### Step 2: Add countdown hero section to `landing.html`

**File:** `app/templates/pages/landing.html`

**Position:** After hero section (after current line 56 `</section>`), before "HOW IT WORKS" section (line 58).

**Implementation:**
1. Wrap countdown section in Alpine component:
```html
<div x-data='landingPage({{ event | tojson if event else "null" }})' x-init="init()" x-cloak>
  <!-- Countdown Hero -->
  <section class="relative overflow-hidden bg-slate-950 text-white mt-12">
    <!-- exact styling from leaderboard.html countdown -->
    <!-- gradient bg, floating circles, layout -->
    <!-- countdown grid with x-text bindings -->
  </section>
</div>
```

2. Adapt countdown bindings:
   - `x-text="event.name"` → keep from landing's existing event (already passed to template)
   - `x-text="countdown.days"` etc. → bound to new Alpine component
   - Remove leaderboard-specific link (`/events` back link) → optional, can keep as context

3. Styling: Copy exact Tailwind classes from `leaderboard.html:78-199` to maintain visual consistency.

### Step 3: Remove countdown hero from `leaderboard.html`

**File:** `app/templates/pages/leaderboard.html`

Remove lines 11-201 (entire HERO section including countdown). The leaderboard page will:
- Keep floating stats section (lines 203-306) as the first content block
- Or optionally move floating stats below the (still present) page structure

> **Decision needed:** Does leaderboard page need to retain any hero/context for the event? Currently the HERO contains `event.name` via Alpine binding. If removed, the leaderboard tab's context comes from the sticky nav and page title only. This is acceptable since users navigate to leaderboard from landing.

### Step 4: Fix `landing.html` script reference

**File:** `app/templates/pages/landing.html`

Current line 113:
```html
<script src="/static/js/leaderboard.js"></script>
```

This loads `leaderboard.js` on landing page (anomaly). Should reference `landing.js` instead:
```html
{% block scripts %}
<script src="/static/js/landing.js"></script>
{% endblock %}
```

> **Risk:** If `landing.js` doesn't exist yet, create it. If `landing.js` already exists with other logic, merge countdown Alpine component into it.

## Dependencies

1. **Alpine.js registration pattern** — Check how other pages register Alpine components (e.g., `vote.js`, `events.js`):
   - Pattern: `Alpine.data('componentName', () => ({...}))` with auto-init via `x-data`
   - Or: import-based with `app.register()` call

2. **`landing.js` existence** — Verify current state:
   - Check `app/static/js/landing.js`
   - Check `AGENTS.md` for JS conventions

3. **`event.closes_at` field** — Verify field name in event object:
   - Check if it's `closes_at`, `end_date`, `expires_at`, or `deadline`
   - Check date format (ISO string, epoch, etc.)

4. **Countdown time math** — Check if project uses `moment.js`, `date-fns`, or native JS elsewhere:
   - `leaderboard.js` uses some time library — verify which
   - Reuse same library/pattern for consistency

## Edge Cases

| Scenario | Behavior |
|----------|----------|
| `event` is null | Countdown section should not render (already gated by `x-show="event"` on parent) |
| `event.closes_at` is null/undefined | Countdown shows `00` for all values |
| Voting already ended | Timer shows `00` and stops |
| Voting not started (`opens_at` in future) | "Voting Berakhir Dalam" still applicable if `closes_at` is set; if no `closes_at`, show `00` |
| Mobile layout | Countdown card uses `lg:w-[420px]` — stack vertically on mobile (`flex-col` in container) |

## Validation

- [ ] Verify `landing.js` loads without JS errors
- [ ] Verify countdown renders on landing page only (not on events.html)
- [ ] Verify countdown removed from leaderboard page
- [ ] Verify timer counts down in real-time
- [ ] Verify timer stops at zero, displays `00 00 00 00`
- [ ] Verify event name displays from Alpine binding
- [ ] Verify landing page script loads `landing.js` not `leaderboard.js`
- [ ] Hard refresh to bypass cached CSS/JS
- [ ] Verify on mobile: countdown card stacks correctly

## Out of Scope

- Refactoring entire `landing.js` beyond countdown Alpine component
- Adding countdown to other pages (events.html, vote.html)
- Changing countdown logic/algorithm

## Risks

1. **Duplicate Alpine component names** — if `landingPage` conflicts with existing registration
2. **Script load order** — Alpine must be loaded before component init
3. **Missing event context** — landing.js might not receive `event` data properly if not passed in template
4. **CSS override** — landing page uses `bg-navy` (custom color) vs leaderboard's `bg-slate-950`; need color consistency
