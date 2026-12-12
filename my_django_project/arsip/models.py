import secrets

from django.conf import settings
from django.db import models

# Tanpa huruf/angka yang mudah tertukar (0/o, 1/l/i) supaya kode mudah diketik ulang.
ALFABET_KODE = 'abcdefghjkmnpqrstuvwxyz23456789'


def buat_kode():
    return ''.join(secrets.choice(ALFABET_KODE) for _ in range(12))


class Arsip(models.Model):
    class Jenis(models.TextChoices):
        FOTO = 'foto', 'Foto'
        CERITA = 'cerita', 'Cerita lisan'
        DOKUMEN = 'dokumen', 'Dokumen / arsip keluarga'

    class KategoriRisiko(models.TextChoices):
        PUBLIK = 'publik', 'Ruang publik'
        PROPERTI = 'properti', 'Properti pribadi'
        ORANG = 'orang', 'Orang / area privat'

    class TingkatAkses(models.TextChoices):
        PUBLIK = 'publik', 'Publik'
        KOMUNITAS = 'komunitas', 'Komunitas (harus login)'
        TERTUTUP = 'tertutup', 'Tertutup'

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        MENUNGGU = 'menunggu', 'Menunggu review'
        TAYANG = 'tayang', 'Tayang'
        DITOLAK = 'ditolak', 'Ditolak'
        DITUTUP = 'ditutup', 'Ditutup'

    judul = models.CharField(max_length=200)
    jenis = models.CharField(max_length=20, choices=Jenis.choices)
    tahun = models.PositiveIntegerField(null=True, blank=True)
    wilayah = models.CharField(max_length=100)
    deskripsi = models.TextField(blank=True)
    berkas = models.FileField(upload_to='arsip/', blank=True)
    kategori_risiko = models.CharField(max_length=20, choices=KategoriRisiko.choices)
    tingkat_akses = models.CharField(
        max_length=20, choices=TingkatAkses.choices, default=TingkatAkses.TERTUTUP
    )
    tanggal_embargo = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.DRAFT
    )
    kontributor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='arsip_diunggah',
    )
    dibuat = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.judul

    class Meta:
        verbose_name = 'arsip'
        verbose_name_plural = 'arsip'


class Persetujuan(models.Model):
    class Hubungan(models.TextChoices):
        NARASUMBER = 'narasumber', 'Narasumber / pemilik sendiri'
        KELUARGA = 'keluarga', 'Keluarga / ahli waris'
        PEMILIK = 'pemilik', 'Pemilik properti'

    class Status(models.TextChoices):
        MENUNGGU = 'menunggu', 'Menunggu konfirmasi'
        AKTIF = 'aktif', 'Aktif'
        DICABUT = 'dicabut', 'Dicabut'

    class NamaTampil(models.TextChoices):
        LENGKAP = 'lengkap', 'Nama lengkap'
        INISIAL = 'inisial', 'Inisial saja'
        ANONIM = 'anonim', 'Tanpa nama'

    arsip = models.ForeignKey(
        Arsip, on_delete=models.CASCADE, related_name='persetujuan'
    )
    nama_pemberi = models.CharField(max_length=150)
    kontak_pemberi = models.CharField(max_length=100)
    hubungan = models.CharField(max_length=20, choices=Hubungan.choices)
    bukti = models.FileField(upload_to='bukti/', blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.MENUNGGU
    )
    tanggal = models.DateTimeField(auto_now_add=True)
    # Kode rahasia untuk halaman kelola izin (tanpa perlu akun).
    kode = models.CharField(max_length=12, unique=True, default=buat_kode, editable=False)
    nama_tampil = models.CharField(
        max_length=10, choices=NamaTampil.choices, default=NamaTampil.LENGKAP
    )

    def __str__(self):
        return f'{self.nama_pemberi} untuk {self.arsip}'

    def nama_untuk(self, mode=None):
        """Nama pemberi izin sebagaimana tampil di publik."""
        mode = mode or self.nama_tampil
        if mode == self.NamaTampil.ANONIM:
            return 'Narasumber (nama tidak ditampilkan)'
        if mode == self.NamaTampil.INISIAL:
            kata = self.nama_pemberi.split()
            return ''.join(f'{k[0].upper()}.' for k in kata) or 'Narasumber'
        return self.nama_pemberi

    class Meta:
        verbose_name = 'persetujuan'
        verbose_name_plural = 'persetujuan'


class PermintaanIzin(models.Model):
    """Jejak setiap perubahan yang diminta pemberi izin lewat halaman kelola izin."""

    class Jenis(models.TextChoices):
        AKSES = 'akses', 'Ubah siapa yang boleh melihat'
        NAMA = 'nama', 'Ubah cara nama ditampilkan'
        WAJAH = 'wajah', 'Samarkan wajah atau bagian lain'
        TARIK = 'tarik', 'Tarik izin'
        HAPUS = 'hapus', 'Hapus berkas permanen'

    class Status(models.TextChoices):
        MASUK = 'masuk', 'Menunggu admin'
        DIPROSES = 'diproses', 'Sedang diproses'
        SELESAI = 'selesai', 'Selesai'

    persetujuan = models.ForeignKey(
        Persetujuan, on_delete=models.CASCADE, related_name='permintaan'
    )
    jenis = models.CharField(max_length=10, choices=Jenis.choices)
    rincian = models.TextField(blank=True)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.MASUK
    )
    tanggal = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.get_jenis_display()} ({self.persetujuan.nama_pemberi})'

    class Meta:
        verbose_name = 'permintaan izin'
        verbose_name_plural = 'permintaan izin'
        ordering = ('-tanggal',)


class Keberatan(models.Model):
    class Status(models.TextChoices):
        MASUK = 'masuk', 'Masuk'
        DIPROSES = 'diproses', 'Diproses'
        SELESAI = 'selesai', 'Selesai'

    arsip = models.ForeignKey(
        Arsip, on_delete=models.CASCADE, related_name='keberatan'
    )
    pengaju = models.CharField(max_length=150)
    alasan = models.TextField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.MASUK
    )
    tanggal = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Keberatan {self.pengaju} atas {self.arsip}'

    class Meta:
        verbose_name = 'keberatan'
        verbose_name_plural = 'keberatan'


class Komentar(models.Model):
    class Status(models.TextChoices):
        TAMPIL = 'tampil', 'Tampil'
        DISEMBUNYIKAN = 'disembunyikan', 'Disembunyikan'

    arsip = models.ForeignKey(
        Arsip, on_delete=models.CASCADE, related_name='komentar'
    )
    nama = models.CharField(max_length=100)
    isi = models.TextField(max_length=1000)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.TAMPIL
    )
    waktu = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Komentar {self.nama} di {self.arsip}'

    class Meta:
        verbose_name = 'komentar'
        verbose_name_plural = 'komentar'
        ordering = ('waktu',)


class LogPerubahan(models.Model):
    arsip = models.ForeignKey(
        Arsip, on_delete=models.CASCADE, related_name='log'
    )
    pengguna = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    aksi = models.CharField(max_length=200)
    waktu = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.aksi} ({self.waktu:%d/%m/%Y %H:%M})'

    class Meta:
        verbose_name = 'log perubahan'
        verbose_name_plural = 'log perubahan'