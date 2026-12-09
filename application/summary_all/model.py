from common.satconnectserver2 import DatabasePG
import globalVar
from common.satconnectserver2.satlog import Logger

Log = Logger()


MONTH_COLUMNS = tuple('kap_%d' % month for month in range(1, 13))


def getSummaryAll_model():
    conn = DatabasePG(globalVar.DB_APL)
    sql = """
        SELECT
            COALESCE(NULLIF(BTRIM(tahun_dev::text), ''), NULLIF(BTRIM(sr_tahun::text), '')) AS tahun_sr,
            kategori_grup,
            nama_aplikasi,
            kategori,
            status_review,
            dept_pengaju,
            pic_fis,
            COALESCE(kapasitas_modul, 0) AS kapasitas_modul,
            {months}
        FROM public.fis_workplan_dtl
        ORDER BY kategori_grup, nama_aplikasi, no
    """.format(months=', '.join('COALESCE(%s, 0)' % column for column in MONTH_COLUMNS))
    try:
        return conn.selectData(sql, {})
    except Exception as e:
        Log.error(message="getSummaryAll_model: " + str(e))
        return {'status': False, 'message': 'Failed to retrieve Summary All data'}
    finally:
        conn.close()