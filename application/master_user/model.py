import json
from datetime import datetime
from common.satconnectserver2 import DatabasePG
import globalVar
from common.satconnectserver2.satlog import Logger

Log = Logger()


# Kunci transaksi supaya perubahan/penghapusan akun Admin tidak berjalan bersamaan
ADMIN_GUARD_LOCK_SQL = "select pg_advisory_xact_lock(hashtext('fis_admin_guard'))"


def get_nama_user_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    try:
        sql = """select nama from karyawan_all where nik=%(nik)s"""
        data = conn.selectData(sql, param)
        conn.close()
        if data and data.get('data'):
            return {"status": True, "nama": data['data'][0][0]}
        else:
            return {"status": False, "message": "User tidak ditemukan"}
    except Exception as e:
        Log.error(message="get_nama_user_model: " + str(e))
        return {'status': False, 'message': 'Failed to retrieve data'}


def SimpanUser_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    try:
        # Serialisasi perubahan role/hapus Admin supaya jumlah Admin tidak bisa jebol
        # oleh dua request yang berjalan bersamaan.
        conn.selectData(ADMIN_GUARD_LOCK_SQL, {})

        guard = conn.selectData("""
            select
              exists (select 1 from public.fis_ms_user mu
                      join public.fis_ms_role_apl ra on ra.role_id=mu.role_id and ra.kd_apl=mu.kd_apl
                      where mu.nik=%(txt_nik)s and mu.kd_apl='D_FIS'
                        and lower(btrim(ra.role_name)) in ('admin', 'administrator', 'fis', 'finance information system')),
              exists (select 1 from public.fis_ms_role_apl ra
                      where ra.role_id=%(txt_kd_role)s and ra.kd_apl='D_FIS'
                        and lower(btrim(ra.role_name)) in ('admin', 'administrator', 'fis', 'finance information system')),
              exists (select 1 from public.fis_ms_user mu
                      join public.fis_ms_role_apl ra on ra.role_id=mu.role_id and ra.kd_apl=mu.kd_apl
                      where mu.nik<>%(txt_nik)s and mu.kd_apl='D_FIS'
                        and lower(btrim(ra.role_name)) in ('admin', 'administrator', 'fis', 'finance information system'))
        """, param)
        if not guard.get('status') or not guard.get('data'):
            return json.dumps({'status': 'error', 'message': 'Simpan Gagal!', 'title': 'Gagal'})

        target_is_admin, new_is_admin, other_admin_exists = guard['data'][0]
        if target_is_admin and not new_is_admin and not other_admin_exists:
            return json.dumps({
                'status': 'error',
                'message': 'Minimal harus ada 1 akun dengan role Admin.',
                'title': 'Gagal',
            })

        sqlUser = """INSERT INTO public.fis_ms_user
                     (nik, kd_apl, role_id, u_buat, tgl_buat) values
                     (%(txt_nik)s, 'D_FIS', %(txt_kd_role)s, %(nikUser)s, %(waktu)s)
                     ON CONFLICT (nik, kd_apl)
                     DO UPDATE SET role_id=%(txt_kd_role)s, tgl_upd=%(waktu)s, u_upd=%(nikUser)s;"""
        instUser = conn.executeDataNoCommit(sqlUser, dict(param, waktu=datetime.now()))
        if not instUser['status']:
            Log.error(message="gagal simpan Master User")
            return json.dumps({'status': 'error', 'message': 'Simpan Gagal!', 'title': 'Gagal'})

        committed = conn.forCommit()
        if not committed['status']:
            return json.dumps({'status': 'error', 'message': 'Simpan Gagal!', 'title': 'Gagal'})
        return json.dumps({"status": "success", "message": "Data berhasil disimpan!", "title": "Berhasil"})
    except Exception as db_error:
        Log.error(message="master User: " + str(db_error))
        return json.dumps({'status': 'error', 'message': f'Terjadi kesalahan: {str(db_error)}', 'title': 'Gagal'})
    finally:
        conn.close()


