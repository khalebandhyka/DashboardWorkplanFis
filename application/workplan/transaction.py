import re
from common.satconnectserver2.satlog import Logger
from .model import getDashboardSummary_model, getDataMaster_model, getProgressBulanan_model, simpanDataMaster_model, simpanProgressBulanan_model
from common.helpers import MAX_PRIORITY

Log = Logger()


# Batas karakter catatan progress per bulan (sesuaikan dengan tipe kolom progress_01..progress_12)
PROGRESS_MAX = 2000


DOK_KEYS = ('formFmb', 'prosedur', 'package', 'uat', 'toDok', 'production', 'dummy', 'userManual')


BULAN_KEYS = ('jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec')


# Approval IT disimpan di database sebagai T / F, tetapi ditampilkan sebagai Done / Belum
APPROVAL_IT_LABEL = {'T': 'Done', 'F': 'Belum'}


def _approval_it(v):
    """Samakan nilai Approval IT ke 'T' / 'F'. Nilai lain yang sudah ada di database dibiarkan apa adanya."""
    s = str(v).strip() if v is not None else ''
    kode = s.upper()
    if kode in ('T', 'DONE'):
        return 'T'
    if kode in ('F', 'BELUM'):
        return 'F'
    return s


def _flag(v):
    return str(v).strip().upper() in ('Y', 'T', '1', 'TRUE', 'DONE', 'OK')


def _int(v):
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        return 0


def _tahun(v):
    # tahun bisa bertipe angka atau teks; samakan jadi teks "2025" (tanpa ".0" / spasi)
    s = str(v).strip() if v is not None else ''
    return s[:-2] if s.endswith('.0') else s


# Status Project disimpan sebagai N / L / T, ditampilkan sebagai New / Lanjut / Take Out
STATUS_PROJECT = {
    'N': ('New', 'new'),
    'L': ('Lanjut', 'lanjut'),
    'T': ('Take Out', 'out'),
}
STATUS_PROJECT_ALIAS = {'NEW': 'N', 'LANJUT': 'L', 'TAKE OUT': 'T', 'TAKEOUT': 'T'}


def _status_project(v):
    """Return (kode, label, kelas css). Nilai lama di database yang tidak dikenal ditampilkan apa adanya."""
    s = str(v).strip() if v is not None else ''
    kode = s.upper()
    kode = STATUS_PROJECT_ALIAS.get(kode, kode)
    if kode in STATUS_PROJECT:
        label, css = STATUS_PROJECT[kode]
        return kode, label, css
    return s, s, ''   # nilai lama yang tidak dikenal dipertahankan apa adanya (termasuk huruf besar/kecilnya)


def getDataMaster(costCenter=None):
    if costCenter is not None:
        costCenter = str(costCenter).strip()
        if not costCenter:
            return []
    data = getDataMaster_model(costCenter)
    if not data.get('status'):
        Log.error("getDataMaster: " + str(data.get('msg') or data.get('message')))
        return []
    keys = (
        'no', 'deskripsi', 'dept', 'kategoriGrup', 'pic', 'jenisProject',
        'noSr', 'approvalIt', 'statusSr', 'keterangan',
        'jadwal', 'statusDev', 'targetModul', 'modulDisetujui', 'totalRealisasi'
    ) + DOK_KEYS + BULAN_KEYS + ('tahun', 'prioritas', 'jadwalMulai', 'jadwalSelesai', 'namaAplikasi', 'jenisAplikasi')

    hasil = []
    for row in data['data']:
        x = dict(zip(keys, row))
        for k in ('targetModul', 'modulDisetujui') + BULAN_KEYS:
            x[k] = _int(x[k])
        x['totalRealisasi'] = sum(x[b] for b in BULAN_KEYS)
        x['tahun'] = _tahun(x['tahun'])

        # Status Project: statusDev berisi label, statusDevKode berisi N/L/T
        x['statusDevKode'], x['statusDev'], x['statusDevClass'] = _status_project(x['statusDev'])

        # Approval IT: nilai di database T/F, tampilan Done/Belum (approvalIt tetap kode T/F untuk form edit)
        x['approvalIt'] = _approval_it(x['approvalIt'])
        x['approvalItLabel'] = APPROVAL_IT_LABEL.get(x['approvalIt'], x['approvalIt'])

        # Progres (%) = total realisasi / modul disetujui.
        # None jika modul disetujui belum ada (hindari bagi nol dan 0% yang menyesatkan).
        x['progres'] = (
            round(x['totalRealisasi'] * 100 / x['modulDisetujui'])
            if x['modulDisetujui'] > 0 else None
        )

        for k in DOK_KEYS:
            x[k] = _flag(x[k])
        hasil.append(x)
    return hasil


