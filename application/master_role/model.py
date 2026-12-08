import json
from common.satconnectserver2 import DatabasePG
import globalVar
from common.satconnectserver2.satlog import Logger

Log = Logger()


def getRole_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    iddept = param.get('dept_id')
    if iddept == 'a':
        sql = """ select role_id,role_name from fis_ms_role_apl where kd_apl='D_FIS';"""
        data = conn.select(sql)
    else:
        sql = """ select role_id,role_name from fis_ms_role_apl where role_id=%(dept_id)s AND kd_apl='D_FIS'"""
        data = conn.selectData(sql, param)
    try:
        conn.close()
        return data
    except Exception as e:
        Log.error(message="Error Data List Role : " + str(e))
        return {'status': False, 'message': 'Failed to retrieve data'}


def SimpanRole_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    error = 0
    try:
        role = param.get('kdDept')
        params = {
            'namaDept': param.get('namaDept'),
            'user':     param.get('nikUser'),
            'kdrole':   param.get('kdDept')
        }
        if role:
            sqlhead = """UPDATE public.fis_ms_role_apl
                         SET role_name=%(namaDept)s where role_id=%(kdrole)s"""
        else:
            sqlhead = """INSERT INTO public.fis_ms_role_apl
                         (kd_apl, role_name, tgl_buat, u_buat, status_aktif)
                         VALUES('D_FIS', %(namaDept)s, NOW(), %(user)s, 'T'::character varying)
                         ON CONFLICT (role_id)
                         DO UPDATE SET role_name=%(namaDept)s;"""
        updHdr = conn.executeData(sqlhead, params)
        if not updHdr['status']:
            error += 1
        if error == 0:
            return json.dumps({"status": "success", "message": "Data berhasil diperbarui!", "title": "Berhasil"})
        else:
            Log.error(message="gagal simpan Master Role")
            return json.dumps({'status': 'error', 'message': 'Simpan Gagal!', 'title': 'Gagal'})
    except Exception as db_error:
        Log.error(message="master Role: " + str(db_error))
        return json.dumps({'status': 'error', 'message': f'Terjadi kesalahan: {str(db_error)}', 'title': 'Gagal'})


def HapusRole_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    try:
        delete_pages_sql = """DELETE FROM public.fis_ms_user_page
                              WHERE nik=%(role_id)s AND kd_apl='D_FIS'"""
        delete_pages = conn.executeDataNoCommit(delete_pages_sql, param)
        if not delete_pages['status']:
            return json.dumps({'status': 'error', 'message': 'Role gagal dihapus.', 'title': 'Gagal'})

        delete_role_sql = """DELETE FROM public.fis_ms_role_apl role
                             WHERE role.role_id=%(role_id)s AND role.kd_apl='D_FIS'
                               AND lower(btrim(role.role_name)) NOT IN ('admin', 'administrator')
                               AND NOT EXISTS (
                                   SELECT 1
                                   FROM public.fis_ms_user user_role
                                   WHERE user_role.role_id=role.role_id
                                     AND user_role.kd_apl=role.kd_apl
                               )"""
        delete_role = conn.executeDataNoCommit(delete_role_sql, param)
        if not delete_role['status']:
            return json.dumps({'status': 'error', 'message': 'Role gagal dihapus.', 'title': 'Gagal'})
        if int(delete_role.get('rowcount') or 0) == 0:
            return json.dumps({
                'status': 'error',
                'message': 'Role tidak ditemukan, role Admin tidak dapat dihapus, atau role masih digunakan akun.',
                'title': 'Gagal',
            })

        committed = conn.forCommit()
        if not committed['status']:
            return json.dumps({'status': 'error', 'message': 'Role gagal dihapus.', 'title': 'Gagal'})
        return json.dumps({"status": "success", "message": "Role berhasil dihapus.", "title": "Berhasil"})
    except Exception as db_error:
        Log.error(message="hapus Master Role: " + str(db_error))
        return json.dumps({'status': 'error', 'message': 'Terjadi kesalahan saat menghapus role.', 'title': 'Gagal'})
    finally:
        conn.close()


