from datetime import timedelta

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Arsip, Komentar, PermintaanIzin, Persetujuan


def buat_user(username='budi'):
    sudah_ada = User.objects.filter(username=username).first()
    if sudah_ada:
        return sudah_ada
    return User.objects.create_user(username=username, password='rahasia123')


def buat_arsip(**kwargs):
    isi = {
        'judul': 'Balai kampung dulu',
        'jenis': 'foto',
        'wilayah': 'Kampung Melayu',
        'kategori_risiko': 'publik',
        'tingkat_akses': 'publik',
        'status': 'tayang',
        'kontributor': buat_user('penunggah'),
    }
    isi.update(kwargs)
    return Arsip.objects.create(**isi)


class TestAksesArsip(TestCase):
    def setUp(self):
        self.user = buat_user()
        self.client = Client()

    def test_publik_tayang_terlihat_tanpa_login(self):
        arsip = buat_arsip()
        response = self.client.get(reverse('detail_arsip', args=[arsip.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, arsip.judul)

    def test_akses_komunitas_tersembunyi_dari_anonim(self):
        arsip = buat_arsip(tingkat_akses='komunitas')
        response = self.client.get(reverse('detail_arsip', args=[arsip.pk]))
        self.assertEqual(response.status_code, 404)

    def test_embargo_belum_lewat_belum_tayang(self):
        arsip = buat_arsip(
            tanggal_embargo=timezone.localdate() + timedelta(days=7)
        )
        response = self.client.get(reverse('detail_arsip', args=[arsip.pk]))
        self.assertEqual(response.status_code, 404)

    def test_embargo_sudah_lewat_tayang(self):
        arsip = buat_arsip(
            tanggal_embargo=timezone.localdate() - timedelta(days=1)
        )
        response = self.client.get(reverse('detail_arsip', args=[arsip.pk]))
        self.assertEqual(response.status_code, 200)

    def test_status_bukan_tayang_tersembunyi(self):
        arsip = buat_arsip(status='menunggu')
        response = self.client.get(reverse('detail_arsip', args=[arsip.pk]))
        self.assertEqual(response.status_code, 404)


class TestKomentar(TestCase):
    def setUp(self):
        self.client = Client()
        self.arsip = buat_arsip()

    def test_kirim_komentar_tampil(self):
        response = self.client.post(
            reverse('detail_arsip', args=[self.arsip.pk]),
            {'nama': 'Si Denok', 'isi': 'Dulu tiap sore main di sini.'},
        )
        self.assertRedirects(
            response, reverse('detail_arsip', args=[self.arsip.pk])
        )
        self.assertEqual(self.arsip.komentar.count(), 1)
        self.assertContains(
            self.client.get(reverse('detail_arsip', args=[self.arsip.pk])),
            'Dulu tiap sore main di sini.',
        )

    def test_komentar_disembunyikan_tidak_tampil(self):
        Komentar.objects.create(
            arsip=self.arsip, nama='anon', isi='cek',
            status=Komentar.Status.DISEMBUNYIKAN,
        )
        response = self.client.get(reverse('detail_arsip', args=[self.arsip.pk]))
        self.assertNotContains(response, 'cek')


class TestArsipSaya(TestCase):
    def setUp(self):
        self.user = buat_user()
        self.client = Client()

    def test_harus_login(self):
        response = self.client.get(reverse('arsip_saya'))
        self.assertEqual(response.status_code, 302)

    def test_menampilkan_arsip_milik_sendiri(self):
        arsip = buat_arsip(kontributor=self.user, status='menunggu')
        self.client.force_login(self.user)
        response = self.client.get(reverse('arsip_saya'))
        self.assertContains(response, arsip.judul)
        self.assertContains(response, 'Menunggu review')

    def test_tidak_bocor_arsip_orang_lain(self):
        buat_arsip(kontributor=buat_user('budi2'))
        self.client.force_login(self.user)
        response = self.client.get(reverse('arsip_saya'))
        self.assertNotContains(response, 'Balai kampung dulu')


class TestRegistrasi(TestCase):
    def test_daftar_dan_langsung_login(self):
        response = self.client.post(
            reverse('registrasi'),
            {
                'username': 'denok',
                'password1': 'sandal-jepit-88',
                'password2': 'sandal-jepit-88',
            },
        )
        self.assertRedirects(response, reverse('daftar_arsip'))
        self.assertTrue(User.objects.filter(username='denok').exists())


class TestLiveSearch(TestCase):
    def test_hasil_ajax(self):
        buat_arsip(judul='Kapal tua di dermaga')
        buat_arsip(judul='Pasar pagi')
        response = self.client.get(reverse('daftar_arsip'), {'q': 'kapal', 'ajax': '1'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Kapal tua')
        self.assertNotContains(response, 'Pasar pagi')


def buat_izin(arsip=None, **kwargs):
    arsip = arsip or buat_arsip(kategori_risiko='orang')
    isi = {
        'arsip': arsip, 'nama_pemberi': 'Sri Wahyuni', 'kontak_pemberi': '0812',
        'hubungan': 'narasumber', 'status': 'aktif',
    }
    isi.update(kwargs)
    return Persetujuan.objects.create(**isi)


class TestKelolaIzin(TestCase):
    def setUp(self):
        self.izin = buat_izin()
        self.arsip = self.izin.arsip
        self.url = reverse('kelola_izin', args=[self.izin.kode])

    def test_halaman_terbuka_tanpa_login(self):
        self.assertContains(self.client.get(self.url), self.arsip.judul)

    def test_kode_salah_404(self):
        self.assertEqual(self.client.get(reverse('kelola_izin', args=['salah'])).status_code, 404)

    def test_form_kode_menerima_format_bebas(self):
        kode = f' {self.izin.kode[:4].upper()}-{self.izin.kode[4:]} '
        r = self.client.post(reverse('kode_izin'), {'kode': kode})
        self.assertRedirects(r, self.url)

    def test_akses_hanya_boleh_diperketat(self):
        self.client.post(self.url, {'aksi': 'akses', 'tingkat_akses': 'komunitas'})
        self.arsip.refresh_from_db()
        self.assertEqual(self.arsip.tingkat_akses, 'komunitas')
        self.client.post(self.url, {'aksi': 'akses', 'tingkat_akses': 'publik'})
        self.arsip.refresh_from_db()
        self.assertEqual(self.arsip.tingkat_akses, 'komunitas')

    def test_samarkan_nama_tampil_di_detail(self):
        self.client.post(self.url, {'aksi': 'nama', 'nama_tampil': 'inisial'})
        r = self.client.get(reverse('detail_arsip', args=[self.arsip.pk]))
        self.assertContains(r, 'S.W.')
        self.assertNotContains(r, 'Sri Wahyuni')

    def test_samarkan_wajah_menyembunyikan_arsip_sampai_selesai(self):
        self.client.post(self.url, {'aksi': 'wajah', 'rincian': 'wajah anak'})
        detail = reverse('detail_arsip', args=[self.arsip.pk])
        self.assertEqual(self.client.get(detail).status_code, 404)
        PermintaanIzin.objects.update(status='selesai')
        self.assertEqual(self.client.get(detail).status_code, 200)

    def test_samarkan_wajah_wajib_diisi(self):
        self.client.post(self.url, {'aksi': 'wajah', 'rincian': ' '})
        self.assertEqual(PermintaanIzin.objects.count(), 0)

    def test_tarik_izin_menutup_arsip_dan_minta_hapus(self):
        self.client.post(self.url, {'aksi': 'tarik', 'paham': '1', 'hapus_berkas': '1'})
        self.arsip.refresh_from_db()
        self.izin.refresh_from_db()
        self.assertEqual(self.arsip.status, 'ditutup')
        self.assertEqual(self.izin.status, 'dicabut')
        self.assertTrue(PermintaanIzin.objects.filter(jenis='hapus', status='masuk').exists())
        self.assertEqual(
            self.client.get(reverse('detail_arsip', args=[self.arsip.pk])).status_code, 404
        )

    def test_tarik_izin_wajib_konfirmasi(self):
        self.client.post(self.url, {'aksi': 'tarik'})
        self.arsip.refresh_from_db()
        self.assertEqual(self.arsip.status, 'tayang')

    def test_izin_dicabut_tidak_bisa_diubah(self):
        self.client.post(self.url, {'aksi': 'tarik', 'paham': '1'})
        self.client.post(self.url, {'aksi': 'nama', 'nama_tampil': 'anonim'})
        self.izin.refresh_from_db()
        self.assertEqual(self.izin.nama_tampil, 'lengkap')


class TestTarikArsipSaya(TestCase):
    def test_kontributor_bisa_menarik_arsipnya_sendiri(self):
        user = buat_user('penunggah')
        arsip = buat_arsip()
        self.client.force_login(user)
        self.client.post(reverse('tarik_arsip_saya', args=[arsip.pk]))
        arsip.refresh_from_db()
        self.assertEqual(arsip.status, 'ditutup')

    def test_tidak_bisa_menarik_arsip_orang_lain(self):
        arsip = buat_arsip()
        self.client.force_login(buat_user('orang-lain'))
        r = self.client.post(reverse('tarik_arsip_saya', args=[arsip.pk]))
        self.assertEqual(r.status_code, 404)

    def test_arsip_saya_menampilkan_tautan_izin(self):
        izin = buat_izin()
        self.client.force_login(izin.arsip.kontributor)
        r = self.client.get(reverse('arsip_saya'))
        self.assertContains(r, izin.kode)
        self.assertContains(r, 'wa.me')

    def test_keberatan_terkirim(self):
        arsip = buat_arsip()
        r = self.client.post(
            reverse('detail_arsip', args=[arsip.pk]),
            {'ajukan-keberatan': '1', 'pengaju': 'Ani 0812', 'alasan': 'Foto ayah saya'},
        )
        self.assertRedirects(r, reverse('detail_arsip', args=[arsip.pk]))
        self.assertEqual(arsip.keberatan.count(), 1)


class TestHalamanStatis(TestCase):
    def test_halaman_umum_terbuka(self):
        for nama in ('daftar_arsip', 'prinsip', 'kode_izin', 'login', 'registrasi'):
            self.assertEqual(self.client.get(reverse(nama)).status_code, 200, nama)
