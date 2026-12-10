from common.satconnectserver2 import DatabasePG
import globalVar
from common.satconnectserver2.satlog import Logger

Log = Logger()


def getSummaryMonthly_model(costCenter=None):
    """Data workplan beserta realisasi modul per bulan (kap_1 = Januari ... kap_12 = Desember).
    costCenter None = semua cost center (Admin / FIS); selain itu hanya cost center tersebut."""
    conn = DatabasePG(globalVar.DB_APL)
    sql = """
        SELECT
            no,
            nama_aplikasi,
            deskripsi,
            kategori_grup,
            kategori,
            pic_fis,
            jenis_project,
            no_sr,
            app_it,
            status_review,
            noted,
            CASE
                WHEN jadwal_develove IS NOT NULL AND jadwal_develove2 IS NOT NULL
                THEN to_char(jadwal_develove, 'Mon-YY') || ' s/d ' || to_char(jadwal_develove2, 'Mon-YY')
            END AS jadwal,
            status_project,
            COALESCE(kapasitas_modul, 0) AS target_modul,
            form_fmb,
            prosedur,
            p_package,
            uat,
            p_to,
            production,
            dummy,
            user_manual,
            kap_1, kap_2, kap_3, kap_4,
            kap_5, kap_6, kap_7, kap_8,
            kap_9, kap_10, kap_11, kap_12,
            -- Tahun SR dari pengajuan; data lama yang belum punya tahun_dev tetap pakai sr_tahun
            COALESCE(tahun_dev::text, sr_tahun::text) AS tahun,
            prioritas_user AS prioritas
        FROM fis_workplan_dtl
    """
    params = {}
    if costCenter is not None:
        sql += " WHERE upper(btrim(cost_centre)) = upper(btrim(%(costCenter)s))"
        params['costCenter'] = costCenter
    sql += " ORDER BY no"
    try:
        return conn.selectData(sql, params)
    except Exception as e:
        Log.error(message=f"Error Summary Monthly : {e}")
        return {"status": False, "message": "Failed to retrieve data"}
    finally:
        conn.close()