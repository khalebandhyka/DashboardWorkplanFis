from .model import MasterDepartemen_model, getDepartemen_model


# Batas panjang = kolom fis_dept
MAX_LEN = {'kode': 10, 'nama': 100, 'kd_div': 10, 'nama_div': 100}
# kode_jabatan/nama_jabatan = jabatan (primary key); kd_div/nama_div = departemen, kd_div sama dengan cost center karyawan
LABEL = {'kode': 'Kode Jabatan', 'nama': 'Nama Jabatan', 'kd_div': 'Cost Center', 'nama_div': 'Nama Departemen'}


def getDepartemen():
    data = getDepartemen_model()
    return [{'kode': r[0], 'nama': r[1], 'kdDiv': r[2], 'namaDiv': r[3]}
            for r in data['data']] if data.get('status') else []


def _err(message):
    return {'status': 'error', 'message': message, 'title': 'Gagal'}


def _rapi(v):
    return ' '.join(str(v or '').split())


def SimpanDepartemen(form, nik):
    # Kode selalu huruf besar (sama dengan data yang ada); nama dibiarkan sesuai ketikan
    param = {
        'kode':     _rapi(form.get('kode')).upper(),
        'nama':     _rapi(form.get('nama')),
        'kd_div':   _rapi(form.get('kd_div')).upper(),
        'nama_div': _rapi(form.get('nama_div')),
    }
    for key in ('kd_div', 'nama_div', 'kode', 'nama'):
        if not param[key]:
            return _err(LABEL[key] + ' wajib diisi.')
    for key, maks in MAX_LEN.items():
        if len(param[key]) > maks:
            return _err('%s maksimal %d karakter.' % (LABEL[key], maks))
    if ' ' in param['kode'] or ' ' in param['kd_div']:
        return _err('Kode tidak boleh mengandung spasi.')
    param['nik'] = nik

    ubah = bool(form.get('ubah'))
    hasil = MasterDepartemen_model('update' if ubah else 'insert', param)
    if hasil == 'error':
        return _err('Terjadi kesalahan saat menyimpan.')
    if hasil == 'none':
        return _err('Jabatan tidak ditemukan, mungkin sudah dihapus.' if ubah
                    else 'Kode jabatan %s sudah dipakai.' % param['kode'])
    return {'status': 'success', 'title': 'Berhasil',
            'message': 'Jabatan %s di %s %s.' % (param['nama'], param['nama_div'], 'diperbarui' if ubah else 'ditambahkan')}


def HapusDepartemen(form):
    kode = _rapi(form.get('kode')).upper()
    if not kode:
        return _err('Data tidak valid.')
    hasil = MasterDepartemen_model('delete', {'kode': kode})
    if hasil == 'error':
        return _err('Terjadi kesalahan saat menghapus.')
    if hasil == 'none':
        return _err('Jabatan tidak ditemukan, mungkin sudah dihapus.')
    return {'status': 'success', 'message': 'Jabatan dihapus.', 'title': 'Berhasil'}
