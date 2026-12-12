# Arsip Digital Memori Warga

Website arsip digital berbasis **Django** untuk mendokumentasikan memori kolektif warga (foto lama, cerita lisan, dan arsip keluarga) dengan alur kurasi, *informed consent*, serta pengaturan tingkat akses.

## Menjalankan di Lokal

```bash
cd my_django_project
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Menjalankan unit test:

```bash
python manage.py test arsip
```