def getProgressBulanan(costCenter=None):
    """Catatan progress per bulan: {'<no workplan>': {'1': teks Januari, ..., '12': teks Desember}}.
    Bulan yang kosong tidak dimasukkan."""
    if costCenter is not None:
        costCenter = str(costCenter).strip()
        if not costCenter:
            return {}
    data = getProgressBulanan_model(costCenter)
    if not data.get('status'):
        Log.error("getProgressBulanan: " + str(data.get('msg') or data.get('message')))
        return {}
    hasil = {}
    for row in data['data']:
        isi = {}
        for i in range(1, 13):          # row[1] = progress_01 (Januari) ... row[12] = progress_12 (Desember)
            v = row[i]
            if v is not None and str(v).strip():
                isi[str(i)] = str(v)
        hasil[str(int(row[0]))] = isi
    return hasil


def SimpanProgressBulanan(form, idUser):
    try:
        no = int(form.get('no'))
    except (TypeError, ValueError):
        return {'status': 'error', 'message': 'Workplan tidak valid.', 'title': 'Gagal'}
    raw = form.get('bulan')
    if not isinstance(raw, dict):
        return {'status': 'error', 'message': 'Data progress tidak valid.', 'title': 'Gagal'}
    bulan = {}
    for k in range(1, 13):
        v = raw.get(str(k))
        v = v.strip() if isinstance(v, str) else ''
        if len(v) > PROGRESS_MAX:
            return {'status': 'error',
                    'message': 'Progress bulan ke-%d maksimal %d karakter.' % (k, PROGRESS_MAX),
                    'title': 'Gagal'}
        bulan[k] = v
    return simpanProgressBulanan_model({'no': no, 'bulan': bulan, 'nik': str(idUser)})


