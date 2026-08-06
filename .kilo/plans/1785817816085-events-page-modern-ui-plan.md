# Plan: Modernize `/events` Page UI — Client-Side Event Switching

## Goal
Transform `app/templates/pages/events.html` into a modern event-based voting dashboard with:
1. Card-based Event Selector with smooth SPA-like transitions (no reload)
2. Primary Feature Navigation: Peserta | Leaderboard | Donatur (client-side tabs with lazy loading)
3. URL synchronization via `history.pushState` + popstate handling
4. Tailwind + Alpine.js styling per design system

## Constraints
- **Backend/Frontend only** — `/events` SSR route and API endpoints remain UNCHANGED
- Initial page load server renders: `event`, `all_events`, `teams`, `leaderboard`, `donors`
- API endpoints (client fetches for tab data):
  - Peserta: `GET /api/v1/events/{event_id}/teams` → returns `data: [...]`
  - Leaderboard: `GET /api/v1/leaderboard?event_id={event_id}` → returns `data: { entries: [...] }`
  - Donatur: `GET /api/v1/events/{event_id}/donors` → returns `data: { entries: [...] }`
- **No backend changes allowed**
- **No new pages/routes**

## Decisions

### D1: Client-Side Event Switch (SPA-like)
- Event cards use `@click="switchEvent(ev)"` instead of `<a href>`
- Data for all events available in `all_events` (server-rendered → passed to Alpine as JSON)
- No API call needed for event details — just switch state in Alpine

### D2: URL Sync
- `history.pushState()` when switching events — keeps URL shareable/back-button friendly
- `window.addEventListener('popstate', ...)` listener on init for back/forward navigation

### D3: Transition Animation
- Wrap content (below hero) in `x-show` with `x-transition`
- Click event → `isTransitioning=true` → fade out → update state → fetch → fade in
- Duration: 300ms

### D4: Lazy Loading Per Tab
- First tab shown = 'peserta', fetched on init
- Other tabs fetched on first click only
- Data cached in Alpine state (no refetch)
- Per-tab loading/error state

## Implementation Tasks

### 1. Update `app/static/js/events.js`
- Rename `eventsPage` → maintain same function name (component factory)
- Add to state:
  - `allEvents` array (from `all_events` passed by backend)
  - `isTransitioning: false`
  - `loading` object: `{ peserta: false, leaderboard: false, donatur: false }`
  - `error` object: `{ peserta: null, leaderboard: null, donatur: null }`
  - Keep: `tab`, `dataPeserta`, `dataLeaderboard`, `dataDonatur`, `loadedTabs`
- **Remove** global `isLoading` / `error` string — replace with keyed objects
- **Update** `fetchIfNeeded`:
  - Use keyed `loading[tabName]` / `error[tabName]`
  - Use explicit data map: `{ peserta: 'dataPeserta', leaderboard: 'dataLeaderboard', donatur: 'dataDonatur' }` (no `capitalize()`)
- **Add** `switchEvent(ev)`:
  ```js
  switchEvent(ev) {
    if (this.event.id === ev.id) return

    this.isTransitioning = true

    setTimeout(() => {
      this.event = ev
      history.pushState({}, '', `/events?event_id=${ev.id}`)

      // reset tab state
      this.tab = 'peserta'
      this.loadedTabs = {}
      this.dataPeserta = []
      this.dataLeaderboard = []
      this.dataDonatur = []

      this.fetchIfNeeded('peserta')

      this.isTransitioning = false
    }, 300)
  }
  ```
- **Update** `init()`:
  ```js
  init() {
    // Sync from URL if present (for manual URL access or back navigation)
    const params = new URLSearchParams(window.location.search)
    const eventId = params.get('event_id')
    if (eventId) {
      const found = this.allEvents.find(e => e.id == eventId)
      if (found) this.event = found
    }

    // popstate handler for back/forward navigation
    window.addEventListener('popstate', () => {
      const params = new URLSearchParams(window.location.search)
      const eventId = params.get('event_id')
      const found = this.allEvents.find(e => e.id == eventId)
      if (found) {
        this.event = found
        this.tab = 'peserta'
        this.loadedTabs = {}
        this.dataPeserta = []
        this.dataLeaderboard = []
        this.dataDonatur = []
        this.fetchIfNeeded('peserta')
      }
    })

    this.$watch('tab', (val) => this.fetchIfNeeded(val))
    this.fetchIfNeeded('peserta')
  }
  ```
- **Keep** `activeClass()`, `currentData`, `formatCurrency()` helpers

### 2. Rewrite `app/templates/pages/events.html`

#### 2a. Root Alpine Element — pass all_events to state
```html
<div 
  x-data="eventsPage({{ event | tojson }}, {{ all_events | tojson }})"
  x-init="init()"
  x-cloak
>
```

#### 2b. Hero Section — unchanged (shows active event from Alpine state)
```html
<section class="bg-slate-950 text-white ...">
  <div class="... animate-fade-in">
    ...
    <h1 x-text="event?.name || 'Pilih Event'"></h1>
    <p x-text="event?.description || '...'"></p>
  </div>
</section>
```

