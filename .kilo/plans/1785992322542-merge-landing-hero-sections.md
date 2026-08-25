# Merge Landing Hero Sections into Single Connected Background

## Goal
Merge the two hero `<section>` blocks in `landing.html` into one continuous dark background so the main hero and countdown appear as a unified block.

## Key Decisions
- **Background color**: Use `bg-slate-950` for the merged section to match the countdown card (currently `bg-navy` for first hero, `bg-slate-950` for countdown).
- **Container width**: Unify both inner containers to `max-w-7xl` for alignment; keep first hero left text in `max-w-2xl` for readability.
- **Alpine scope**: Keep `{% if event %}` wrapping only the countdown block. The first hero remains always visible.
- **Spacing**: Reduce countdown top padding from `py-20` to `py-12 sm:py-20` since the first hero already provides bottom breathing room (`pb-16 sm:pb-24`).

## Exact Edits for `app/templates/pages/landing.html`

### Replace lines 6-56 (first hero section) + lines 58-112 (countdown section) with:

```html
<section class="relative overflow-hidden bg-slate-950 text-white">
  <div class="absolute inset-0 bg-gradient-to-br from-slate-900 via-slate-950 to-slate-900"></div>
  <div class="absolute -top-48 -right-48 w-[500px] h-[500px] rounded-full bg-blue-600/10 blur-3xl"></div>
  <div class="absolute -bottom-40 -left-40 w-[450px] h-[450px] rounded-full bg-cyan-400/10 blur-3xl"></div>

  <div class="relative max-w-7xl mx-auto px-4 sm:px-6 pt-14 pb-16 sm:pt-20 sm:pb-24 grid lg:grid-cols-2 gap-12 items-center">
    <!-- FIRST HERO CONTENT (unchanged inner HTML, update container classes above) -->
    <div>
      {% if event %}
      <p class="font-display uppercase tracking-widest text-brand-bright text-xs sm:text-sm mb-4">
        Voting Open · {{ event.name }}
      </p>
      {% endif %}
      <h1 class="font-display font-semibold text-4xl sm:text-5xl leading-tight mb-5">
        Satu suara, <span class="text-brand-bright">satu transaksi</span>,<br class="hidden sm:block"> nol kecurangan.
      </h1>
      <p class="text-white/70 text-base sm:text-lg mb-8 max-w-md">
        {% if event %}{{ event.description }}{% else %}Platform voting kompetisi online yang transparan dan bisa diaudit.{% endif %}
      </p>
      <div class="flex flex-wrap gap-3">
        <a href="/events" class="px-6 py-3 rounded bg-brand hover:bg-brand-bright transition-colors font-display uppercase tracking-wide text-sm">
          Lihat Event &amp; Vote
        </a>
        <a href="/leaderboard" class="px-6 py-3 rounded border border-white/20 hover:border-white/40 transition-colors font-display uppercase tracking-wide text-sm">
          Papan Peringkat
        </a>
      </div>
    </div>

    {% if leaderboard %}
    <div x-data='scoreboard({{ leaderboard | tojson }}, { live: false })' class="bg-navy-800 rounded-2xl border border-white/10 p-5 sm:p-6">
      <div class="flex items-center justify-between mb-5">
        <p class="font-display uppercase tracking-widest text-xs text-white/40">Top 3 Sementara</p>
        <span class="flex items-center gap-1.5 text-xs text-white/40">
          <span class="w-1.5 h-1.5 rounded-full bg-emerald-400"></span> live
        </span>
      </div>
      <ul class="space-y-3">
        <template x-for="team in teams" :key="team.id">
          <li class="flex items-center gap-3 bg-white/5 rounded-lg px-3 py-3">
            <span class="rank-badge w-9 h-9 text-base font-score shrink-0" :data-tier="tierAttr(team.rank)" x-text="team.rank"></span>
            <div class="min-w-0 flex-1">
              <p class="font-medium text-sm truncate" x-text="team.name"></p>
              <p class="text-white/40 text-xs truncate" x-text="team.school"></p>
            </div>
            <span class="font-score text-lg text-white shrink-0" x-text="formatVotes(team.votes)"></span>
          </li>
        </template>
      </ul>
    </div>
    {% endif %}
  </div>

  {% if event %}
  <div x-data='landingPage({{ event | tojson }})' x-init="init()" x-cloak>
    <div class="relative max-w-7xl mx-auto px-6 py-12 sm:py-20">
      <!-- COUNTDOWN CONTENT (unchanged, remove outer section wrapper) -->
      <div class="mt-10 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-12">
        <div class="max-w-2xl">
          <span class="inline-flex items-center gap-2 rounded-full bg-emerald-500/15 border border-emerald-400/20 px-4 py-2 text-sm text-emerald-300">
            <span class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
            LIVE VOTING
          </span>
          <h1 class="mt-6 text-4xl md:text-6xl font-black leading-tight tracking-tight" x-text="event.name">
            {{ event.name if event else '' }}
          </h1>
          <p class="mt-6 text-lg text-slate-300 leading-8">
            Pantau perkembangan voting secara realtime.<br>
            Dukung tim favoritmu dan lihat perubahan ranking setiap detik.
          </p>
        </div>
        <div class="bg-white/5 backdrop-blur-xl rounded-3xl border border-white/10 p-8 w-full lg:w-[420px]">
          <p class="uppercase tracking-[0.25em] text-xs text-slate-400">Voting Berakhir Dalam</p>
          <div class="grid grid-cols-4 gap-4 mt-8">
            <div class="text-center">
              <div class="bg-white/10 rounded-2xl py-5">
                <h2 class="text-4xl font-black" x-text="countdown.days">00</h2>
              </div>
              <p class="mt-2 text-xs text-slate-400">Hari</p>
            </div>
            <div class="text-center">
              <div class="bg-white/10 rounded-2xl py-5">
                <h2 class="text-4xl font-black" x-text="countdown.hours">00</h2>
              </div>
              <p class="mt-2 text-xs text-slate-400">Jam</p>
            </div>
            <div class="text-center">
              <div class="bg-white/10 rounded-2xl py-5">
                <h2 class="text-4xl font-black" x-text="countdown.minutes">00</h2>
              </div>
              <p class="mt-2 text-xs text-slate-400">Menit</p>
            </div>
            <div class="text-center">
              <div class="bg-white/10 rounded-2xl py-5">
                <h2 class="text-4xl font-black" x-text="countdown.seconds">00</h2>
              </div>
              <p class="mt-2 text-xs text-slate-400">Detik</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
  {% endif %}
</section>
```

### What to remove:
- Old first hero `<section class="bg-navy text-white">` and its closing `</section>`
- Old countdown `<section class="... bg-slate-950 text-white mt-12">` wrapper (keep content inside the merged section)
- The `mt-12` margin between the two halves

### Script block stays the same:
```html
{% block scripts %}
<script src="/static/js/leaderboard.js"></script>
<script src="/static/js/landing.js"></script>
{% endblock %}
```

## Validation
- Landing page shows single continuous dark background from top hero through countdown
- No `mt-12` gap or color break between halves
- Countdown renders only when `event` exists
- Scoreboard preview still renders when `leaderboard` exists
- Responsive layout unchanged
- Hard refresh to clear cache
