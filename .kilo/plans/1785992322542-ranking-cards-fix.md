# Flow Testing — Donatur & Leaderboard Ranking 4+

## Persiapan
1. Jalankan server lokal
2. Buka browser ke `http://localhost:8000/events?event_id=<event_id>`
   - Jika belum tahu event_id, buka `http://localhost:8000/events` lalu pilih event aktif
3. Buka Developer Tools: **F12** → tab **Console** & **Network**

---

## Test 1: Verifikasi Data API Donatur

**Langkah:**
1. Buka tab **Console** (F12)
2. Jalankan:
   ```javascript
   // Ganti dengan event_id yang sedang aktif
   const eventId = new URLSearchParams(window.location.search).get('event_id');
   fetch(`/api/v1/events/${eventId}/donors`)
     .then(r => r.json())
     .then(d => console.log('Donors API:', d));
   ```
3. Atau via Network tab:
   - Klik tab **Donatur**
   - Cari request ke `/api/v1/events/{event_id}/donors`
   - Klik request → **Response**

**Yang diharapkan:**
```json
{
  "success": true,
  "data": {
    "event_id": "evt_...",
    "entries": [
      {"name": "Citra Dewi", "rank": 1, "amount": 3200000, ...},
      {"name": "Andi Wijaya", "rank": 2, ...},
      {"name": "Budi Santoso", "rank": 3, ...},
      {"name": "Eka Putri", "rank": 4, ...},
      {"name": "Gita Olivia", "rank": 5, ...},
      {"name": "Dina Rahayu", "rank": 6, ...},
      {"name": "Fajar Nugroho", "rank": 7, ...}
    ]
  }
}
```

**Jika rank 4+ tidak ada di response:** Masalah di backend (`build_donors`).
**Jika rank 4+ ada di response tapi tidak tampil:** Masalah di frontend (Alpine.js reactivity).

---

## Test 2: Verifikasi Data Alpine.js

**Langkah:**
1. Buka tab **Donatur**
2. Di Console, jalankan:
   ```javascript
   // Akses Alpine component
   const el = document.querySelector('[x-data]');
   const alpine = el.__x;
   
   console.log('dataDonatur:', alpine.dataDonatur);
   console.log('currentData:', alpine.currentData);
   console.log('rankingData:', alpine.rankingData);
   console.log('filter test:', alpine.dataDonatur.filter(d => d.rank > 3));
   ```

**Yang diharapkan:**
- `dataDonatur`: array berisi 7 donatur
- `currentData`: sama dengan `dataDonatur` (karena tab aktif = donatur)
- `rankingData` / filter test: array berisi donatur rank 4–7

**Jika `dataDonatur` kosong:** Masalah di `fetchIfNeeded` / API.
**Jika `dataDonatur` berisi data tapi `currentData` null:** Bug di getter `currentData`.
**Jika `rankingData` / filter kosong:** Bug di filter/rank value.

---

## Test 3: Verifikasi DOM Rendering

**Langkah:**
1. Buka tab **Donatur**
2. Di Console, jalankan:
   ```javascript
   // Cek elemen ranking cards yang dirender
   const cards = document.querySelectorAll('[x-for*="rank > 3"]');
   console.log('Ranking cards rendered:', cards.length);
   
   // Atau cek semua card donatur
   const allCards = document.querySelectorAll('.space-y-4 > div');
   console.log('All cards in ranking section:', allCards.length);
   ```
3. Atau inspeksi manual:
   - Klik kanan pada area ranking cards → **Inspect**
   - Cek apakah ada `<div class="bg-white rounded-2xl...">` untuk rank 4+

**Yang diharapkan:**
- 4 card ranking (rank 4, 5, 6, 7)

**Jika DOM kosong:** Filter `x-for` tidak bekerja.
**Jika DOM berisi card tapi `display: none`:** Ada `x-show` atau CSS yang menyembunyikan.

---

## Test 4: Verifikasi Leaderboard Tab

**Langkah:**
1. Klik tab **Leaderboard**
2. Ulangi Test 1–3 untuk leaderboard:
   ```javascript
   fetch(`/api/v1/leaderboard?event_id=${eventId}`)
     .then(r => r.json())
     .then(d => console.log('Leaderboard API:', d));
   ```
3. Cek console:
   ```javascript
   console.log('dataLeaderboard:', alpine.dataLeaderboard);
   console.log('rankingData:', alpine.rankingData);
   ```

**Yang diharapkan:**
- API response berisi `entries` dengan rank 1–N
- Ranking cards menampilkan rank 4+

---

## Test 5: Cek Error di Console

**Langkah:**
1. Buka tab **Console** (F12)
2. Refresh halaman (F5)
3. Klik masing-masing tab: **Peserta**, **Leaderboard**, **Donatur**
4. Dokumentasikan error apa yang muncul

**Error yang sudah diperbaiki:**
- `Cannot read properties of undefined (reading 'id')` → Sudah diperbaiki dengan guard `currentData[0] ? ... : '#'`

---

## Test 6: Hard Refresh & Cache

**Langkah:**
1. Tekan **Ctrl + Shift + R** (hard refresh)
2. Atau buka **Incognito/Private window**
3. Ulangi Test 1–5

---

## Checklist Cepat

| No | Check | Expected | Status |
|---|---|---|---|
| 1 | API `/donors` return rank 4+ | Ada 7 entries | ☐ |
| 2 | `alpine.dataDonatur` berisi 7 item | 7 items | ☐ |
| 3 | `alpine.currentData` tidak null | Array | ☐ |
| 4 | `alpine.rankingData` / filter return 4 item | 4 items | ☐ |
| 5 | DOM ranking cards ada 4 elemen | 4 cards | ☐ |
| 6 | Leaderboard API return rank 4+ | Ada entries | ☐ |
| 7 | Console tidak ada error Alpine.js | Clean | ☐ |
| 8 | Hard refresh tetap tampil | Ya | ☐ |

---

## Troubleshooting Cepat

| Gejala | Kemungkinan | Solusi |
|---|---|---|
| API response kosong | Data dummy belum di-seed | Jalankan `python -m app.seeds run demo` |
| API response ada, tapi Alpine kosong | `fetchIfNeeded` gagal | Cek Network tab, pastikan 200 OK |
| Alpine data ada, DOM kosong | `x-for` / filter error | Cek Console untuk Alpine Expression Error |
| DOM ada tapi `display: none` | CSS/`x-show` issue | Inspect element, cek computed style |
| Error `Cannot read 'id'` | Bug di template | Sudah diperbaiki, hard refresh |

---

## Catatan
- Event ID saat ini: `evt_f27bce6d8690` (dari seed terbaru)
- Jika event_id di URL berbeda, ganti di semua test di atas
- Pastikan server running di `http://localhost:8000`
