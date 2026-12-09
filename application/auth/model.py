from common.satconnectserver2 import DatabasePG
import globalVar
from common.satconnectserver2.satlog import Logger

Log = Logger()


def getMenu_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    try:
        # Cek apakah user memiliki role Admin / Administrator
        check_admin_sql = """
            SELECT EXISTS (
                SELECT 1
                FROM public.fis_ms_user mu
                JOIN public.fis_ms_role_apl ra
                  ON ra.role_id = mu.role_id AND ra.kd_apl = mu.kd_apl
                WHERE mu.nik = %(nikUser)s
                  AND mu.kd_apl = 'D_FIS'
                  AND lower(btrim(ra.role_name)) IN ('admin', 'administrator', 'fis', 'finance information system')
            )
        """
        admin_res = conn.selectData(check_admin_sql, param)
        is_admin = bool(admin_res.get('status') and admin_res.get('data') and admin_res['data'][0][0])

        if is_admin:
            # Admin otomatis mendapatkan semua menu yang terdaftar di fis_ms_page
            sql = """
                SELECT DISTINCT desc_page, form, parent, kd_page, menu_pilih
                FROM fis_ms_page
                WHERE kd_apl = 'D_FIS'
                ORDER BY kd_page
            """
            data = conn.select(sql)
        else:
            sql = """
                SELECT DISTINCT desc_page, form, parent, mp.kd_page, mp.menu_pilih
                FROM fis_ms_page mp
                JOIN fis_ms_user_page mup
                  ON mp.kd_page = mup.kd_page AND mp.kd_apl = mup.kd_apl
                JOIN fis_ms_user mu
                  ON mu.kd_apl = mp.kd_apl AND to_number(mup.nik, '999999') = mu.role_id
                WHERE mp.kd_apl = 'D_FIS'
                  AND mu.nik = %(nikUser)s
                ORDER BY mp.kd_page
            """
            data = conn.selectData(sql, param)
        return data
    except Exception as e:
        Log.error(message="Error Data List Menu User : " + str(e))
        return {'status': False, 'message': 'Failed to retrieve data'}
    finally:
        conn.close()


def isAdminUser_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    try:
        sql = """select exists (
                     select 1
                     from public.fis_ms_user mu
                     join public.fis_ms_role_apl ra
                       on ra.role_id=mu.role_id and ra.kd_apl=mu.kd_apl
                     where mu.nik=%(nik)s and mu.kd_apl='D_FIS'
                       and lower(btrim(ra.role_name)) in ('admin', 'administrator', 'fis', 'finance information system')
                 )"""
        return conn.selectData(sql, param)
    except Exception as e:
        Log.error(message="isAdminUser_model: " + str(e))
        return {'status': False, 'message': 'Failed to retrieve data'}
    finally:
        conn.close()


def get_pengusul_profile_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    try:
        sql = """select nik, nama, coalesce(jabatan, ''), coalesce(cost_center, '')
                 from karyawan_all
                 where nik=%(nik)s"""
        data = conn.selectData(sql, param)
        conn.close()
        if data and data.get('status') and data.get('data'):
            return {
                'status': True,
                'nik': data['data'][0][0],
                'nama': data['data'][0][1],
                'jabatan': data['data'][0][2],
                'costCenter': data['data'][0][3],
            }
        return {'status': False, 'message': 'User tidak ditemukan'}
    except Exception as e:
        Log.error(message="get_pengusul_profile_model: " + str(e))
        return {'status': False, 'message': 'Failed to retrieve data'}
