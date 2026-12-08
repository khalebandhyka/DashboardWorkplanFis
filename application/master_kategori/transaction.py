from .model import MasterKategori_model, getJenisAplikasi_model, getMasterKategori_model, getPicFis_model


# Batas panjang = kolom fis_workplan_dtl tempat nilai ini disimpan (kategori, nama_aplikasi, kategori_grup)
MASTER_KATEGORI_MAX = {'jenis': 50, 'grup': 20, 'aplikasi': 150}


MASTER_KATEGORI_LABEL = {'jenis': 'Jenis Aplikasi', 'grup': 'Kategori', 'aplikasi': 'Nama Aplikasi'}


def getPicFis():
    data = getPicFis_model()
    return [{'nik': r[0], 'nama': r[1]} for r in data['data']] if data.get('status') else []


def getJenisAplikasi():
    data = getJenisAplikasi_model()
    return [r[0] for r in data['data']] if data.get('status') else []


def getMasterKategori():
    data = getMasterKategori_model()

    def rows(key):
        res = data.get(key) or {}
        return (res.get('data') or []) if res.get('status') else []

    return {
        'jenis':    [{'id': r[0], 'nama': r[1]} for r in rows('jenis')],
        'grup':     [{'id': r[0], 'nama': r[0]} for r in rows('grup')],
        'aplikasi': [{'id': r[0], 'nama': r[1]} for r in rows('aplikasi')],
    }


def _mk_err(message):
    return {'status': 'error', 'message': message, 'title': 'Gagal'}


def _mk_nama(v):
    # Data master yang sudah ada huruf besar semua; spasi ganda dirapikan agar "TAF  X" tidak dianggap beda dari "TAF X"
    return ' '.join(str(v or '').split()).upper()


def SimpanMasterKategori(form):
    tipe = form.get('tipe')
    if tipe not in MASTER_KATEGORI_MAX:
        return _mk_err('Jenis data tidak valid.')
    label = MASTER_KATEGORI_LABEL[tipe]
    nama = _mk_nama(form.get('nama'))
    if not nama:
        return _mk_err(label + ' wajib diisi.')
    if len(nama) > MASTER_KATEGORI_MAX[tipe]:
        return _mk_err('%s maksimal %d karakter.' % (label, MASTER_KATEGORI_MAX[tipe]))

    hasil, id_baru = MasterKategori_model(tipe, 'insert', {'nama': nama})
    if hasil == 'error':
        return _mk_err('Terjadi kesalahan saat menyimpan.')
    if hasil == 'none':
        return _mk_err('"%s" sudah ada di %s.' % (nama, label))
    return {'status': 'success', 'message': '"%s" ditambahkan ke %s.' % (nama, label), 'title': 'Berhasil',
            'id': id_baru, 'nama': nama}


def HapusMasterKategori(form):
    tipe = form.get('tipe')
    id_ = str(form.get('id') or '').strip()
    if tipe not in MASTER_KATEGORI_MAX or not id_:
        return _mk_err('Data tidak valid.')
    if tipe == 'grup':  # id Kategori = namanya sendiri
        id_ = _mk_nama(id_)
    hasil, _ = MasterKategori_model(tipe, 'delete', {'id': id_})
    if hasil == 'error':
        return _mk_err('Terjadi kesalahan saat menghapus.')
    if hasil == 'none':
        return _mk_err('Data tidak ditemukan, mungkin sudah dihapus.')
    return {'status': 'success', 'message': 'Dihapus dari ' + MASTER_KATEGORI_LABEL[tipe] + '.', 'title': 'Berhasil'}