#### 2c. Event Selector — Card-based (client-side click)
```html
{% if all_events and all_events | length > 1 %}
<div class="max-w-6xl mx-auto px-4 sm:px-6 py-8">
  <h2 class="font-display font-medium text-navy text-sm uppercase tracking-wider mb-4">
    Event Tersedia
  </h2>
  <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
    <template x-for="ev in allEvents" :key="ev.id">
      <div @click="switchEvent(ev)"
           class="group cursor-pointer p-5 rounded-3xl border-2 transition-all duration-300
                  bg-white hover:border-blue-300 hover:shadow-lg hover:scale-[1.02]"
           :class="event.id === ev.id 
             ? 'border-blue-600 bg-blue-50 shadow-xl scale-[1.02]' 
             : 'border-gray-200'">
        ...
      </div>
    </template>
  </div>
</div>
{% endif %}
```
- **Key changes from SSR to Alpine:**
  - Uses `x-for="ev in allEvents"` instead of Jinja `{% for ev in all_events %}`
  - `@click="switchEvent(ev)"` instead of `<a href>`
  - `:class` reactive to active event
  - Card content uses `x-text` for dynamic values

#### 2d. Main Content — Wrap in Transition
```html
<div class="max-w-6xl mx-auto px-4 sm:px-6 py-8">
  <!-- Hero subtitle -->
  <div class="mb-8">
    <h2 class="font-display font-semibold text-2xl text-navy" x-text="event.name"></h2>
    <p class="text-slate-600" x-text="event.description || ''"></p>
  </div>

  <!-- Feature Navigation -->
  <div class="flex gap-2 bg-slate-100 p-2 rounded-2xl mb-8 shadow-inner">
    <template x-for="t in ['peserta', 'leaderboard', 'donatur']" :key="t">
      <button @click="tab = t"
              :class="activeClass(t)"
              class="flex-1 py-3 px-4 rounded-xl text-sm font-display font-medium transition-all duration-300">
        <span x-text="t.charAt(0).toUpperCase() + t.slice(1)"></span>
      </button>
    </template>
  </div>

  <!-- Transition Wrapper -->
  <div x-show="!isTransitioning"
       x-transition:leave="transition duration-300 ease-in"
       x-transition:leave-start="opacity-100 scale-100"
       x-transition:leave-end="opacity-0 scale-95"
       x-transition:enter="transition duration-300 ease-out"
       x-transition:enter-start="opacity-0 scale-95"
       x-transition:enter-end="opacity-100 scale-100">

    <!-- Peserta Tab -->
    <div x-show="tab === 'peserta'" x-cloak>
      <div x-show="loading.peserta" x-cloak>
        <!-- Skeleton -->
      </div>
      <div x-show="error.peserta" x-cloak>
        <p class="text-red-500" x-text="error.peserta"></p>
      </div>
      <div x-show="!loading.peserta && !error.peserta" x-cloak>
        <template x-if="currentData.length === 0">
          <!-- Empty -->
        </template>
        <template x-if="currentData.length > 0">
          <!-- Team cards via x-for -->
        </template>
      </div>
    </div>

    <!-- Leaderboard & Donatur tabs (similar structure) -->
  </div>
</div>
```

#### 2e. Script Include
```html
{% block scripts %}
<script src="/static/js/events.js"></script>
{% endblock %}
```

### 3. CSS Updates (`custom.css`)
- Already added `animate-fade-in` (from prior implementation)
- No additional CSS needed — all animations via Alpine x-transition

## Risks & Mitigations

| Risk | Mitigation |
|------|-----------|
| `all_events` not reactive in Alpine | Pass as argument to `eventsPage()` factory, stored in component state |
| Team logo/photo missing in API response | Use `x-show` to conditionally render img or fallback SVG |
| Back button after switch → no event data | popstate handler syncs from `allEvents` array |
| First load shows stale SSR data before Alpine init | Use `x-cloak` to hide all dynamic content until Alpine ready |
| Multiple rapid clicks during transition | `isTransitioning` guard prevents race conditions |
| `result.data.entries` vs `result.data` — inconsistent API shapes | Handle both formats in JS: `result.data.entries || result.data` |

## Edge Cases to Validate

1. **No `event_id` in URL** → backend picks active event → Alpine uses server-rendered `event` (already handled by init sync)
2. **Single event only** → event selector hidden (`{% if all_events and all_events | length > 1 %}`), no switching possible
3. **Slow network during fetch** → skeleton loaders show until data arrives
4. **API error on tab switch** → error message displayed, user can switch away and back
5. **User clicks back button** → popstate → finds event in `allEvents` → resets tabs → fetches data
6. **User navigates to `/events?event_id=xxx`** → Alpine init checks URL → syncs state

## Validation Checklist
- [ ] Event selector renders as cards (not tabs/links)
- [ ] Clicking event card → fade transition → new event content
- [ ] URL updates via pushState (no reload)
- [ ] Back/forward buttons sync event state via popstate
- [ ] Three tabs (Peserta/Leaderboard/Donatur) render with primary styling
- [ ] Active tab has `bg-white shadow-md text-blue-600`
- [ ] Tab content fetches lazily from correct API endpoint
- [ ] Tab content cached after first fetch (no repeated requests)
- [ ] Skeleton loaders show during fetch
- [ ] Error messages shown per-tab if fetch fails
- [ ] No page reload when switching events or tabs
- [ ] Team logo/photo displays in cards with fallback SVG
- [ ] Voting button correctly shows/hides based on `event.is_voting_open`
- [ ] All data scoped to active event (team, leaderboard, donors all use `event.id`)
