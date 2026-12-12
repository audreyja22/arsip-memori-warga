from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import F, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from urllib.parse import quote

from .forms import ArsipForm, KeberatanForm, KomentarForm, RegistrasiForm
from .models import Arsip, Komentar, LogPerubahan, PermintaanIzin, Persetujuan

ARSIP_PER_HALAMAN = 12

URUTAN = {
    'terbaru': ['-dibuat'],
    'tahun_terbaru': [F('tahun').desc(nulls_last=True), '-dibuat'],
    'tahun_terlama': [F('tahun').asc(nulls_last=True), '-dibuat'],
}
PILIHAN_URUT = [
    ('terbaru', 'Terbaru diunggah'),
    ('tahun_terbaru', 'Tahun: terbaru dulu'),
    ('tahun_terlama', 'Tahun: terlama dulu'),
]


def arsip_terlihat(user):
    """Arsip yang boleh dilihat pengguna ini."""
    hari_ini = timezone.localdate()
    akses = ['publik']
    if user.is_authenticated:
        akses.append('komunitas')
    # Arsip yang wajahnya sedang diminta disamarkan disembunyikan dulu.
    menunggu_samar = PermintaanIzin.objects.filter(
        jenis=PermintaanIzin.Jenis.WAJAH,
        status__in=[PermintaanIzin.Status.MASUK, PermintaanIzin.Status.DIPROSES],
    ).values('persetujuan__arsip_id')
    return Arsip.objects.filter(
        status=Arsip.Status.TAYANG,
        tingkat_akses__in=akses,
    ).filter(
        Q(tanggal_embargo__isnull=True) | Q(tanggal_embargo__lte=hari_ini)
    ).exclude(pk__in=menunggu_samar)


def _filter_daftar(arsip, q, wilayah, jenis, urut):
    if q:
        arsip = arsip.filter(Q(judul__icontains=q) | Q(deskripsi__icontains=q))
    if wilayah:
        arsip = arsip.filter(wilayah__icontains=wilayah)
    if jenis:
        arsip = arsip.filter(jenis=jenis)
    return arsip.order_by(*URUTAN[urut])


def daftar_arsip(request):
    arsip = arsip_terlihat(request.user)
    q = request.GET.get('q', '').strip()
    wilayah = request.GET.get('wilayah', '').strip()
    jenis = request.GET.get('jenis', '').strip()
    urut = request.GET.get('urut', 'terbaru')
    if urut not in URUTAN:
        urut = 'terbaru'
    arsip = _filter_daftar(arsip, q, wilayah, jenis, urut)

    paginator = Paginator(arsip, ARSIP_PER_HALAMAN)
    halaman = paginator.get_page(request.GET.get('halaman'))

    konteks = {
        'halaman': halaman,
        'jumlah': paginator.count,
        'jenis_pilihan': Arsip.Jenis.choices,
        'pilihan_urut': PILIHAN_URUT,
        'q': q,
        'wilayah': wilayah,
        'jenis': jenis,
        'urut': urut,
    }
    # Versi ringkas (hanya hasil) untuk live search dari JavaScript.
    if request.GET.get('ajax') == '1':
        return render(request, 'arsip/daftar_hasil.html', konteks)
    return render(request, 'arsip/daftar.html', konteks)


def detail_arsip(request, pk):
    arsip = get_object_or_404(arsip_terlihat(request.user), pk=pk)
    if request.method == 'POST':
        if 'ajukan-keberatan' in request.POST:
            form = KeberatanForm(request.POST)
            if form.is_valid():
                keberatan = form.save(commit=False)
                keberatan.arsip = arsip
                keberatan.save()
                LogPerubahan.objects.create(
                    arsip=arsip,
                    pengguna=request.user if request.user.is_authenticated else None,
                    aksi=f'Keberatan masuk dari {keberatan.pengaju}',
                )
                messages.success(
                    request,
                    'Keberatanmu sudah diterima. Admin akan menindaklanjuti.',
                )
                return redirect('detail_arsip', pk=arsip.pk)
        else:
            form_komentar = KomentarForm(request.POST)
            if form_komentar.is_valid():
                komentar = form_komentar.save(commit=False)
                komentar.arsip = arsip
                komentar.save()
                messages.success(
                    request,
                    'Terima kasih! Ingatanmu sudah tampil di bawah arsip.',
                )
                return redirect('detail_arsip', pk=arsip.pk)
    komentar_list = arsip.komentar.filter(status=Komentar.Status.TAMPIL)
    # Tentukan cara menampilkan berkas: foto, audio, pdf, atau tautan unduh.
    nama = arsip.berkas.name.lower()
    if nama.endswith(('.jpg', '.jpeg', '.png', '.gif', '.webp', '.avif')):
        tampilan_berkas = 'foto'
    elif nama.endswith(('.mp3', '.wav', '.m4a', '.ogg', '.webm')):
        tampilan_berkas = 'audio'
    elif nama.endswith('.pdf'):
        tampilan_berkas = 'pdf'
    else:
        tampilan_berkas = 'unduh'
    return render(request, 'arsip/detail.html', {
        'arsip': arsip,
        'form': KeberatanForm(),
        'form_komentar': KomentarForm(),
        'komentar_list': komentar_list,
        'tampilan_berkas': tampilan_berkas,
        'pemberi_izin': arsip.persetujuan.filter(status=Persetujuan.Status.AKTIF),
    })