def Get_listMenu_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    try:
        # Ambil nama role & cek apakah role ini Admin
        role_sql = """
            SELECT role_name
            FROM public.fis_ms_role_apl
            WHERE role_id = %(roleId)s AND kd_apl = 'D_FIS'
        """
        role_res = conn.selectData(role_sql, param)
        role_name = role_res['data'][0][0] if (role_res.get('status') and role_res.get('data')) else ''
        is_admin_role = role_name.strip().lower() in ('admin', 'administrator')

        # Ambil seluruh daftar menu + status akses (jika admin, paksa tercentang semua).
        # det_role dan workplan_admin disembunyikan dari daftar centang:
        #  - det_role       : dibuka lewat tombol Detail Role
        #  - workplan_admin : khusus Admin, tidak boleh diberikan ke role lain
        # IS DISTINCT FROM dipakai supaya baris parent (menu_pilih NULL) tidak ikut terbuang.
        sql = """
            SELECT DISTINCT
                mp.kd_page,
                mp.desc_page,
                mp.parent,
                CASE
                    WHEN %(isAdmin)s THEN mp.kd_page
                    ELSE mup.kd_page
                END AS checked_page,
                mp.form
            FROM fis_ms_page mp
            LEFT JOIN fis_ms_user_page mup
              ON mp.kd_page = mup.kd_page
             AND mup.kd_apl = 'D_FIS'
             AND mup.nik = %(roleId)s::text
            WHERE mp.kd_apl = 'D_FIS'
              AND mp.kd_page IS DISTINCT FROM 'det_role'
              AND mp.menu_pilih IS DISTINCT FROM 'det_role'
            ORDER BY mp.parent NULLS FIRST, mp.kd_page
        """
        query_param = {
            'roleId': param.get('roleId'),
            'isAdmin': is_admin_role
        }
        data = conn.selectData(sql, query_param)
        if data.get('status'):
            data['role_name'] = role_name
            data['is_admin_role'] = is_admin_role
        return data
    except Exception as e:
        Log.error(message="Error Data List Menu : " + str(e))
        return {'status': False, 'message': 'Failed to retrieve data'}
    finally:
        conn.close()


def SimpanRolePage_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    error = 0
    try:
        # Proteksi: Role Admin tidak perlu/tidak boleh diubah manual karena selalu full akses
        check_sql = """
            SELECT lower(btrim(role_name)) IN ('admin', 'administrator')
            FROM public.fis_ms_role_apl
            WHERE role_id = %(kd_role)s AND kd_apl = 'D_FIS'
        """
        chk = conn.selectData(check_sql, param)
        if chk.get('status') and chk.get('data') and chk['data'][0][0]:
            return json.dumps({
                "status": "info",
                "message": "Role Admin otomatis memiliki akses penuh ke seluruh menu.",
                "title": "Informasi"
            })

        pilihanpage = [
            nik for nik in param.get('pilihanpage', [])
            if str(nik).strip() not in ('', 'det_role')
        ]
        sqldel = """DELETE FROM public.fis_ms_user_page WHERE nik = %(kd_role)s::text AND kd_apl = 'D_FIS'"""
        delall = conn.executeDataNoCommit(sqldel, param)
        if not delall['status']:
            error += 1

        for kdpage in set(pilihanpage):
            parameter = {
                'kdpage':  kdpage,
                'kd_role': str(param.get('kd_role')),
            }
            sqlRolePage = """
                INSERT INTO public.fis_ms_user_page (nik, kd_page, kd_apl, tgl_input)
                VALUES (%(kd_role)s, %(kdpage)s, 'D_FIS', now())
                ON CONFLICT (nik, kd_page, kd_apl) DO NOTHING;
            """
            insPage = conn.executeDataNoCommit(sqlRolePage, parameter)
            if not insPage['status']:
                error += 1

        if error == 0:
            conn.forCommit()
            return json.dumps({"status": "success", "message": "Hak akses role berhasil disimpan!", "title": "Berhasil"})
        else:
            Log.error(message="gagal simpan Role Page")
            return json.dumps({'status': 'error', 'message': 'Simpan Gagal!', 'title': 'Gagal'})
    except Exception as e:
        Log.error(message="Error Simpan Page Role : " + str(e))
        return json.dumps({'status': 'error', 'message': f'Terjadi kesalahan: {str(e)}', 'title': 'Gagal'})
    finally:
        conn.close()
