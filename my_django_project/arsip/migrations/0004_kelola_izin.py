import django.db.models.deletion
from django.db import migrations, models

import arsip.models


def isi_kode(apps, schema_editor):
    """Beri kode unik ke persetujuan yang sudah ada sebelum kolom dibuat unik."""
    Persetujuan = apps.get_model('arsip', 'Persetujuan')
    dipakai = set()
    for p in Persetujuan.objects.all():
        kode = arsip.models.buat_kode()
        while kode in dipakai:
            kode = arsip.models.buat_kode()
        dipakai.add(kode)
        p.kode = kode
        p.save(update_fields=['kode'])


class Migration(migrations.Migration):

    dependencies = [
        ('arsip', '0003_komentar'),
    ]

    operations = [
        migrations.AddField(
            model_name='persetujuan',
            name='nama_tampil',
            field=models.CharField(
                choices=[('lengkap', 'Nama lengkap'), ('inisial', 'Inisial saja'), ('anonim', 'Tanpa nama')],
                default='lengkap', max_length=10,
            ),
        ),
        migrations.AddField(
            model_name='persetujuan',
            name='kode',
            field=models.CharField(editable=False, max_length=12, null=True),
        ),
        migrations.RunPython(isi_kode, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='persetujuan',
            name='kode',
            field=models.CharField(
                default=arsip.models.buat_kode, editable=False, max_length=12, unique=True,
            ),
        ),
        migrations.CreateModel(
            name='PermintaanIzin',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('jenis', models.CharField(
                    choices=[('akses', 'Ubah siapa yang boleh melihat'), ('nama', 'Ubah cara nama ditampilkan'),
                             ('wajah', 'Samarkan wajah atau bagian lain'), ('tarik', 'Tarik izin'),
                             ('hapus', 'Hapus berkas permanen')], max_length=10)),
                ('rincian', models.TextField(blank=True)),
                ('status', models.CharField(
                    choices=[('masuk', 'Menunggu admin'), ('diproses', 'Sedang diproses'), ('selesai', 'Selesai')],
                    default='masuk', max_length=10)),
                ('tanggal', models.DateTimeField(auto_now_add=True)),
                ('persetujuan', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE, related_name='permintaan', to='arsip.persetujuan')),
            ],
            options={'verbose_name': 'permintaan izin', 'verbose_name_plural': 'permintaan izin', 'ordering': ('-tanggal',)},
        ),
    ]