def SimpanDataMaster(form, idUser):
    def teks(k, maks):
        v = ' '.join(str(form.get(k) or '').split()) if k != 'noted' else str(form.get(k) or '').strip()
        return v, len(v) > maks

    try:
        no = int(form.get('no'))
    except (TypeError, ValueError):
        return {'status': 'error', 'message': 'Workplan tidak valid.', 'title': 'Gagal'}

    deskripsi, bad1 = teks('deskripsi', 500)
    pic, bad2 = teks('pic', 100)
    jenis, bad3 = teks('jenisProject', 50)
    no_sr, bad4 = teks('noSr', 500)
    app_it, bad5 = teks('approvalIt', 50)
    status_sr, bad6 = teks('statusSr', 50)
    noted, bad7 = teks('noted', 2000)
    status_project, bad8 = teks('statusProject', 50)
    if not deskripsi:
        return {'status': 'error', 'message': 'Deskripsi aplikasi wajib diisi.', 'title': 'Gagal'}
    if any((bad1, bad2, bad3, bad4, bad5, bad6, bad7, bad8)):
        return {'status': 'error', 'message': 'Ada isian yang terlalu panjang.', 'title': 'Gagal'}
    app_it = _approval_it(app_it)   # simpan sebagai T / F
    status_project = _status_project(status_project)[0]   # simpan sebagai N / L / T

    def angka(v, label):
        v = str(v if v is not None else '').strip()
        if not v:
            return None, None
        try:
            n = float(v)
        except ValueError:
            return None, label + ' harus berupa angka.'
        if not (0 <= n <= 9999):
            return None, label + ' harus antara 0 dan 9999.'
        return int(n) if n.is_integer() else n, None

    prioritas = None
    p_raw = str(form.get('prioritas') if form.get('prioritas') is not None else '').strip()
    if p_raw:
        if not p_raw.isdigit() or not (1 <= int(p_raw) <= MAX_PRIORITY):
            return {'status': 'error', 'message': 'Prioritas harus berupa bilangan bulat positif.', 'title': 'Gagal'}
        prioritas = int(p_raw)

    kapasitas, err = angka(form.get('kapasitas'), 'Target kapasitas')
    if err:
        return {'status': 'error', 'message': err, 'title': 'Gagal'}

    raw_bulan = form.get('bulan') if isinstance(form.get('bulan'), dict) else {}
    bulan = []
    for k in range(1, 13):
        n, err = angka(raw_bulan.get(str(k)), 'Realisasi bulan ke-%d' % k)
        if err:
            return {'status': 'error', 'message': err, 'title': 'Gagal'}
        bulan.append(n)

    mulai = str(form.get('jadwalMulai') or '').strip()
    selesai = str(form.get('jadwalSelesai') or '').strip()
    if bool(mulai) != bool(selesai):
        return {'status': 'error', 'message': 'Jadwal Mulai dan Selesai harus diisi keduanya atau dikosongkan.', 'title': 'Gagal'}
    if mulai and not (re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', mulai) and re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', selesai)):
        return {'status': 'error', 'message': 'Format jadwal tidak valid.', 'title': 'Gagal'}
    if mulai and selesai < mulai:
        return {'status': 'error', 'message': 'Jadwal selesai tidak boleh sebelum jadwal mulai.', 'title': 'Gagal'}

    raw_dok = form.get('dok') if isinstance(form.get('dok'), dict) else {}
    dok = ['Y' if raw_dok.get(k) is True else None for k in DOK_KEYS]  # tidak dicentang = NULL

    return simpanDataMaster_model({
        'no': no, 'deskripsi': deskripsi, 'pic': pic or None, 'jenisProject': jenis or None,
        'prioritas': prioritas, 'noSr': no_sr or None, 'approvalIt': app_it or None,
        'statusSr': status_sr or None, 'statusSrUbah': bool(form.get('statusSrUbah')),
        'statusProject': status_project or None,
        'mulai': (mulai + '-01') if mulai else None,
        'selesai': (selesai + '-01') if selesai else None,
        'kapasitas': kapasitas, 'noted': noted or None, 'bulan': bulan, 'dok': dok,
    })


def _num(v):
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


DASH_KEYS = ('status', 'noSr', 'deskripsi', 'aplikasi', 'namaAplikasi', 'kategori', 'pic', 'jenis', 'dept',
             'tahun', 'mulai', 'selesai', 'target') + BULAN_KEYS + DOK_KEYS + ('catatan',
             'workplan', 'approvalIt', 'statusProject')


def _status_dev(x):
    # Seperti dashboard Apps Script, tetapi realisasi penuh dicek dulu: SR selesai tanpa jadwal tetap DONE
    if x['status'] != 'APPROVE':
        return None
    if x['realisasi'] > 0 and x['realisasi'] >= x['target']:
        return 'DONE'
    return 'Progres' if x['mulai'] or x['realisasi'] > 0 else 'Belum Mulai'


def getDashboardSummary():
    data = getDashboardSummary_model()
    if not data.get('status'):
        Log.error("getDashboardSummary: " + str(data.get('msg') or data.get('message')))
        return []
    hasil = []
    for row in data['data']:
        x = dict(zip(DASH_KEYS, row))
        x['target'] = _num(x['target'])
        x['bulan'] = [_num(x.pop(b)) for b in BULAN_KEYS]
        x['realisasi'] = sum(x['bulan'])
        x['dok'] = [_flag(x.pop(k)) for k in DOK_KEYS]
        x['tahun'] = _tahun(x['tahun'])
        for k in ('noSr', 'deskripsi', 'aplikasi', 'namaAplikasi', 'kategori', 'pic', 'jenis', 'dept', 'catatan'):
            x[k] = ' '.join(str(x[k] or '').split())
        x['statusDev'] = _status_dev(x)
        # Status project sama dengan page Workplan: approvalIt T/F, statusProject N/L/T
        x['workplan'] = bool(x['workplan'])
        x['approvalIt'] = _approval_it(x['approvalIt'])
        x['statusProject'] = _status_project(x['statusProject'])[0]
        hasil.append(x)
    return hasil