from common.satconnectserver2 import DatabasePG
import globalVar
from common.satconnectserver2.satlog import Logger

Log = Logger()


def getPicFis_model():
    conn = DatabasePG(globalVar.DB_APL)
    # HIKMATULOH (intern, jabatan INTERNSHIP) ikut dihitung PIC FIS sesuai data workplan
    sql = """select nik, nama from karyawan_all
             where (jabatan = 'Fis Specialist' and status_aktif = 'Y') or nik = '0210090341'
             order by nama"""
    try:
        data = conn.selectData(sql, {})
        conn.close()
        return data
    except Exception as e:
        Log.error(message="Error Data PIC FIS : " + str(e))
        return {'status': False, 'message': 'Failed to retrieve data'}


def getJenisAplikasi_model():
    conn = DatabasePG(globalVar.DB_APL)
    sql = """select nama_ktg from fis_katagori
             union select kategori from fis_workplan_dtl where coalesce(kategori, '') <> ''
             union select kategori from public.penampung_pengajuan
                   where coalesce(kategori, '') <> ''
             order by 1"""
    try:
        data = conn.selectData(sql, {})
        conn.close()
        return data
    except Exception as e:
        Log.error(message="Error Data Jenis Aplikasi : " + str(e))
        return {'status': False, 'message': 'Failed to retrieve data'}


def getMasterKategori_model():
    conn = DatabasePG(globalVar.DB_APL)
    try:
        return {
            'jenis':    conn.selectData("select kd_ktg, nama_ktg from fis_katagori order by nama_ktg", {}),
            'grup':     conn.selectData("""select distinct upper(btrim(af_kategori)) from application_fis
                                           where coalesce(btrim(af_kategori), '') <> '' order by 1""", {}),
            'aplikasi': conn.selectData("""select af_code, af_name from application_fis
                                           where coalesce(btrim(af_name), '') <> '' order by af_name""", {}),
        }
    except Exception as e:
        Log.error(message="Error Master Kategori : " + str(e))
        return {}
    finally:
        conn.close()


# Tiap query mengembalikan baris hanya jika berhasil; 0 baris = nama kembar / data tidak ada.
# application_fis menampung 2 daftar yang tidak berhubungan: af_name (Nama Aplikasi) dan af_kategori (Kategori).
# Tambah = baris baru yang hanya mengisi kolomnya; hapus = kosongkan selnya, baris yang jadi kosong total dibuang.
# shortcut: kode baru = max + 1 (tabel lama tanpa sequence), dua admin menambah bersamaan bisa bentrok; pakai sequence jika halaman ini ramai.
MASTER_KATEGORI_SQL = {
    ('jenis', 'insert'): """insert into fis_katagori (kd_ktg, nama_ktg)
        select (select coalesce(max(kd_ktg::int), 0) + 1 from fis_katagori where kd_ktg ~ '^[0-9]+$')::varchar, %(nama)s
        where not exists (select 1 from fis_katagori where upper(btrim(nama_ktg)) = %(nama)s)
        returning kd_ktg""",
    ('jenis', 'delete'): "delete from fis_katagori where kd_ktg = %(id)s returning kd_ktg",
    ('grup', 'insert'): """insert into application_fis (af_code, af_name, af_kategori)
        select (select coalesce(max(af_code), 0) + 1 from application_fis), null, %(nama)s
        where not exists (select 1 from application_fis where upper(btrim(af_kategori)) = %(nama)s)
        returning af_kategori""",
    ('grup', 'delete'): """with u as (
            update application_fis set af_kategori = null
            where upper(btrim(af_kategori)) = %(id)s returning af_code, af_name),
        d as (delete from application_fis where af_code in (select af_code from u where coalesce(btrim(af_name), '') = ''))
        select af_code from u""",
    ('aplikasi', 'insert'): """insert into application_fis (af_code, af_name, af_kategori)
        select (select coalesce(max(af_code), 0) + 1 from application_fis), %(nama)s, null
        where not exists (select 1 from application_fis where upper(btrim(af_name)) = %(nama)s)
        returning af_code""",
    ('aplikasi', 'delete'): """with u as (
            update application_fis set af_name = null
            where af_code = %(id)s returning af_code, af_kategori),
        d as (delete from application_fis where af_code in (select af_code from u where coalesce(btrim(af_kategori), '') = ''))
        select af_code from u""",
}


def MasterKategori_model(tipe, aksi, param):
    """('ok', id) jika berubah dan di-commit, ('none', None) jika tidak ada yang berubah, ('error', None) jika query gagal."""
    conn = DatabasePG(globalVar.DB_APL)
    try:
        res = conn.selectData(MASTER_KATEGORI_SQL[(tipe, aksi)], param)
        if not res['status']:
            Log.error(message="Master Kategori %s %s: %s" % (tipe, aksi, res.get('errormsg')))
            return 'error', None
        if not res['data']:
            return 'none', None
        conn.forCommit()
        return 'ok', res['data'][0][0]
    except Exception as e:
        Log.error(message="Master Kategori %s %s: %s" % (tipe, aksi, e))
        return 'error', None
    finally:
        conn.close()
