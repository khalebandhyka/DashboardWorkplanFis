from threading import Lock

import globalVar
from common.satconnectserver2 import DatabasePG
from common.satconnectserver2.satlog import Logger

Log = Logger()

RINGKAS = ('AKSES_HALAMAN', 'LIHAT_DATA')
_RINGKAS_SQL = "'AKSES_HALAMAN', 'LIHAT_DATA'"
_log_ready = False
_log_lock = Lock()

_CREATE_TABLE_SQL = """
    CREATE TABLE IF NOT EXISTS public.workplan_activity_log (
        id         BIGSERIAL PRIMARY KEY,
        waktu      TIMESTAMP NOT NULL,
        nik        VARCHAR(50),
        nama       VARCHAR(200),
        user_level VARCHAR(100),
        kd_store   VARCHAR(50),
        ip         VARCHAR(64),
        user_agent VARCHAR(300),
        kategori   VARCHAR(30) NOT NULL,
        aksi       VARCHAR(300) NOT NULL,
        path       VARCHAR(500),
        method     VARCHAR(10),
        status     INTEGER,
        detail     TEXT,
        jumlah     INTEGER NOT NULL DEFAULT 1
    )
"""

_CREATE_INDEX_SQL = (
    "CREATE INDEX IF NOT EXISTS ix_workplan_activity_log_waktu "
    "ON public.workplan_activity_log (waktu DESC)",
    "CREATE INDEX IF NOT EXISTS ix_workplan_activity_log_nik "
    "ON public.workplan_activity_log (nik, waktu DESC)",
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_workplan_activity_log_ringkas "
    "ON public.workplan_activity_log (nik, kategori, aksi, ((waktu)::date)) "
    "WHERE kategori IN (%s)" % _RINGKAS_SQL,
)

_UPSERT_SQL = """
    INSERT INTO public.workplan_activity_log
        (waktu, nik, nama, user_level, kd_store, ip, user_agent,
         kategori, aksi, path, method, status, detail)
    VALUES (
        %(waktu)s, %(nik)s, %(nama)s,
        COALESCE(
            %(user_level)s,
            (SELECT ra.role_name
             FROM public.fis_ms_user mu
             JOIN public.fis_ms_role_apl ra
               ON ra.role_id = mu.role_id AND ra.kd_apl = mu.kd_apl
             WHERE mu.nik = %(nik)s AND mu.kd_apl = 'D_FIS'
             LIMIT 1)
        ),
        %(kd_store)s, %(ip)s, %(user_agent)s, %(kategori)s, %(aksi)s,
        %(path)s, %(method)s, %(status)s, %(detail)s
    )
    ON CONFLICT (nik, kategori, aksi, ((waktu)::date))
        WHERE kategori IN (__RINGKAS__)
    DO UPDATE SET
        waktu = EXCLUDED.waktu,
        jumlah = public.workplan_activity_log.jumlah + 1,
        kd_store = EXCLUDED.kd_store,
        ip = EXCLUDED.ip,
        user_agent = EXCLUDED.user_agent,
        path = EXCLUDED.path,
        method = EXCLUDED.method,
        status = EXCLUDED.status,
        detail = EXCLUDED.detail
""".replace('__RINGKAS__', _RINGKAS_SQL)

_INSERT_SQL = _UPSERT_SQL.split('ON CONFLICT', 1)[0]

_LOG_COLUMNS = (
    'id', 'waktu', 'nik', 'nama', 'user_level', 'kd_store', 'ip',
    'user_agent', 'kategori', 'aksi', 'path', 'method', 'status',
    'detail', 'jumlah',
)


def _db_error(result):
    return result.get('errormsg') or result.get('msg') or 'Kesalahan database tidak diketahui'


