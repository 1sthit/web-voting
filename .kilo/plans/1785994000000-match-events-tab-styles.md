# Match events.html Tab Styling to leaderboard.html

## Goal
Replace the current plain table styling in `events.html` tabs with the rich card-based styling from `leaderboard.html`, without changing JS logic or data fetching.

## Current State
- `events.html` has two tabs with simple table/list styling:
  - **Leaderboard tim tab** (`x-show="tab === 'leaderboard'"`): grid-cols-12 table with rank, name, votes, trend
  - **Donatur tab** (`x-show="tab === 'donatur'"`): grid-cols-12 table with rank, name, donation, votes
- `leaderboard.html` has rich styled tabs:
  - **Team tab**: podium (desktop + mobile), rankings cards with progress bars, trend badges, vote buttons
  - **Supporter tab**: top-3 gradient cards, supporter list with avatars, stats grids, detail modal

## Constraints
- Do not change `events.js` logic, data fetching, or `currentData` usage
- Only modify HTML template styling in `events.html`
- Preserve existing loading, error, and empty state structures

## Plan

### 1. Leaderboard (Tim) Tab Styling

Replace the current table layout (lines 211-251) with leaderboard.html team tab styling:

**Add desktop podium** (hidden on mobile):
- 3-column grid with rank 2, 1, 3 cards
- Use `x-for="team in currentData.slice(0,3)"` for top 3
- Card styling: `bg-white rounded-3xl shadow-lg border overflow-hidden`
- Rank 1 card: `bg-gradient-to-b from-blue-600 to-slate-900 text-white` with crown emoji
- Rank 2 card: silver border top
- Rank 3 card: orange border top
- Each card shows: rank emoji, logo (or placeholder), name, rank text, vote count

**Add mobile top 3** (`lg:hidden`):
- Vertical list of top 3 teams
- `bg-white rounded-3xl shadow-sm border p-6`
- Shows: rank emoji, logo, name, rank text, vote count

**Add rankings list** (for all teams):
- `bg-white rounded-3xl border shadow-sm overflow-hidden`
- Each item: `flex flex-col lg:flex-row lg:items-center gap-6 p-6`
- Left: rank `text-4xl font-black text-slate-300 w-16 text-center`
- Logo: `w-20 h-20 rounded-full object-cover`
- Middle: name + trend badges (`bg-emerald-50 text-emerald-700` for up, `bg-rose-50 text-rose-700` for down, `bg-slate-100 text-slate-600` for same)
- Progress bar: `h-3 rounded-full bg-slate-100 overflow-hidden` with `bg-gradient-to-r from-blue-600 to-cyan-400`
- Right: votes `text-4xl font-black text-slate-900` + vote button

**Data mapping adjustments**:
- `team.rank` → display as `#` + rank
- `team.trend` → map `'up'` to `'Naik'`, `'down'` to `'Turun'`, `'same'` to `'Stabil'`
- Progress bar width: need max votes calculation. Since events.html doesn't have this, use inline style with votes relative to first place: `:style="'width:' + (team.votes / (currentData[0]?.votes || 1) * 100) + '%'"`

### 2. Donatur Tab Styling

Replace the current table layout (lines 282-306) with leaderboard.html supporter tab styling:

**Add top 3 donor cards**:
- `grid lg:grid-cols-3 gap-6 mb-12`
- `x-for="donor in currentData.slice(0,3)"`
- Card styling: `relative overflow-hidden rounded-3xl bg-gradient-to-br from-slate-900 to-blue-900 text-white shadow-xl`
- Diamond emoji in corner: `absolute top-5 right-5 text-5xl opacity-20`
- Rank emoji: `text-5xl`
- Badge: `rounded-full bg-white/10 px-3 py-1 text-xs`
- Avatar: `w-24 h-24 rounded-full bg-white/10 border border-white/20 flex items-center justify-center text-4xl font-black` with `x-text="donor.name.charAt(0)"`
- Name + team_name
- Total donation: `bg-white/10 rounded-2xl p-5` with `text-4xl font-black`
- Stats grid: `grid grid-cols-2 gap-4 mt-5`
  - Vote count: `bg-white/10 rounded-xl p-4 text-center`
  - Transactions: `bg-white/10 rounded-xl p-4 text-center`

**Add supporter list** (for all donors):
- `space-y-5`
- Each item: `group cursor-pointer rounded-3xl border bg-white p-6 shadow-sm hover:shadow-xl transition-all duration-300`
- Rank: `text-4xl font-black text-slate-300 w-16 text-center`
- Avatar: `w-20 h-20 rounded-full bg-gradient-to-br from-blue-600 to-slate-900 text-white flex items-center justify-center text-3xl font-bold`
- Info: name + `TOP DONOR` badge (`rounded-full bg-blue-50 text-blue-700 px-3 py-1 text-xs`)
- Team name: `text-slate-500`
- Stats row: Vote, Transaksi, Terakhir (`text-slate-400` labels with `font-bold mt-1` values)
- Amount: `text-right` with `text-3xl font-black text-slate-900`
- Button: `mt-5 rounded-xl border px-5 py-2 text-sm font-semibold hover:bg-slate-900 hover:text-white transition`

### 3. Loading / Error / Empty States
Keep the existing structure but align styling:
- Loading skeletons: use `bg-white rounded-3xl border p-8 animate-pulse` with `bg-slate-200` / `bg-slate-100`
- Empty states: keep current text but update to match leaderboard.html tone if needed
- Error states: keep current structure

### 4. What NOT to Change
- `events.js` — no modifications to `eventsPage` function
- `events.html` tab navigation, event selector, hero section, peserta tab
- API endpoints or data shapes
- `currentData` references (assumed working)

## Validation
- `events.html` renders with Jinja2 without errors
- Team tab shows podium on desktop, mobile list, and full rankings with progress bars
- Donor tab shows top-3 cards and styled list
- Loading, error, empty states render correctly
- Responsive: desktop shows full layout, mobile stacks correctly
- Vote buttons in team tab still link to correct URLs
- Hard refresh to clear cached CSS
