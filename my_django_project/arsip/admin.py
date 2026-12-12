from django.contrib import admin, messages

from .models import Arsip, Keberatan, Komentar, LogPerubahan, PermintaanIzin, Persetujuan


def catat(request, arsip, aksi):
    LogPerubahan.objects.create(arsip=arsip, pengguna=request.user, aksi=aksi)


# ---------- Arsip ----------

@admin.action(description='Setujui dan tayangkan arsip terpilih')
def setujui(modeladmin, request, queryset):
    for arsip in queryset:
        perlu_izin = arsip.kategori_risiko in (
            Arsip.KategoriRisiko.ORANG,
            Arsip.KategoriRisiko.PROPERTI,
        )
        izin_aktif = arsip.persetujuan.filter(
            status=Persetujuan.Status.AKTIF
        ).exists()
        if perlu_izin and not izin_aktif:
            modeladmin.message_user(
                request,
                f'"{arsip.judul}" belum punya izin yang berstatus Aktif, jadi tidak ditayangkan.',
                messages.WARNING,
            )
            continue
        arsip.status = Arsip.Status.TAYANG
        arsip.save(update_fields=['status'])
        catat(request, arsip, 'Disetujui, tayang')


@admin.action(description='Tolak arsip terpilih')
def tolak(modeladmin, request, queryset):
    for arsip in queryset:
        arsip.status = Arsip.Status.DITOLAK
        arsip.save(update_fields=['status'])
        catat(request, arsip, 'Ditolak')


@admin.action(description='Tutup arsip terpilih')
def tutup(modeladmin, request, queryset):
    for arsip in queryset:
        arsip.status = Arsip.Status.DITUTUP
        arsip.save(update_fields=['status'])
        catat(request, arsip, 'Ditutup')


class PersetujuanInline(admin.TabularInline):
    model = Persetujuan
    extra = 0
    fields = ('nama_pemberi', 'kontak_pemberi', 'hubungan', 'status', 'nama_tampil', 'kode', 'bukti')
    readonly_fields = ('kode',)


@admin.register(Arsip)
class ArsipAdmin(admin.ModelAdmin):
    list_display = (
        'judul', 'status', 'kategori_risiko', 'status_izin',
        'tingkat_akses', 'wilayah', 'kontributor', 'dibuat',
    )
    list_filter = ('status', 'kategori_risiko', 'jenis')
    search_fields = ('judul', 'wilayah')
    ordering = ('-dibuat',)
    save_on_top = True
    readonly_fields = ('kontributor', 'dibuat')
    inlines = [PersetujuanInline]
    actions = [setujui, tolak, tutup]
    fieldsets = (
        ('Keputusan review', {'fields': ('status',)}),
        ('Isi arsip', {'fields': ('judul', 'jenis', 'tahun', 'wilayah', 'deskripsi', 'berkas')}),
        ('Risiko dan akses', {'fields': ('kategori_risiko', 'tingkat_akses', 'tanggal_embargo')}),
        ('Pengunggah', {'fields': ('kontributor', 'dibuat')}),
    )

    @admin.display(description='Izin')
    def status_izin(self, arsip):
        if arsip.kategori_risiko == Arsip.KategoriRisiko.PUBLIK:
            return 'Tidak perlu'
        if arsip.persetujuan.filter(status=Persetujuan.Status.AKTIF).exists():
            return 'Aktif'
        if arsip.persetujuan.exists():
            return 'Menunggu konfirmasi'
        return 'Belum ada'

    def save_model(self, request, obj, form, change):
        if not change:
            obj.kontributor = request.user
        super().save_model(request, obj, form, change)


# ---------- Izin ----------

@admin.action(description='Tandai izin terpilih sudah dikonfirmasi')
def konfirmasi_izin(modeladmin, request, queryset):
    for izin in queryset:
        izin.status = Persetujuan.Status.AKTIF
        izin.save(update_fields=['status'])
        catat(request, izin.arsip, f'Izin dari {izin.nama_pemberi} dikonfirmasi')


