# 🎁 PromoRadar ID

Agregator promo, voucher, dan cashback dari e-wallet & merchant di Indonesia —
satu dashboard, bukan buka 5 aplikasi buat cek diskon hari ini. Serverless
penuh: data diambil, dipublikasikan, dan dinotifikasi otomatis lewat
**GitHub Actions**, ditampilkan lewat **GitHub Pages**.

**Demo:** aktifkan GitHub Pages dari folder `docs/`, lalu buka
`https://<username>.github.io/promoradar-id/`.

## Fitur

- Agregasi otomatis dari halaman promo publik beberapa platform (lihat
  [Sumber data](#sumber-data--legalitas) di bawah).
- Dashboard pencarian & filter per platform, auto-refresh tiap 5 menit.
- Notifikasi **Telegram** otomatis setiap kali ada promo baru terdeteksi.
- 100% serverless: job terjadwal GitHub Actions (tiap jam) yang mengambil
  data, meng-commit snapshot, dan mengirim notifikasi — tidak perlu VPS.
- Arsitektur sumber-data pluggable (`scripts/sources/`) — gampang nambah
  platform baru tanpa menyentuh orkestrator utama.

## Cara pakai

1. **Fork / clone** repo ini.
2. Aktifkan **GitHub Pages**: Settings → Pages → Source: `Deploy from a branch`,
   branch `main`, folder `/docs`.
3. (Opsional, untuk notifikasi Telegram)
   - Buat bot via [@BotFather](https://t.me/BotFather), catat token-nya.
   - Dapatkan `chat_id` kamu lewat [@userinfobot](https://t.me/userinfobot).
   - Di repo GitHub: Settings → Secrets and variables → Actions, tambah
     Secret `TELEGRAM_BOT_TOKEN` dan `TELEGRAM_CHAT_ID`.
4. Aktifkan tab **Actions** (untuk fork, klik "I understand, enable workflow").
5. Jalankan workflow sekali manual (`Actions` → `Update data promo` →
   `Run workflow`) untuk mengisi `docs/data/latest.json` pertama kali.

Jalan pertama kali selalu jadi "baseline" (tidak kirim notifikasi untuk promo
yang sudah ada), supaya kamu tidak dibanjiri puluhan notifikasi sekaligus.
Setelah itu, hanya promo *baru* yang memicu notifikasi.

## Sumber data & legalitas

Setiap scraper HANYA mengambil dari halaman/endpoint publik yang memang
ditujukan untuk ditampilkan ke siapa saja (halaman marketing promo), tanpa
login, tanpa membypass autentikasi apa pun:

| Sumber | Yang diambil | Cara |
|---|---|---|
| **GoPay** | `gopay.co.id/promo` | Halaman di-render server-side (Nuxt SSR) — HTML-nya sendiri sudah memuat tabel syarat & ketentuan tiap promo, cukup satu `GET` biasa. |
| **LinkAja** | `linkaja.id/promo` | Halaman memuat kartu promonya lewat endpoint JSON publik `linkaja.id/promo/load_data/<offset>` yang dipakai browser pengunjung biasa. |

Interval polling dibuat santai (1x/jam) supaya tidak membebani server sumber.
Proyek ini **tidak berafiliasi** dengan GoPay, LinkAja, atau merchant manapun
yang disebut; semua merek dagang milik pemiliknya masing-masing. Promo yang
ditampilkan bisa berubah atau kadaluarsa — selalu cek syarat & ketentuan resmi
sebelum bertransaksi.

### Menambah sumber baru

Beberapa platform besar (Shopee, Tokopedia, DANA, OVO, ShopeePay) merender
halaman promonya murni lewat JavaScript di sisi klien, jadi butuh headless
browser (mis. Playwright) atau reverse-engineering endpoint API mobile untuk
diambil — di luar scope v1 ini. Kontribusi untuk menambah sumber baru sangat
diterima: buat modul baru di `scripts/sources/<nama>.py` dengan fungsi
`fetch() -> list[Promo]` (lihat `scripts/sources/base.py` untuk skema
`Promo`), lalu daftarkan di `SOURCES` pada `scripts/fetch_promos.py`.

## Menjalankan secara lokal

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install pytest
python -m pytest tests/ -v
cp .env.example .env        # isi token Telegram kalau mau tes notifikasi
python scripts/fetch_promos.py
```

Lalu buka `docs/index.html` langsung di browser (atau
`python -m http.server --directory docs`) untuk melihat dashboard.

## Struktur proyek

```
.github/workflows/update.yml   # job terjadwal: fetch → commit → notify
scripts/sources/base.py        # skema Promo + id dedup
scripts/sources/gopay.py       # scraper GoPay
scripts/sources/linkaja.py     # scraper LinkAja
scripts/fetch_promos.py        # orkestrator: gabung semua sumber, tulis snapshot
scripts/state.json             # id promo yang sudah pernah dinotifikasi
docs/index.html                # dashboard (di-serve oleh GitHub Pages)
docs/data/latest.json          # snapshot promo terbaru (auto-generated)
tests/fixtures/                # HTML/JSON asli untuk test parsing offline
```

## Lisensi

MIT — lihat [LICENSE](LICENSE).
