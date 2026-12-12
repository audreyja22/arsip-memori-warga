# Catatan Update — Arsip Memori Warga

## Yang baru di update ini

1. **Halaman "Arsip saya"** (`/arsip-saya/`) — kontributor bisa pantau semua arsipnya
   lengkap dengan badge status (draft / menunggu / tayang / ditolak / ditutup) dan status izinnya.
2. **Live search + chips filter** — daftar arsip terfilter saat mengetik (debounce 300ms,
   tanpa reload), filter jenis jadi chip yang bisa diklik, dan URL tetap ter-update.
3. **Pagination** — 12 arsip per halaman, tautan halaman menjaga parameter pencarian.
4. **Detail arsip lebih hidup**:
   - Foto bisa di-klik untuk mode layar penuh (lightbox).
   - Audio (cerita lisan) punya tombol putar langsung di halaman.
   - PDF ditampilkan dalam viewer, bukan cuma link unduh.
5. **Komentar warga** ("Ingatan warga") — pengunjung bisa menambah cerita di bawah arsip.
   Admin bisa menyembunyikan/menampilkan komentar lewat menu Komentar di admin.
6. **Halaman daftar akun** (`/daftar-akun/`) — orang baru bisa registrasi, langsung login.
7. **Toast notifikasi** — pesan sukses muncul sebagai toast yang hilang sendiri.
8. **Perbaikan**: `requirements.txt` yang tadinya UTF-16 (bisa gagal `pip install`)
   sudah dikonversi ke UTF-8; file teks dinormalisasi ke LF; ditambah 12 unit test
   di `arsip/tests.py` (akses embargo/komunitas/tertutup, komentar, arsip-saya,
   registrasi, live search).

## File yang berubah / baru

- `arsip/models.py` — model `Komentar`
- `arsip/forms.py` — `KomentarForm`, `RegistrasiForm`
- `arsip/views.py` — `arsip_saya`, `registrasi`, komentar, pagination, ajax, deteksi tipe berkas
- `arsip/urls.py` — route `arsip-saya/` dan `daftar-akun/`
- `arsip/admin.py` — moderasi komentar
- `arsip/templates/arsip/` — `base.html`, `daftar.html`, `daftar_hasil.html` (baru),
  `detail.html`, `arsip_saya.html` (baru)
- `arsip/templates/registration/registrasi.html` (baru)
- `arsip/migrations/0003_komentar.py` (baru — **jangan lupa `manage.py migrate`**)
- `arsip/tests.py` — 12 unit test
- `config/settings_sqlite.py` (baru — opsi DB tanpa PostgreSQL)

## Cara menjalankan

```bash
python -m venv venv
venv\Scripts\activate          # Windows (Linux/Mac: source venv/bin/activate)
pip install -r requirements.txt

# Kalau pakai PostgreSQL seperti biasa:
python manage.py migrate
python manage.py runserver

# Kalau belum pasang PostgreSQL, pakai SQLite:
python manage.py migrate --settings=config.settings_sqlite
python manage.py runserver --settings=config.settings_sqlite

# Jalankan test:
python manage.py test --settings=config.settings_sqlite
```

Catatan: setelah update ini wajib `migrate` karena ada tabel komentar baru.
