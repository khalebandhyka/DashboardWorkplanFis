from common.satconnectserver2 import DatabasePG
import globalVar
from common.satconnectserver2.satlog import Logger

Log = Logger()


# Kolom catatan progress per bulan di fis_workplan_dtl: progress_01 = Januari ... progress_12 = Desember
PROGRESS_COLS = ['progress_%02d' % i for i in range(1, 13)]


def getDataMaster_model(costCenter=None):
    conn = DatabasePG(globalVar.DB_APL)
    sql = """
        SELECT
            no,
            deskripsi,
            dept_pengaju,
            kategori_grup,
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
            COALESCE(kapasitas_modul, 0) AS modul_disetujui,
            (
                COALESCE(kap_1, 0) + COALESCE(kap_2, 0) + COALESCE(kap_3, 0) +
                COALESCE(kap_4, 0) + COALESCE(kap_5, 0) + COALESCE(kap_6, 0) +
                COALESCE(kap_7, 0) + COALESCE(kap_8, 0) + COALESCE(kap_9, 0) +
                COALESCE(kap_10, 0) + COALESCE(kap_11, 0) + COALESCE(kap_12, 0)
            ) AS total_realisasi,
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
            prioritas_user AS prioritas,
            to_char(jadwal_develove, 'YYYY-MM') AS jadwal_mulai,
            to_char(jadwal_develove2, 'YYYY-MM') AS jadwal_selesai,
            nama_aplikasi,
            kategori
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
        Log.error(message=f"Error Data Master : {e}")
        return {"status": False, "message": "Failed to retrieve data"}
    finally:
        conn.close()


def getProgressBulanan_model(costCenter=None):
    # Catatan progress per bulan: progress_01 (Januari) sampai progress_12 (Desember)
    conn = DatabasePG(globalVar.DB_APL)
    sql = "select no, " + ", ".join(PROGRESS_COLS) + " from public.fis_workplan_dtl"
    params = {}
    if costCenter is not None:
        sql += " where upper(btrim(cost_centre)) = upper(btrim(%(costCenter)s))"
        params['costCenter'] = costCenter
    try:
        return conn.selectData(sql, params)
    except Exception as e:
        Log.error(message="getProgressBulanan_model: " + str(e))
        return {'status': False, 'message': 'Failed to retrieve data'}
    finally:
        conn.close()


def simpanProgressBulanan_model(param):
    # param: no, bulan {1..12: teks, kosong = dikosongkan di database}, nik
    conn = DatabasePG(globalVar.DB_APL)
    try:
        sets = ", ".join("%s=%%(p%02d)s" % (col, i) for i, col in enumerate(PROGRESS_COLS, 1))
        params = {'no': param['no']}
        for i in range(1, 13):
            params['p%02d' % i] = param['bulan'].get(i) or None

        sql = ("update public.fis_workplan_dtl set " + sets +
               " where no=%(no)s returning no")
        data = conn.selectData(sql, params)
        if not data.get('status'):
            return {'status': 'error', 'message': 'Progress gagal disimpan.', 'title': 'Gagal'}
        if not data.get('data'):
            return {'status': 'error', 'message': 'Workplan tidak ditemukan.', 'title': 'Gagal'}

        committed = conn.forCommit()
        if not committed.get('status'):
            return {'status': 'error', 'message': 'Progress gagal disimpan.', 'title': 'Gagal'}
        return {'status': 'success', 'message': 'Progress berhasil disimpan.', 'title': 'Berhasil'}
    except Exception as e:
        Log.error(message="simpanProgressBulanan_model: " + str(e))
        return {'status': 'error', 'message': f'Terjadi kesalahan: {str(e)}', 'title': 'Gagal'}
    finally:
        conn.close()


# Kolom status dokumen di fis_workplan_dtl, urutannya sama dengan DOK_KEYS di transaction.py
DOK_COLS = ['form_fmb', 'prosedur', 'p_package', 'uat', 'p_to', 'production', 'dummy', 'user_manual']


def simpanDataMaster_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    try:
        kap_sets = ", ".join("kap_%d=%%(k%d)s" % (i, i) for i in range(1, 13))
        dok_sets = ", ".join("%s=%%(d%d)s" % (col, i) for i, col in enumerate(DOK_COLS))
        params = {
            'no': param['no'], 'deskripsi': param['deskripsi'], 'pic': param['pic'],
            'jenisProject': param['jenisProject'], 'prioritas': param['prioritas'],
            'noSr': param['noSr'], 'approvalIt': param['approvalIt'],
            'statusSr': param['statusSr'], 'statusSrUbah': param['statusSrUbah'],
            'statusProject': param['statusProject'],
            'mulai': param['mulai'], 'selesai': param['selesai'],
            'kapasitas': param['kapasitas'], 'noted': param['noted'],
        }
        for i in range(12):
            params['k%d' % (i + 1)] = param['bulan'][i]
        for i in range(len(DOK_COLS)):
            params['d%d' % i] = param['dok'][i]

        sql = ("""update public.fis_workplan_dtl
                  set deskripsi=%(deskripsi)s, pic_fis=%(pic)s, jenis_project=%(jenisProject)s,
                      prioritas_user=%(prioritas)s, no_sr=%(noSr)s, app_it=%(approvalIt)s,
                      -- status_review juga dipakai alur workplan (APPROVE/REVISI/...), hanya diubah jika user mengubahnya
                      status_review=CASE WHEN %(statusSrUbah)s THEN %(statusSr)s ELSE status_review END,
                      -- status_project: N = New, L = Lanjut, T = Take Out. Yang sudah Take Out dikunci (tidak bisa diubah)
                      status_project=CASE WHEN upper(btrim(status_project)) IN ('T', 'TAKE OUT', 'TAKEOUT')
                                          THEN status_project ELSE %(statusProject)s END,
                      jadwal_develove=%(mulai)s::date, jadwal_develove2=%(selesai)s::date,
                      kapasitas_modul=%(kapasitas)s, noted=%(noted)s, """
               + dok_sets + ", " + kap_sets +
               " where no=%(no)s returning no")
        data = conn.selectData(sql, params)
        if not data.get('status'):
            return {'status': 'error', 'message': 'Data gagal disimpan.', 'title': 'Gagal'}
        if not data.get('data'):
            return {'status': 'error', 'message': 'Workplan tidak ditemukan.', 'title': 'Gagal'}
        committed = conn.forCommit()
        if not committed.get('status'):
            return {'status': 'error', 'message': 'Data gagal disimpan.', 'title': 'Gagal'}
        return {'status': 'success', 'message': 'Data berhasil disimpan.', 'title': 'Berhasil'}
    except Exception as e:
        Log.error(message="simpanDataMaster_model: " + str(e))
        return {'status': 'error', 'message': f'Terjadi kesalahan: {str(e)}', 'title': 'Gagal'}
    finally:
        conn.close()


def getDashboardSummary_model(costCenter=None):
    conn = DatabasePG(globalVar.DB_APL)
    kap = ", ".join(f"kap_{i}" for i in range(1, 13))
    # fis_workplan_dtl hanya berisi pengajuan yang sudah APPROVE (data lama status_review NULL ikut dianggap disetujui);
    # REVISI/HOLD/REJECT/PENDING masih tinggal di penampung_pengajuan sampai disinkron
    sql = f"""
        SELECT CASE WHEN status_review IN ('REVISI', 'HOLD', 'REJECT') THEN status_review ELSE 'APPROVE' END,
               no_sr, deskripsi, kategori, nama_aplikasi, kategori_grup, pic_fis, jenis_project, dept_pengaju,
               coalesce(sr_tahun::text, substring(no_faktur from '([0-9]{{4}})$'), tahun_dev::text),
               to_char(jadwal_develove, 'YYYY-MM-DD'), to_char(jadwal_develove2, 'YYYY-MM-DD'),
               kapasitas_modul, {kap},
               form_fmb, prosedur, p_package, uat, p_to, production, dummy, user_manual,
               catatan_review,
               TRUE, app_it, status_project
        FROM public.fis_workplan_dtl
        WHERE %(costCenter)s::text IS NULL OR upper(btrim(cost_centre)) = upper(btrim(%(costCenter)s))
        UNION ALL
        SELECT status_review, no_sr, deskripsi, kategori, nama_aplikasi, kategori_grup, pic_fis, jenis_project, dept_pengaju,
               -- Tahun dari no_faktur (dibuat oleh jam server aplikasi); now() di DB tidak bisa dipercaya
               coalesce(substring(no_faktur from '([0-9]{{4}})$'), tahun_dev::text),
               NULL, NULL,
               kapasitas_modul, {", ".join(["NULL"] * 12)},
               {", ".join(["NULL"] * 8)},
               catatan_review,
               FALSE, NULL, NULL
        FROM public.penampung_pengajuan
        WHERE status_sinkronisasi = 'BELUM'
          AND status_review IN ('PENDING', 'REVISI', 'HOLD', 'REJECT')
          AND (%(costCenter)s::text IS NULL OR upper(btrim(cost_centre)) = upper(btrim(%(costCenter)s)))
    """
    try:
        return conn.selectData(sql, {'costCenter': costCenter})
    except Exception as e:
        Log.error(message=f"Error Dashboard Summary : {e}")
        return {"status": False, "message": "Failed to retrieve data"}
    finally:
        conn.close()