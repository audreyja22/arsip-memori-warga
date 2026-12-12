# Arsip Digital Memori Warga (Kelompok 6)

Website arsip digital berbasis **Django** untuk mendokumentasikan foto lama, cerita lisan, dan arsip keluarga dengan alur kurasi, *informed consent*, serta pengaturan tingkat akses.

## Struktur Folder

- `my_django_project/` — proyek Django utama
  - `config/` — konfigurasi (`settings.py`, `urls.py`, `wsgi.py`)
  - `arsip/` — aplikasi utama (model, views, forms, templates, tests, admin)
  - `requirements.txt` — daftar dependensi Python
  - `.env.example` — contoh environment variable untuk production

## Menjalankan di Lokal

Masuk ke folder `my_django_project`:

```bash
cd my_django_project
```

Aktifkan virtual environment dan install dependensi (jika belum):

```bash
# Windows
venv\Scripts\activate
pip install -r requirements.txt
```

Jalankan migrasi database (default memakai SQLite `db.sqlite3`), buat akun admin jika perlu, lalu jalankan server:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Menjalankan unit test:

```bash
python manage.py test arsip
```

## Deploy Gratis (GitHub + PythonAnywhere)

1. **Push ke GitHub**:
   - File `.gitignore` sudah disiapkan agar `venv/`, `db.sqlite3`, `media/`, dan `.env` tidak ikut ter-upload.
   - Inisialisasi git di folder root (`maubenerin-diperbarui-v2`) lalu push ke repository GitHub.

2. **Setup di PythonAnywhere (Free Tier)**:
   - Buka **Bash console** di PythonAnywhere, lalu clone repo GitHub kamu:
     ```bash
     git clone https://github.com/<username>/<nama-repo>.git
     cd <nama-repo>/my_django_project
     python3.12 -m venv venv
     source venv/bin/activate
     pip install -r requirements.txt
     ```
   - Buat file `.env` dari `.env.example`:
     ```bash
     cp .env.example .env
     ```
     Edit `.env`, isi `DJANGO_SECRET_KEY` dengan string acak, `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS=<username>.pythonanywhere.com`, dan `DJANGO_CSRF_TRUSTED_ORIGINS=https://<username>.pythonanywhere.com`.
   - Jalankan migrasi dan kumpulkan file statis:
     ```bash
     python manage.py migrate
     python manage.py collectstatic --noinput
     python manage.py createsuperuser
     ```
   - Di tab **Web** PythonAnywhere:
     - **Virtualenv**: arahkan ke `/home/<username>/<nama-repo>/my_django_project/venv`
     - **WSGI configuration file**: tambahkan `sys.path` ke `/home/<username>/<nama-repo>/my_django_project`, set `DJANGO_SETTINGS_MODULE = 'config.settings'`, lalu `from django.core.wsgi import get_wsgi_application; application = get_wsgi_application()`.
     - **Static files**:
       - URL `/static/` -> `/home/<username>/<nama-repo>/my_django_project/staticfiles`
       - URL `/media/` -> `/home/<username>/<nama-repo>/my_django_project/media`
   - Klik **Reload** pada tab Web.