def ensure_log_table():
    global _log_ready
    if _log_ready:
        return True

    with _log_lock:
        if _log_ready:
            return True
        conn = DatabasePG(globalVar.DB_APL)
        try:
            result = conn.executeData(_CREATE_TABLE_SQL, {})
            if not result.get('status'):
                Log.error(message='Gagal membuat tabel workplan_activity_log: ' + _db_error(result))
                return False
            for sql in _CREATE_INDEX_SQL:
                result = conn.executeData(sql, {})
                if not result.get('status'):
                    Log.error(message='Gagal membuat indeks workplan_activity_log: ' + _db_error(result))
                    return False
            _log_ready = True
            return True
        except Exception as exc:
            Log.error(message='Gagal menyiapkan tabel workplan_activity_log: ' + str(exc))
            return False
        finally:
            conn.close()


def record_activity(values):
    if not ensure_log_table():
        return False

    conn = DatabasePG(globalVar.DB_APL)
    try:
        result = conn.executeData(_UPSERT_SQL, values)
        if result.get('status'):
            return True

        Log.error(message='Gagal menggabungkan log aktivitas: ' + _db_error(result))
        result = conn.executeData(_INSERT_SQL, values)
        if result.get('status'):
            return True
        Log.error(message='Gagal menyimpan log aktivitas: ' + _db_error(result))
        return False
    except Exception as exc:
        Log.error(message='Gagal menyimpan log aktivitas: ' + str(exc))
        return False
    finally:
        conn.close()


def get_activity_logs(filters, page, per_page):
    if not ensure_log_table():
        return [], 0, [], 'Tabel log aktivitas tidak dapat disiapkan.'

    clauses = []
    params = {}
    if filters.get('q'):
        clauses.append("(nama ILIKE %(q)s OR nik ILIKE %(q)s OR aksi ILIKE %(q)s)")
        params['q'] = '%' + filters['q'] + '%'
    if filters.get('kategori'):
        clauses.append('kategori = %(kategori)s')
        params['kategori'] = filters['kategori']
    if filters.get('dari'):
        clauses.append('waktu >= %(dari)s::date')
        params['dari'] = filters['dari']
    if filters.get('sampai'):
        clauses.append('waktu < %(sampai)s::date + 1')
        params['sampai'] = filters['sampai']
    where_sql = ('WHERE ' + ' AND '.join(clauses)) if clauses else ''

    conn = DatabasePG(globalVar.DB_APL)
    try:
        total_result = conn.selectData(
            'SELECT COUNT(*) FROM public.workplan_activity_log ' + where_sql,
            params,
        )
        if not total_result.get('status'):
            error = _db_error(total_result)
            Log.error(message='Gagal menghitung log aktivitas: ' + error)
            return [], 0, [], error
        total = total_result['data'][0][0]
        pages = max((total + per_page - 1) // per_page, 1)
        page = min(page, pages)

        rows_result = conn.selectData(
            'SELECT ' + ', '.join(_LOG_COLUMNS) +
            ' FROM public.workplan_activity_log ' + where_sql +
            ' ORDER BY waktu DESC, id DESC LIMIT %(limit)s OFFSET %(offset)s',
            dict(params, limit=per_page, offset=(page - 1) * per_page),
        )
        if not rows_result.get('status'):
            error = _db_error(rows_result)
            Log.error(message='Gagal membaca log aktivitas: ' + error)
            return [], 0, [], error
        rows = [dict(zip(_LOG_COLUMNS, row)) for row in rows_result['data']]

        categories_result = conn.selectData(
            'SELECT DISTINCT kategori FROM public.workplan_activity_log ORDER BY kategori',
            {},
        )
        if not categories_result.get('status'):
            error = _db_error(categories_result)
            Log.error(message='Gagal membaca kategori log aktivitas: ' + error)
            return [], 0, [], error
        categories = [row[0] for row in categories_result['data']]
        return rows, total, categories, None
    except Exception as exc:
        Log.error(message='Gagal memuat log aktivitas: ' + str(exc))
        return [], 0, [], str(exc)
    finally:
        conn.close()