@login_required
def arsip_saya(request):
    daftar = list(
        Arsip.objects.filter(kontributor=request.user)
        .prefetch_related('persetujuan')
        .order_by('-dibuat')
    )
    for a in daftar:
        for p in a.persetujuan.all():
            p.tautan = request.build_absolute_uri(reverse('kelola_izin', args=[p.kode]))
            pesan = (
                f'Halo {p.nama_pemberi}, ini tautan untuk mengelola izin arsip '
                f'"{a.judul}" di Arsip Memori Warga. Lewat tautan ini kamu bisa '
                f'mengubah siapa yang boleh melihat, menyamarkan namamu, atau menarik arsipnya '
                f'kapan saja: {p.tautan}'
            )
            p.wa = 'https://wa.me/?text=' + quote(pesan)
    jumlah_tayang = sum(1 for a in daftar if a.status == Arsip.Status.TAYANG)
    jumlah_proses = sum(1 for a in daftar if a.status == Arsip.Status.MENUNGGU)
    return render(request, 'arsip/arsip_saya.html', {
        'daftar': daftar,
        'jumlah_tayang': jumlah_tayang,
        'jumlah_proses': jumlah_proses,
    })


@login_required
def unggah_arsip(request):
    if request.method == 'POST':
        form = ArsipForm(request.POST, request.FILES)
        if form.is_valid():
            data = form.cleaned_data
            arsip = form.save(commit=False)
            arsip.kontributor = request.user
            arsip.status = Arsip.Status.MENUNGGU  # tidak pernah langsung tayang

            ada_izin = bool(
                data.get('nama_pemberi')
                and data.get('kontak_pemberi')
                and data.get('hubungan')
            )
            if (arsip.kategori_risiko == Arsip.KategoriRisiko.PROPERTI
                    and not ada_izin):
                # pemilik belum dikonfirmasi: kunci aksesnya
                arsip.tingkat_akses = Arsip.TingkatAkses.TERTUTUP
            arsip.save()

            if ada_izin and arsip.kategori_risiko != Arsip.KategoriRisiko.PUBLIK:
                Persetujuan.objects.create(
                    arsip=arsip,
                    nama_pemberi=data['nama_pemberi'],
                    kontak_pemberi=data['kontak_pemberi'],
                    hubungan=data['hubungan'],
                    bukti=data.get('bukti') or '',
                )

            LogPerubahan.objects.create(
                arsip=arsip,
                pengguna=request.user,
                aksi='Diunggah, menunggu review',
            )
            messages.success(
                request,
                'Arsip terkirim. Arsip akan tayang setelah direview admin.',
            )
            return redirect('arsip_saya')
    else:
        form = ArsipForm()
    return render(request, 'arsip/unggah.html', {'form': form})


def registrasi(request):
    if request.user.is_authenticated:
        return redirect('daftar_arsip')
    if request.method == 'POST':
        form = RegistrasiForm(request.POST)
        if form.is_valid():
            pengguna = form.save()
            from django.contrib.auth import login
            login(request, pengguna)
            messages.success(request, f'Selamat datang, {pengguna.username}!')
            return redirect('daftar_arsip')
    else:
        form = RegistrasiForm()
    return render(request, 'registration/registrasi.html', {'form': form})


def prinsip(request):
    return render(request, 'arsip/prinsip.html')



@login_required
@require_POST
def tarik_arsip_saya(request, pk):
    """Kontributor menarik arsipnya sendiri dari website."""
    arsip = get_object_or_404(Arsip, pk=pk, kontributor=request.user)
    arsip.status = Arsip.Status.DITUTUP
    arsip.save(update_fields=['status'])
    LogPerubahan.objects.create(
        arsip=arsip, pengguna=request.user, aksi='Ditarik oleh pengunggah'
    )
    messages.success(request, f'"{arsip.judul}" sudah ditarik dari website.')
    return redirect('arsip_saya')


# ---------- Kelola izin (untuk pemberi izin, tanpa akun) ----------

URUTAN_AKSES = ['publik', 'komunitas', 'tertutup']  # makin ke kanan makin ketat


def _bersihkan_kode(teks):
    return ''.join(c for c in teks.lower() if c.isalnum())


