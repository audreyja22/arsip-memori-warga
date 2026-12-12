from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Arsip, Keberatan, Komentar, Persetujuan


class ArsipForm(forms.ModelForm):
    kategori_risiko = forms.ChoiceField(
        label='Apa isi arsip ini?',
        choices=[
            ('publik', 'Tempat umum'),
            ('properti', 'Rumah atau bangunan pribadi'),
            ('orang', 'Orang atau cerita seseorang'),
        ],
        widget=forms.RadioSelect,
    )
    nama_pemberi = forms.CharField(
        label='Nama pemberi izin', max_length=150, required=False
    )
    kontak_pemberi = forms.CharField(
        label='Kontak pemberi izin (WhatsApp atau email)',
        max_length=100,
        required=False,
    )
    hubungan = forms.ChoiceField(
        label='Hubungan pemberi izin dengan arsip',
        choices=[('', '---------')] + Persetujuan.Hubungan.choices,
        required=False,
    )
    bukti = forms.FileField(
        label='Bukti izin (foto formulir atau rekaman, opsional)',
        required=False,
    )
    hak_unggah = forms.BooleanField(
        label='Saya berhak membagikan arsip ini dan bertanggung jawab atas keterangan di atas.'
    )

    class Meta:
        model = Arsip
        fields = [
            'kategori_risiko', 'judul', 'jenis', 'tahun', 'wilayah',
            'deskripsi', 'berkas', 'tingkat_akses', 'tanggal_embargo',
        ]
        widgets = {
            'deskripsi': forms.Textarea(attrs={'rows': 4}),
            'tanggal_embargo': forms.DateInput(attrs={'type': 'date'}),
        }
        labels = {
            'jenis': 'Jenis arsip',
            'wilayah': 'Kampung atau RW',
            'berkas': 'Berkas (foto atau dokumen)',
            'tingkat_akses': 'Siapa yang boleh melihat?',
            'tanggal_embargo': 'Baru boleh dilihat mulai tanggal',
        }
        help_texts = {
            'wilayah': 'Cukup nama kampung atau RW. Jangan tulis alamat lengkap atau nomor rumah.',
            'tanggal_embargo': 'Opsional. Arsip baru bisa dilihat setelah tanggal ini.',
        }

    def clean(self):
        data = super().clean()
        kategori = data.get('kategori_risiko')
        hubungan = data.get('hubungan')

        if kategori == Arsip.KategoriRisiko.ORANG:
            for nama in ('nama_pemberi', 'kontak_pemberi', 'hubungan'):
                if not data.get(nama):
                    self.add_error(nama, 'Wajib diisi untuk arsip yang memuat orang.')
            if hubungan == Persetujuan.Hubungan.PEMILIK:
                self.add_error(
                    'hubungan',
                    'Untuk arsip yang memuat orang, pilih narasumber atau keluarga.',
                )
        elif kategori == Arsip.KategoriRisiko.PROPERTI:
            isian = [data.get('nama_pemberi'), data.get('kontak_pemberi'), hubungan]
            if any(isian) and not all(isian):
                self.add_error(
                    None,
                    'Isian izin pemilik harus lengkap. Kosongkan semuanya kalau kamu belum mengenal pemiliknya.',
                )
        return data

class KeberatanForm(forms.ModelForm):
    class Meta:
        model = Keberatan
        fields = ['pengaju', 'alasan']
        labels = {
            'pengaju': 'Nama dan kontak kamu',
            'alasan': 'Alasan keberatan',
        }
        widgets = {'alasan': forms.Textarea(attrs={'rows': 3})}


class KomentarForm(forms.ModelForm):
    class Meta:
        model = Komentar
        fields = ['nama', 'isi']
        labels = {
            'nama': 'Nama kamu',
            'isi': 'Ceritakan ingatanmu tentang arsip ini',
        }
        widgets = {
            'isi': forms.Textarea(attrs={'rows': 3, 'maxlength': 1000}),
        }
        help_texts = {
            'nama': 'Boleh nama panggilan.',
        }


class RegistrasiForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        fields = ['username', 'first_name']
        labels = {'first_name': 'Nama lengkap (opsional)'}