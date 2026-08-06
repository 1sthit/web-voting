
(function() {
  const TOKEN_KEY = 'wvc_admin_token';
  const API_BASE = '/api/v1';

  function getToken() {
    return localStorage.getItem(TOKEN_KEY) || '';
  }

  function setToken(token) {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  }

  async function api(path, options = {}) {
    const token = getToken();
    const headers = Object.assign({
      'Content-Type': 'application/json',
      'Authorization': 'Bearer ' + token,
    }, options.headers || {});
    const res = await fetch(API_BASE + path, Object.assign({ headers }, options));
    if (res.status === 401) {
      setToken('');
      window.location.href = '/admin/login';
      return;
    }
    if (!res.ok) throw new Error('HTTP ' + res.status);
    return res.json().catch(() => ({}));
  }

  async function loadDashboard() {
    const app = document.getElementById('app');
    try {
      const [me, stats, payments] = await Promise.all([
        api('/auth/admin/me'),
        api('/admin/dashboard'),
        api('/admin/payments'),
      ]);

      if (!me || !stats) return;

      app.innerHTML = '\n        <section class="bg-navy text-white">\n          <div class="max-w-6xl mx-auto px-4 sm:px-6 py-10 sm:py-12 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">\n            <div>\n              <p class="font-display uppercase tracking-widest text-brand-bright text-xs sm:text-sm mb-2">Dashboard Admin</p>\n              <h1 class="font-display font-semibold text-2xl sm:text-3xl">' + (stats.data.event_name || 'Dashboard') + '</h1>\n              <p class="text-white/50 text-sm mt-1">Halo, ' + (me.data.user.name || 'Admin') + ' — kelola event, tim, dan pantau transaksi.</p>\n            </div>\n            <div class="flex flex-wrap gap-2">\n              <a href="/events" class="px-4 py-2 rounded border border-white/20 hover:border-white/40 transition-colors font-display uppercase tracking-wide text-xs">\n                Situs Publik\n              </a>\n              <button onclick="logout()" class="px-4 py-2 rounded border border-red-400/40 text-red-300 hover:border-red-400 transition-colors font-display uppercase tracking-wide text-xs">\n                Logout\n              </button>\n            </div>\n          </div>\n        </section>\n\n        <section class="max-w-6xl mx-auto px-4 sm:px-6 py-10 sm:py-14">\n          <!-- Stats -->\n          <div class="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-10">\n            <div class="bg-white rounded-xl border border-gray-200 p-5">\n              <p class="text-xs text-gray-400 uppercase tracking-wide mb-1">Total Vote</p>\n              <p class="font-score text-3xl text-brand" id="stat-votes">' + (stats.data.votes || 0).toLocaleString('id-ID') + '</p>\n            </div>\n            <div class="bg-white rounded-xl border border-gray-200 p-5">\n              <p class="text-xs text-gray-400 uppercase tracking-wide mb-1">Tim</p>\n              <p class="font-score text-3xl text-navy" id="stat-teams">' + (stats.data.teams || 0) + '</p>\n            </div>\n            <div class="bg-white rounded-xl border border-gray-200 p-5">\n              <p class="text-xs text-gray-400 uppercase tracking-wide mb-1">Transaksi Sukses</p>\n              <p class="font-score text-3xl text-navy" id="stat-success">' + (stats.data.successful_payments || 0) + '</p>\n            </div>\n            <div class="bg-white rounded-xl border border-gray-200 p-5">\n              <p class="text-xs text-gray-400 uppercase tracking-wide mb-1">Total Dana (Rp)</p>\n              <p class="font-score text-3xl text-navy" id="stat-amount">' + (stats.data.total_amount || 0).toLocaleString('id-ID') + '</p>\n            </div>\n          </div>\n\n          <!-- Actions -->\n          <div class="flex flex-wrap gap-3 mb-8">\n            <a href="/api/v1/admin/exports/results?event_id=' + (stats.data.current_event_id || '') + '" target="_blank"\n               class="px-5 py-2.5 rounded bg-brand hover:bg-brand-bright text-white transition-colors font-display uppercase tracking-wide text-sm">\n              Export Hasil (Excel)\n            </a>\n            <a href="/api/v1/admin/exports/payments?event_id=' + (stats.data.current_event_id || '') + '" target="_blank"\n               class="px-5 py-2.5 rounded border border-gray-300 text-gray-600 hover:border-gray-400 transition-colors font-display uppercase tracking-wide text-sm">\n              Export Transaksi (Excel)\n            </a>\n          </div>\n\n          <!-- Recent payments -->\n          <div class="bg-white rounded-xl border border-gray-200 overflow-hidden">\n            <div class="px-5 py-4 border-b border-gray-100">\n              <h2 class="font-display font-semibold text-lg text-navy">Transaksi Terbaru</h2>\n            </div>\n            <div class="overflow-x-auto">\n              <table class="w-full text-sm">\n                <thead>\n                  <tr class="text-left text-xs text-gray-400 uppercase tracking-wide border-b border-gray-100">\n                    <th class="px-5 py-3">Invoice</th>\n                    <th class="px-5 py-3">Tim</th>\n                    <th class="px-5 py-3">Paket</th>\n                    <th class="px-5 py-3 text-right">Total</th>\n                    <th class="px-5 py-3 text-right">Vote</th>\n                    <th class="px-5 py-3">Status</th>\n                    <th class="px-5 py-3">Waktu</th>\n                  </tr>\n                </thead>\n                <tbody id="payments-body">\n                  ' + renderPayments(payments.data || []) + '\n                </tbody>\n              </table>\n            </div>\n          </div>\n        </section>\n      ');

    } catch (e) {
      app.innerHTML = '<div class="p-10 text-center text-red-600">Gagal memuat dashboard: ' + e.message + '</div>';
    }
  }

  function renderPayments(list) {
    if (!list.length) return '<tr><td colspan="7" class="px-5 py-8 text-center text-gray-400 text-sm">Belum ada transaksi.</td></tr>';
    return list.map(function(p) {
      var statusClass = p.status === 'SUCCESS' ? 'bg-emerald-50 text-emerald-600' : p.status === 'PENDING' ? 'bg-amber-50 text-amber-600' : 'bg-gray-100 text-gray-500';
      return '<tr class="border-b border-gray-50 last:border-0">' +
        '<td class="px-5 py-3 font-mono text-xs text-gray-500">' + p.id + '</td>' +
        '<td class="px-5 py-3 font-medium text-navy">' + (p.team_name || '') + '</td>' +
        '<td class="px-5 py-3 text-gray-500">' + (p.package || '') + '</td>' +
        '<td class="px-5 py-3 text-right font-score text-navy">Rp ' + (p.amount || 0).toLocaleString('id-ID') + '</td>' +
        '<td class="px-5 py-3 text-right font-score text-brand">' + (p.votes || 0) + '</td>' +
        '<td class="px-5 py-3"><span class="inline-block px-2.5 py-1 rounded-full text-xs font-medium ' + statusClass + '">' + (p.status || '') + '</span></td>' +
        '<td class="px-5 py-3 text-xs text-gray-400">' + (p.created_at ? new Date(p.created_at).toLocaleString('id-ID') : '') + '</td>' +
      '</tr>';
    }).join('');
  }

  window.logout = function() {
    setToken('');
    window.location.href = '/admin/login';
  };

  loadDashboard();
})();