@admin.action(description='Cabut izin terpilih dan tutup arsipnya')
def cabut_izin(modeladmin, request, queryset):
    for izin in queryset:
        izin.status = Persetujuan.Status.DICABUT
        izin.save(update_fields=['status'])
        arsip = izin.arsip
        arsip.status = Arsip.Status.DITUTUP
        arsip.save(update_fields=['status'])
        catat(request, arsip, f'Izin dari {izin.nama_pemberi} dicabut, arsip ditutup')


@admin.register(Persetujuan)
class PersetujuanAdmin(admin.ModelAdmin):
    list_display = ('arsip', 'nama_pemberi', 'kontak_pemberi', 'hubungan', 'status', 'nama_tampil', 'tanggal')
    list_filter = ('status', 'hubungan')
    readonly_fields = ('kode',)
    search_fields = ('nama_pemberi', 'arsip__judul')
    actions = [konfirmasi_izin, cabut_izin]


# ---------- Permintaan dari pemberi izin ----------

@admin.action(description='Tandai selesai (misal: versi tersamar sudah diganti)')
def selesaikan_permintaan(modeladmin, request, queryset):
    for minta in queryset:
        minta.status = PermintaanIzin.Status.SELESAI
        minta.save(update_fields=['status'])
        catat(request, minta.persetujuan.arsip, f'Permintaan selesai: {minta.get_jenis_display()}')


@admin.action(description='Hapus berkas permanen dari server')
def hapus_berkas(modeladmin, request, queryset):
    for minta in queryset.filter(jenis=PermintaanIzin.Jenis.HAPUS):
        arsip = minta.persetujuan.arsip
        if arsip.berkas:
            arsip.berkas.delete(save=False)
            arsip.berkas = ''
            arsip.save(update_fields=['berkas'])
        minta.status = PermintaanIzin.Status.SELESAI
        minta.save(update_fields=['status'])
        catat(request, arsip, 'Berkas dihapus permanen atas permintaan pemberi izin')


@admin.register(PermintaanIzin)
class PermintaanIzinAdmin(admin.ModelAdmin):
    list_display = ('tanggal', 'persetujuan', 'jenis', 'status', 'rincian')
    list_filter = ('status', 'jenis')
    actions = [selesaikan_permintaan, hapus_berkas]


# ---------- Keberatan dan log ----------

@admin.action(description='Terima keberatan dan tutup arsipnya')
def terima_keberatan(modeladmin, request, queryset):
    for keberatan in queryset:
        arsip = keberatan.arsip
        arsip.status = Arsip.Status.DITUTUP
        arsip.save(update_fields=['status'])
        keberatan.status = Keberatan.Status.SELESAI
        keberatan.save(update_fields=['status'])
        catat(request, arsip, f'Ditutup karena keberatan dari {keberatan.pengaju}')


@admin.register(Keberatan)
class KeberatanAdmin(admin.ModelAdmin):
    list_display = ('arsip', 'pengaju', 'alasan', 'status', 'tanggal')
    list_filter = ('status',)
    actions = [terima_keberatan]


@admin.register(Komentar)
class KomentarAdmin(admin.ModelAdmin):
    list_display = ('arsip', 'nama', 'isi', 'status', 'waktu')
    list_filter = ('status',)
    search_fields = ('nama', 'isi', 'arsip__judul')
    ordering = ('-waktu',)

    @admin.action(description='Tampilkan komentar terpilih')
    def tampilkan(modeladmin, request, queryset):
        queryset.update(status=Komentar.Status.TAMPIL)

    @admin.action(description='Sembunyikan komentar terpilih')
    def sembunyikan(modeladmin, request, queryset):
        queryset.update(status=Komentar.Status.DISEMBUNYIKAN)

    actions = [tampilkan, sembunyikan]


@admin.register(LogPerubahan)
class LogAdmin(admin.ModelAdmin):
    list_display = ('waktu', 'arsip', 'pengguna', 'aksi')
    list_filter = ('pengguna',)
    ordering = ('-waktu',)