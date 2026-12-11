from common.satconnectserver2 import DatabasePG
import globalVar
from common.satconnectserver2.satlog import Logger

Log = Logger()


def getDepartemen_model():
    conn = DatabasePG(globalVar.DB_APL)
    try:
        return conn.selectData("""select kode_jabatan, nama_jabatan, coalesce(kd_div, ''), coalesce(nama_div, '')
                                  from fis_dept order by kd_div nulls last, kode_jabatan""", {})
    except Exception as e:
        Log.error(message="Error Master Departemen : " + str(e))
        return {'status': False}
    finally:
        conn.close()


# Tiap query mengembalikan baris hanya jika ada yang berubah; 0 baris = kode kembar (insert) / data tidak ada (update, delete)
MASTER_DEPARTEMEN_SQL = {
    'insert': """insert into fis_dept (kode_jabatan, nama_jabatan, kd_div, nama_div, nik_upd)
                 values (%(kode)s, %(nama)s, %(kd_div)s, %(nama_div)s, %(nik)s)
                 on conflict (kode_jabatan) do nothing returning kode_jabatan""",
    'update': """update fis_dept set nama_jabatan = %(nama)s, kd_div = %(kd_div)s, nama_div = %(nama_div)s, nik_upd = %(nik)s
                 where kode_jabatan = %(kode)s returning kode_jabatan""",
    'delete': "delete from fis_dept where kode_jabatan = %(kode)s returning kode_jabatan",
}


def MasterDepartemen_model(aksi, param):
    """'ok' jika berubah dan di-commit, 'none' jika tidak ada yang berubah, 'error' jika query gagal."""
    conn = DatabasePG(globalVar.DB_APL)
    try:
        res = conn.selectData(MASTER_DEPARTEMEN_SQL[aksi], param)
        if not res['status']:
            Log.error(message="Master Departemen %s: %s" % (aksi, res.get('errormsg')))
            return 'error'
        if not res['data']:
            return 'none'
        if not conn.forCommit()['status']:
            return 'error'
        return 'ok'
    except Exception as e:
        Log.error(message="Master Departemen %s: %s" % (aksi, e))
        return 'error'
    finally:
        conn.close()