def HapusUser_model(param):
    # param: nik (akun yang dihapus), nikUser (akun yang sedang login)
    conn = DatabasePG(globalVar.DB_APL)
    try:
        conn.selectData(ADMIN_GUARD_LOCK_SQL, {})
        sql = """DELETE FROM public.fis_ms_user mu
                 WHERE mu.nik=%(nik)s AND mu.kd_apl='D_FIS'
                   AND mu.nik <> %(nikUser)s
                   AND (
                       -- bukan Admin: boleh dihapus
                       NOT EXISTS (
                           SELECT 1 FROM public.fis_ms_role_apl ra
                           WHERE ra.role_id=mu.role_id AND ra.kd_apl=mu.kd_apl
                             AND lower(btrim(ra.role_name)) IN ('admin', 'administrator', 'fis', 'finance information system')
                       )
                       -- Admin: hanya boleh dihapus jika masih ada akun Admin lain
                       OR EXISTS (
                           SELECT 1 FROM public.fis_ms_user ou
                           JOIN public.fis_ms_role_apl ra2
                             ON ra2.role_id=ou.role_id AND ra2.kd_apl=ou.kd_apl
                           WHERE ou.kd_apl='D_FIS' AND ou.nik <> mu.nik
                             AND lower(btrim(ra2.role_name)) IN ('admin', 'administrator', 'fis', 'finance information system')
                       )
                   )"""
        result = conn.executeDataNoCommit(sql, param)
        if not result['status']:
            return json.dumps({'status': 'error', 'message': 'Akun gagal dihapus.', 'title': 'Gagal'})
        if int(result.get('rowcount') or 0) == 0:
            return json.dumps({
                'status': 'error',
                'message': 'Akun tidak ditemukan, akun sendiri tidak dapat dihapus, '
                           'atau ini satu-satunya akun Admin.',
                'title': 'Gagal',
            })
        committed = conn.forCommit()
        if not committed['status']:
            return json.dumps({'status': 'error', 'message': 'Akun gagal dihapus.', 'title': 'Gagal'})
        return json.dumps({"status": "success", "message": "Akun berhasil dihapus.", "title": "Berhasil"})
    except Exception as db_error:
        Log.error(message="hapus Master User: " + str(db_error))
        return json.dumps({'status': 'error', 'message': 'Terjadi kesalahan saat menghapus akun.', 'title': 'Gagal'})
    finally:
        conn.close()


def getUserAkses_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    user = param.get('user')
    if user == 'a':
        # Jabatan & cost center lewat subquery (bukan join) agar NIK ganda di karyawan_all tidak menggandakan baris
        sql = """ select nik, get_nama_karyawan(nik), mu.role_id, role_name,
                         (select k.jabatan from karyawan_all k where k.nik = mu.nik limit 1),
                         (select k.cost_center from karyawan_all k where k.nik = mu.nik limit 1),
                         -- Nama departemen dari Master Departemen; satu cost center bisa punya beberapa baris,
                         -- jadi utamakan baris induk (kode jabatan = cost center), mis. F530 -> Finance Information System
                         (select d.nama_div from fis_dept d
                          where d.kd_div = (select k.cost_center from karyawan_all k where k.nik = mu.nik limit 1)
                          order by (d.kode_jabatan = d.kd_div) desc, d.kode_jabatan limit 1)
                  from fis_ms_user mu, fis_ms_role_apl mra
                  where mu.kd_apl = 'D_FIS'
                  and mu.kd_apl = mra.kd_apl and mu.role_id = mra.role_id
                  order by 2"""
    else:
        sql = """ select nik, get_nama_karyawan(nik), mu.role_id, role_name
                  from fis_ms_user mu, fis_ms_role_apl mra
                  where mu.kd_apl = 'D_FIS'
                  and mu.kd_apl = mra.kd_apl and mu.role_id = mra.role_id
                  and nik = %(user)s"""
    data = conn.selectData(sql, param)
    try:
        conn.close()
        return data
    except Exception as e:
        Log.error(message="Error Data List Role : " + str(e))
        return {'status': False, 'message': 'Failed to retrieve data'}