def kode_izin(request):
    if request.method == 'POST':
        kode = _bersihkan_kode(request.POST.get('kode', ''))
        if kode and Persetujuan.objects.filter(kode=kode).exists():
            return redirect('kelola_izin', kode=kode)
        messages.error(request, 'Kode tidak ditemukan. Cek lagi kodenya, atau minta tautan baru ke pengunggah.')
    return render(request, 'arsip/kode_izin.html')


def _catat_permintaan(persetujuan, jenis, rincian='', status=PermintaanIzin.Status.SELESAI):
    PermintaanIzin.objects.create(
        persetujuan=persetujuan, jenis=jenis, rincian=rincian, status=status
    )
    LogPerubahan.objects.create(
        arsip=persetujuan.arsip,
        aksi=f'{persetujuan.nama_pemberi}: {PermintaanIzin.Jenis(jenis).label}',
    )


def kelola_izin(request, kode):
    persetujuan = get_object_or_404(
        Persetujuan.objects.select_related('arsip'), kode=_bersihkan_kode(kode)
    )
    arsip = persetujuan.arsip
    dicabut = persetujuan.status == Persetujuan.Status.DICABUT

    if request.method == 'POST':
        if dicabut:
            messages.error(request, 'Izin ini sudah ditarik, jadi tidak bisa diubah lagi.')
            return redirect('kelola_izin', kode=persetujuan.kode)
        aksi = request.POST.get('aksi')

        if aksi == 'akses':
            baru = request.POST.get('tingkat_akses')
            if baru not in URUTAN_AKSES or URUTAN_AKSES.index(baru) < URUTAN_AKSES.index(arsip.tingkat_akses):
                messages.error(request, 'Pilihan itu tidak bisa dipakai. Akses hanya boleh diperketat dari sini.')
            else:
                lama = arsip.get_tingkat_akses_display()
                arsip.tingkat_akses = baru
                arsip.save(update_fields=['tingkat_akses'])
                _catat_permintaan(persetujuan, 'akses', f'Dari {lama} ke {arsip.get_tingkat_akses_display()}')
                messages.success(request, f'Akses diubah menjadi {arsip.get_tingkat_akses_display()}.')

        elif aksi == 'nama':
            baru = request.POST.get('nama_tampil')
            if baru not in Persetujuan.NamaTampil.values:
                messages.error(request, 'Pilihan nama tidak dikenal.')
            else:
                persetujuan.nama_tampil = baru
                persetujuan.save(update_fields=['nama_tampil'])
                _catat_permintaan(persetujuan, 'nama', f'Nama tampil: {persetujuan.get_nama_tampil_display()}')
                messages.success(request, 'Cara nama ditampilkan sudah diubah.')

        elif aksi == 'wajah':
            rincian = request.POST.get('rincian', '').strip()
            if not rincian:
                messages.error(request, 'Tulis dulu bagian mana yang perlu disamarkan.')
            else:
                _catat_permintaan(
                    persetujuan, 'wajah', rincian, status=PermintaanIzin.Status.MASUK
                )
                messages.success(request, 'Permintaan terkirim. Arsip disembunyikan sampai admin selesai menyamarkan.')

        elif aksi == 'tarik':
            if not request.POST.get('paham'):
                messages.error(request, 'Centang kotak konfirmasi dulu untuk menarik izin.')
            else:
                persetujuan.status = Persetujuan.Status.DICABUT
                persetujuan.save(update_fields=['status'])
                arsip.status = Arsip.Status.DITUTUP
                arsip.save(update_fields=['status'])
                _catat_permintaan(persetujuan, 'tarik', request.POST.get('rincian', '').strip())
                if request.POST.get('hapus_berkas'):
                    _catat_permintaan(
                        persetujuan, 'hapus', 'Berkas diminta dihapus permanen',
                        status=PermintaanIzin.Status.MASUK,
                    )
                messages.success(request, 'Izin ditarik. Arsip sudah tidak tampil di website.')
        else:
            messages.error(request, 'Permintaan tidak dikenal.')
        return redirect('kelola_izin', kode=persetujuan.kode)

    tampil_foto = arsip.berkas and arsip.berkas.name.lower().endswith(
        ('.jpg', '.jpeg', '.png', '.gif', '.webp', '.avif')
    )
    return render(request, 'arsip/kelola_izin.html', {
        'p': persetujuan,
        'arsip': arsip,
        'dicabut': dicabut,
        'tampil_foto': tampil_foto,
        'pilihan_akses': [
            (nilai, label, URUTAN_AKSES.index(nilai) >= URUTAN_AKSES.index(arsip.tingkat_akses))
            for nilai, label in Arsip.TingkatAkses.choices
        ],
        'pilihan_nama': [
            (nilai, label, persetujuan.nama_untuk(nilai))
            for nilai, label in Persetujuan.NamaTampil.choices
        ],
        'riwayat': persetujuan.permintaan.all(),
        'menunggu_samar': persetujuan.permintaan.filter(
            jenis='wajah', status__in=['masuk', 'diproses']
        ).exists(),
    })
