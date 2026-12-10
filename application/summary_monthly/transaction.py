from common.satconnectserver2.satlog import Logger
from .model import getSummaryMonthly_model

Log = Logger()


DOK_KEYS = ('formFmb', 'prosedur', 'package', 'uat', 'toDok', 'production', 'dummy', 'userManual')

BULAN_KEYS = ('jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec')

# Approval IT disimpan di database sebagai T / F, tetapi ditampilkan sebagai Done / Belum
APPROVAL_IT_LABEL = {'T': 'Done', 'F': 'Belum'}

# Status Project disimpan sebagai N / L / T, ditampilkan sebagai New / Lanjut / Take Out
STATUS_PROJECT = {
    'N': ('New', 'new'),
    'L': ('Lanjut', 'lanjut'),
    'T': ('Take Out', 'out'),
}
STATUS_PROJECT_ALIAS = {'NEW': 'N', 'LANJUT': 'L', 'TAKE OUT': 'T', 'TAKEOUT': 'T'}

# Batas warna persentase: di bawah 50% merah, 50% sampai di bawah 100% kuning, 100% ke atas hijau
PCT_KUNING = 50
PCT_HIJAU = 100


def _approval_it(v):
    s = str(v).strip() if v is not None else ''
    kode = s.upper()
    if kode in ('T', 'DONE'):
        return 'T'
    if kode in ('F', 'BELUM'):
        return 'F'
    return s


def _flag(v):
    return str(v).strip().upper() in ('Y', 'T', '1', 'TRUE', 'DONE', 'OK')


def _angka(v):
    """Angka modul: 3 tetap 3 (bukan 3.0); 2.5 tetap 2.5; kosong / tidak valid = 0."""
    try:
        n = float(v or 0)
    except (TypeError, ValueError):
        return 0
    return int(n) if n.is_integer() else n


def _tahun(v):
    s = str(v).strip() if v is not None else ''
    return s[:-2] if s.endswith('.0') else s


def _status_project(v):
    """Return (kode, label, kelas css). Nilai lama yang tidak dikenal ditampilkan apa adanya."""
    s = str(v).strip() if v is not None else ''
    kode = STATUS_PROJECT_ALIAS.get(s.upper(), s.upper())
    if kode in STATUS_PROJECT:
        label, css = STATUS_PROJECT[kode]
        return kode, label, css
    return s, s, ''


def _persen(modul, target):
    """Persentase realisasi sebulan terhadap target modul, dibulatkan 2 desimal.
    Contoh: target 5, Januari 3 -> 60.0; Maret 2 -> 40.0. None jika target belum ada (hindari bagi nol)."""
    if target <= 0:
        return None
    return round(modul * 100 / target, 2)


def _kelas_persen(p):
    if p is None:
        return 'pn'
    if p >= PCT_HIJAU:
        return 'p100'
    if p >= PCT_KUNING:
        return 'pmid'
    return 'plow'


def getSummaryMonthly(costCenter=None):
    if costCenter is not None:
        costCenter = str(costCenter).strip()
        if not costCenter:
            return []
    data = getSummaryMonthly_model(costCenter)
    if not data.get('status'):
        Log.error("getSummaryMonthly: " + str(data.get('msg') or data.get('message')))
        return []
    keys = (
        'no', 'namaAplikasi', 'deskripsi', 'kategoriGrup', 'jenisAplikasi', 'pic', 'jenisProject',
        'noSr', 'approvalIt', 'statusSr', 'keterangan', 'jadwal', 'statusDev', 'target'
    ) + DOK_KEYS + BULAN_KEYS + ('tahun', 'prioritas')

    hasil = []
    for row in data['data']:
        x = dict(zip(keys, row))
        x['target'] = _angka(x['target'])
        x['modulDisetujui'] = x['target']
        for b in BULAN_KEYS:
            x[b] = _angka(x[b])
        x['totalRealisasi'] = sum(x[b] for b in BULAN_KEYS)
        x['tahun'] = _tahun(x['tahun'])

        # Persentase tiap bulan terhadap target modul
        x['pct'] = [_persen(x[b], x['target']) for b in BULAN_KEYS]
        x['pctClass'] = [_kelas_persen(p) for p in x['pct']]

        # Progres (%) = total realisasi / modul disetujui; None jika modul disetujui belum ada
        x['progres'] = round(x['totalRealisasi'] * 100 / x['target']) if x['target'] > 0 else None

        x['statusDevKode'], x['statusDev'], x['statusDevClass'] = _status_project(x['statusDev'])
        x['approvalIt'] = _approval_it(x['approvalIt'])
        x['approvalItLabel'] = APPROVAL_IT_LABEL.get(x['approvalIt'], x['approvalIt'])
        for k in DOK_KEYS:
            x[k] = _flag(x[k])
        hasil.append(x)
    return hasil