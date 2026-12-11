from common.satconnectserver2.satlog import Logger
from .model import HapusUser_model, SimpanUser_model, getUserAkses_model, get_nama_user_model
from common.helpers import _err
from application.auth.transaction import isAdminUser

Log = Logger()


def getUserAkses(user):
    hasil = []
    values = {'user': user}
    try:
        data = getUserAkses_model(values)
        for i in data['data']:
            x = {}
            x['nikUser']  = i[0]
            x['namaUser'] = i[1]
            x['kdRole']   = i[2]
            x['namaRole'] = i[3]
            if len(i) > 5:  # hanya query daftar ('a') yang membawa jabatan & cost center
                x['jabatan']    = i[4]
                x['costCenter'] = i[5]
                x['namaDiv']    = i[6]
            hasil.append(x)
        if user == 'a':
            return hasil
        else:
            return data
    except Exception as e:
        Log.error(str(e))
        return {'status': False, 'error': ''}


def TrxSimpanUser(txt_kd_role, idUser, txt_nik):
    try:
        txt_nik = (txt_nik or '').strip()
        txt_kd_role = (txt_kd_role or '').strip()
        idUser = str(idUser or '').strip()
        if not txt_nik or not txt_kd_role:
            return _err('NIK dan role wajib diisi.')

        if not isAdminUser(idUser):
            # Non-admin: hanya boleh akun sendiri, dan role tidak boleh berubah
            # (kalau boleh, user biasa bisa menaikkan dirinya jadi Admin).
            if txt_nik != idUser:
                return _err('Anda hanya dapat mengubah akun sendiri.', 'Ditolak')
            current = getUserAkses_model({'user': idUser})
            if not (current.get('status') and current.get('data')) \
                    or str(current['data'][0][2]) != txt_kd_role:
                return _err('Perubahan role hanya dapat dilakukan oleh Admin.', 'Ditolak')

        return SimpanUser_model({
            'txt_kd_role': txt_kd_role,
            'nikUser':     idUser,
            'txt_nik':     txt_nik,
        })
    except Exception as e:
        Log.error(str(e))
        return _err('Terjadi kesalahan saat menyimpan user.')


def HapusUser(nik, idUser):
    try:
        nik = str(nik or '').strip()
        idUser = str(idUser or '').strip()
        if nik == idUser:
            return _err('Anda tidak dapat menghapus akun sendiri.')
        return HapusUser_model({'nik': nik, 'nikUser': idUser})
    except Exception as e:
        Log.error(str(e))
        return _err('Terjadi kesalahan saat menghapus akun.')


def getnamaKar(user):
    values = {'nik': user}
    try:
        return get_nama_user_model(values)
    except Exception as e:
        Log.error(str(e))
        return {'status': False, 'error': ''}
