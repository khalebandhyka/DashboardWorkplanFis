import json
from common.satconnectserver2 import DatabasePG
import globalVar
from common.satconnectserver2.satlog import Logger

Log = Logger()

PRIORITY_CONFLICT_SQL = """select exists (
    select 1
    from public.fis_workplan_dtl
    where upper(btrim(cost_centre))=upper(btrim(%(costCenter)s))
      and prioritas_user=%(prioritas)s
      and status_review is distinct from 'REJECT'
) or exists (
    select 1
    from public.penampung_pengajuan
    where upper(btrim(cost_centre))=upper(btrim(%(costCenter)s))
      and prioritas_user=%(prioritas)s
      and status_review <> 'REJECT'
      and status_sinkronisasi='BELUM'
      and not (
          %(no)s::numeric is not null
          and id=%(no)s::numeric
          and nik_pengusul=%(nik)s
          and status_review in ('DRAFT', 'REVISI')
      )
)"""

# Kunci transaksi supaya perubahan/penghapusan akun Admin tidak berjalan bersamaan
ADMIN_GUARD_LOCK_SQL = "select pg_advisory_xact_lock(hashtext('fis_admin_guard'))"

# Kolom catatan progress per bulan di fis_workplan_dtl: progress_01 = Januari ... progress_12 = Desember
PROGRESS_COLS = ['progress_%02d' % i for i in range(1, 13)]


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
                  AND lower(btrim(ra.role_name)) IN ('admin', 'administrator')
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
                       and lower(btrim(ra.role_name)) in ('admin', 'administrator')
                 )"""
        return conn.selectData(sql, param)
    except Exception as e:
        Log.error(message="isAdminUser_model: " + str(e))
        return {'status': False, 'message': 'Failed to retrieve data'}
    finally:
        conn.close()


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


def cekPrioritasPengajuan_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    try:
        data = conn.selectData(PRIORITY_CONFLICT_SQL, param)
        conn.close()
        return data
    except Exception as e:
        Log.error(message="cekPrioritasPengajuan_model: " + str(e))
        return {'status': False, 'message': 'Failed to check priority'}


def getDraftPengajuan_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    try:
        sql = """select id, no_faktur, deskripsi, nama_pengusul, cost_centre,
                        prioritas_user, tgl_input, nik_pengusul, dept_pengaju,
                        keterangan, NULL::text as nm_file_upload, tahun_dev
                 from public.penampung_pengajuan
                 where (status_review='DRAFT' or (%(revisi)s and status_review='REVISI'))
                   and status_sinkronisasi='BELUM'
                   and nik_pengusul=%(nik)s
                 order by id desc"""
        data = conn.selectData(sql, param)
        conn.close()
        return data
    except Exception as e:
        Log.error(message="getDraftPengajuan_model: " + str(e))
        return {'status': False, 'message': 'Failed to retrieve data'}


def getMonitoringPengajuan_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    try:
        sql = """select p.id, p.no_faktur, p.deskripsi, p.keterangan, p.nama_pengusul,
                        p.status_review, p.catatan_review, p.prioritas_user,
                        NULL::text as nm_file_upload,
                        flow.id, flow.nama_file, pendukung.id, pendukung.nama_file,
                        p.tahun_dev, p.tgl_review
                 from public.penampung_pengajuan p
                 left join public.penampung_pengajuan_file flow
                   on flow.pengajuan_id=p.id
                  and flow.kategori='FLOWCHART'
                 left join public.penampung_pengajuan_file pendukung
                   on pendukung.pengajuan_id=p.id
                  and pendukung.kategori='DATA_PENDUKUNG'
                 where p.nik_pengusul=%(nik)s
                   and p.status_review <> 'DRAFT'
                 order by p.id desc"""
        data = conn.selectData(sql, param)
        conn.close()
        return data
    except Exception as e:
        Log.error(message="getMonitoringPengajuan_model: " + str(e))
        return {'status': False, 'message': 'Failed to retrieve data'}


def getDraftFiles_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    try:
        sql = """select id, pengajuan_id, kategori, nama_file
                 from public.penampung_pengajuan_file
                 where pengajuan_id in (
                     select id from public.penampung_pengajuan
                     where (status_review='DRAFT' or (%(revisi)s and status_review='REVISI'))
                       and status_sinkronisasi='BELUM'
                       and nik_pengusul=%(nik)s
                 )
                 order by pengajuan_id, kategori"""
        data = conn.selectData(sql, param)
        conn.close()
        return data
    except Exception as e:
        Log.error(message="getDraftFiles_model: " + str(e))
        return {'status': False, 'message': 'Failed to retrieve draft files'}


def getWorkplanFile_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    try:
        sql = """select nama_file, isi
                 from public.penampung_pengajuan_file
                 where id=%(id)s and uploaded_by=%(nik)s"""
        data = conn.selectData(sql, param)
        conn.close()
        return data
    except Exception as e:
        Log.error(message="getWorkplanFile_model: " + str(e))
        return {'status': False, 'message': 'Failed to retrieve file'}


def getReviewPengajuanFile_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    try:
        sql = """select f.nama_file, f.isi
                 from public.penampung_pengajuan_file f
                 join public.penampung_pengajuan p on p.id=f.pengajuan_id
                 where f.id=%(id)s and p.status_review <> 'DRAFT'"""
        data = conn.selectData(sql, param)
        conn.close()
        return data
    except Exception as e:
        Log.error(message="getReviewPengajuanFile_model: " + str(e))
        return {'status': False, 'message': 'Failed to retrieve review file'}


def simpanDraftPengajuan_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    try:
        no = param.get('no')
        prioritas = param.get('prioritas')
        if prioritas is not None:
            # Serialize saves for the same Cost Center and priority before checking duplicates.
            lock_data = conn.selectData(
                """select pg_advisory_xact_lock(
                       hashtext(upper(btrim(%(costCenter)s))), %(prioritas)s
                   )""",
                param,
            )
            if not lock_data.get('status'):
                conn.close()
                return {
                    'status': 'error',
                    'message': 'Gagal memeriksa prioritas untuk Cost Center ini.',
                    'title': 'Gagal',
                }

            conflict = conn.selectData(PRIORITY_CONFLICT_SQL, param)
            if not conflict.get('status') or not conflict.get('data'):
                conn.close()
                return {
                    'status': 'error',
                    'message': 'Gagal memeriksa prioritas untuk Cost Center ini.',
                    'title': 'Gagal',
                }
            if conflict['data'][0][0]:
                conn.close()
                return {
                    'status': 'error',
                    'message': 'Prioritas {} sudah digunakan pada Cost Center {}.'.format(
                        prioritas, param.get('costCenter')
                    ),
                    'title': 'Prioritas sudah digunakan',
                }

        if no:
            sql = """with next_faktur as (
                         insert into public.fis_workplan_faktur_seq (tahun, nomor_terakhir)
                         select %(tahunFaktur)s, 1
                         where exists (
                             select 1 from public.penampung_pengajuan
                             where id=%(no)s and nik_pengusul=%(nik)s and no_faktur is null
                               and status_review in ('DRAFT', 'REVISI')
                               and status_sinkronisasi='BELUM'
                         )
                         on conflict (tahun)
                         do update set nomor_terakhir=public.fis_workplan_faktur_seq.nomor_terakhir + 1
                         returning tahun, nomor_terakhir
                     )
                     update public.penampung_pengajuan
                     set deskripsi=%(namaSystem)s, keterangan=%(deskripsi)s, prioritas_user=%(prioritas)s,
                         nama_pengusul=%(nama)s, nik_pengusul=%(nik)s,
                         dept_pengaju=%(dept)s, cost_centre=%(costCenter)s,
                         tahun_dev=%(tahunDev)s,
                         no_faktur=coalesce(
                             public.penampung_pengajuan.no_faktur,
                             (select lpad(nomor_terakhir::text, 4, '0') ||
                                     '/SD/MUI-FIS/SZ01/' || tahun::text
                              from next_faktur)
                         ),
                         -- Revisi tetap berstatus REVISI (catatan reviewer dipertahankan) sampai dikirim ulang
                         tgl_input=coalesce(tgl_input, now()), tgl_update=now(), u_update=%(nik)s
                     where id=%(no)s and nik_pengusul=%(nik)s
                       and status_review in ('DRAFT', 'REVISI')
                       and status_sinkronisasi='BELUM'
                     returning id, no_faktur, status_review"""
        else:
            sql = """with next_faktur as (
                         insert into public.fis_workplan_faktur_seq (tahun, nomor_terakhir)
                         values (%(tahunFaktur)s, 1)
                         on conflict (tahun)
                         do update set nomor_terakhir=public.fis_workplan_faktur_seq.nomor_terakhir + 1
                         returning tahun, nomor_terakhir
                     )
                     insert into public.penampung_pengajuan
                     (deskripsi, keterangan, prioritas_user, nama_pengusul, nik_pengusul,
                      dept_pengaju, cost_centre, tahun_dev, no_faktur, status_review, tgl_input,
                      tgl_update, u_update)
                     select %(namaSystem)s, %(deskripsi)s, %(prioritas)s, %(nama)s, %(nik)s,
                            %(dept)s, %(costCenter)s, %(tahunDev)s,
                            lpad(nomor_terakhir::text, 4, '0') || '/SD/MUI-FIS/SZ01/' || tahun::text,
                            'DRAFT', now(), now(), %(nik)s
                     from next_faktur
                     returning id, no_faktur, status_review"""
        data = conn.selectData(sql, param)
        if not data.get('status'):
            conn.close()
            return {'status': 'error', 'message': 'Draft gagal disimpan.', 'title': 'Gagal'}
        if not data.get('data'):
            conn.close()
            return {
                'status': 'error',
                'message': 'Pengajuan tidak ditemukan atau tidak dapat diedit.',
                'title': 'Gagal',
            }
        pengajuan_id = data['data'][0][0]
        no_faktur = data['data'][0][1]
        is_revisi = data['data'][0][2] == 'REVISI'

        for category, uploaded_file in (param.get('files') or {}).items():
            file_param = {
                'pengajuanId': pengajuan_id,
                'kategori': category,
                'namaFile': uploaded_file['nama'],
                'isi': uploaded_file['isi'],
                'ukuran': uploaded_file['ukuran'],
                'uploadedBy': param['nik'],
            }
            saved_file = conn.executeDataNoCommit(
                """insert into public.penampung_pengajuan_file
                   (pengajuan_id, nama_file, kategori, isi, ukuran, uploaded_by, uploaded_at)
                   values (%(pengajuanId)s, %(namaFile)s, %(kategori)s, %(isi)s,
                           %(ukuran)s, %(uploadedBy)s, now())
                   on conflict (pengajuan_id, kategori)
                   do update set nama_file=excluded.nama_file, isi=excluded.isi,
                                 ukuran=excluded.ukuran, uploaded_by=excluded.uploaded_by,
                                 uploaded_at=now()""",
                file_param,
            )
            if not saved_file.get('status'):
                conn.close()
                return {'status': 'error', 'message': 'File gagal disimpan ke database.', 'title': 'Gagal'}

        committed = conn.forCommit()
        if not committed.get('status'):
            conn.close()
            return {'status': 'error', 'message': 'Draft gagal disimpan ke database.', 'title': 'Gagal'}
        conn.close()
        return {
            'status': 'success',
            'message': ('Perubahan revisi disimpan. Klik Kirim Revisi jika sudah lengkap.'
                        if is_revisi else 'Draft berhasil disimpan.'),
            'title': 'Berhasil',
            'revisi': is_revisi,
            'no': int(pengajuan_id),
            'noFaktur': no_faktur,
        }
    except Exception as e:
        Log.error(message="simpanDraftPengajuan_model: " + str(e))
        return {'status': 'error', 'message': f'Terjadi kesalahan: {str(e)}', 'title': 'Gagal'}


def kirimDraftPengajuan_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    try:
        sql = """update public.penampung_pengajuan
                 set status_review='PENDING', tgl_kirim=now(),
                     tgl_update=now(), u_update=%(nik)s
                 where id=%(no)s and nik_pengusul=%(nik)s
                   and status_review in ('DRAFT', 'REVISI') and status_sinkronisasi='BELUM'
                 returning id"""
        data = conn.selectData(sql, param)
        if not data.get('status') or not data.get('data'):
            conn.close()
            return {'status': 'error', 'message': 'Draft tidak ditemukan.', 'title': 'Gagal'}
        committed = conn.forCommit()
        if not committed.get('status'):
            conn.close()
            return {'status': 'error', 'message': 'Pengajuan gagal dikirim untuk review.', 'title': 'Gagal'}
        conn.close()
        return {'status': 'success', 'message': 'Pengajuan dikirim untuk review.', 'title': 'Berhasil'}
    except Exception as e:
        Log.error(message="kirimDraftPengajuan_model: " + str(e))
        return {'status': 'error', 'message': f'Terjadi kesalahan: {str(e)}', 'title': 'Gagal'}


def hapusDraftPengajuan_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    try:
        sql = """delete from public.penampung_pengajuan
                 where id=%(no)s and nik_pengusul=%(nik)s
                   and status_review='DRAFT' and status_sinkronisasi='BELUM'
                 returning id"""
        data = conn.selectData(sql, param)
        if not data.get('status'):
            conn.close()
            return {'status': 'error', 'message': 'Draft gagal dihapus.', 'title': 'Gagal'}
        if not data.get('data'):
            conn.close()
            return {'status': 'error', 'message': 'Draft tidak ditemukan.', 'title': 'Gagal'}
        committed = conn.forCommit()
        if not committed.get('status'):
            conn.close()
            return {'status': 'error', 'message': 'Perubahan gagal disimpan ke database.', 'title': 'Gagal'}
        conn.close()
        return {'status': 'success', 'message': 'Draft berhasil dihapus.', 'title': 'Berhasil'}
    except Exception as e:
        Log.error(message="hapusDraftPengajuan_model: " + str(e))
        return {'status': 'error', 'message': f'Terjadi kesalahan: {str(e)}', 'title': 'Gagal'}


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
                        and lower(btrim(ra.role_name)) in ('admin', 'administrator')),
              exists (select 1 from public.fis_ms_role_apl ra
                      where ra.role_id=%(txt_kd_role)s and ra.kd_apl='D_FIS'
                        and lower(btrim(ra.role_name)) in ('admin', 'administrator')),
              exists (select 1 from public.fis_ms_user mu
                      join public.fis_ms_role_apl ra on ra.role_id=mu.role_id and ra.kd_apl=mu.kd_apl
                      where mu.nik<>%(txt_nik)s and mu.kd_apl='D_FIS'
                        and lower(btrim(ra.role_name)) in ('admin', 'administrator'))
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
                     (nik, kd_apl, role_id, u_buat) values
                     (%(txt_nik)s, 'D_FIS', %(txt_kd_role)s, %(nikUser)s)
                     ON CONFLICT (nik, kd_apl)
                     DO UPDATE SET role_id=%(txt_kd_role)s, tgl_upd=now(), u_upd=%(nikUser)s;"""
        instUser = conn.executeDataNoCommit(sqlUser, param)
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


def getReviewPengajuan_model():
    conn = DatabasePG(globalVar.DB_APL)
    sql = """select no, no_faktur, deskripsi, nik_pengusul, nama_pengusul, dept_pengaju, cost_centre,
                    kategori, kategori_grup, prioritas_user, status_review, catatan_review,
                    pic_fis, jenis_project, keterangan, u_review,
                    to_char(tgl_review, 'DD Mon YYYY HH24:MI'), pic_it, programmer,
                    kapasitas_modul, status_sinkronisasi, nama_aplikasi, tahun_dev,
                    flowchart_file_id, flowchart_file_name, data_file_id, data_file_name
             from (
                 select id as no, no_faktur, deskripsi, nik_pengusul, nama_pengusul,
                        dept_pengaju, cost_centre, kategori, kategori_grup, prioritas_user,
                        status_review, catatan_review, pic_fis, jenis_project,
                        keterangan, u_review, tgl_review, pic_it, programmer, kapasitas_modul,
                        status_sinkronisasi, nama_aplikasi, tahun_dev,
                        (select f.id from public.penampung_pengajuan_file f
                         where f.pengajuan_id=staged.id and f.kategori='FLOWCHART') as flowchart_file_id,
                        (select f.nama_file from public.penampung_pengajuan_file f
                         where f.pengajuan_id=staged.id and f.kategori='FLOWCHART') as flowchart_file_name,
                        (select f.id from public.penampung_pengajuan_file f
                         where f.pengajuan_id=staged.id and f.kategori='DATA_PENDUKUNG') as data_file_id,
                        (select f.nama_file from public.penampung_pengajuan_file f
                         where f.pengajuan_id=staged.id and f.kategori='DATA_PENDUKUNG') as data_file_name
                 from public.penampung_pengajuan staged
                 where status_review <> 'DRAFT'
             ) p
             order by (status_review <> 'PENDING'), prioritas_user nulls last, no desc"""
    try:
        data = conn.selectData(sql, {})
        conn.close()
        return data
    except Exception as e:
        Log.error(message="Error Data Review Pengajuan : " + str(e))
        return {'status': False, 'message': 'Failed to retrieve data'}


def getDataMaster_model():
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
            sr_tahun AS tahun,
            prioritas_user AS prioritas,
            to_char(jadwal_develove, 'YYYY-MM') AS jadwal_mulai,
            to_char(jadwal_develove2, 'YYYY-MM') AS jadwal_selesai
        FROM fis_workplan_dtl
        ORDER BY no
    """
    try:
        return conn.selectData(sql, {})
    except Exception as e:
        Log.error(message=f"Error Data Master : {e}")
        return {"status": False, "message": "Failed to retrieve data"}
    finally:
        conn.close()


def getProgressBulanan_model():
    # Catatan progress per bulan: progress_01 (Januari) sampai progress_12 (Desember)
    conn = DatabasePG(globalVar.DB_APL)
    sql = "select no, " + ", ".join(PROGRESS_COLS) + " from public.fis_workplan_dtl"
    try:
        return conn.selectData(sql, {})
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


def getDashboardSummary_model():
    conn = DatabasePG(globalVar.DB_APL)
    kap = ", ".join(f"kap_{i}" for i in range(1, 13))
    # fis_workplan_dtl hanya berisi pengajuan yang sudah APPROVE (data lama status_review NULL ikut dianggap disetujui);
    # REVISI/HOLD/REJECT/PENDING masih tinggal di penampung_pengajuan sampai disinkron
    sql = f"""
        SELECT CASE WHEN status_review IN ('REVISI', 'HOLD', 'REJECT') THEN status_review ELSE 'APPROVE' END,
               no_sr, deskripsi, kategori, nama_aplikasi, kategori_grup, pic_fis, jenis_project, dept_pengaju,
               sr_tahun::text,
               to_char(jadwal_develove, 'YYYY-MM-DD'), to_char(jadwal_develove2, 'YYYY-MM-DD'),
               kapasitas_modul, {kap},
               form_fmb, prosedur, p_package, uat, p_to, production, dummy, user_manual,
               catatan_review
        FROM public.fis_workplan_dtl
        UNION ALL
        SELECT status_review, no_sr, deskripsi, kategori, nama_aplikasi, kategori_grup, pic_fis, jenis_project, dept_pengaju,
               extract(year FROM coalesce(tgl_kirim, tgl_input))::int::text,
               NULL, NULL,
               kapasitas_modul, {", ".join(["NULL"] * 12)},
               {", ".join(["NULL"] * 8)},
               catatan_review
        FROM public.penampung_pengajuan
        WHERE status_sinkronisasi = 'BELUM'
          AND status_review IN ('PENDING', 'REVISI', 'HOLD', 'REJECT')
    """
    try:
        return conn.selectData(sql, {})
    except Exception as e:
        Log.error(message=f"Error Dashboard Summary : {e}")
        return {"status": False, "message": "Failed to retrieve data"}
    finally:
        conn.close()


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


def SimpanReview_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    try:
        sql = """UPDATE public.penampung_pengajuan
                 SET status_review=%(status)s, catatan_review=%(catatan)s, kategori=%(jenis)s,
                     kategori_grup=%(grup)s, pic_fis=%(pic)s, pic_it=%(picIt)s,
                     programmer=%(programmer)s, kapasitas_modul=%(kapasitas)s,
                     jenis_project=CASE
                         WHEN %(status)s='APPROVE' AND tahun_dev IS NOT NULL
                           AND substring(no_faktur from '([0-9]{4})$') IS NOT NULL
                         THEN CASE
                             WHEN tahun_dev > substring(no_faktur from '([0-9]{4})$')::integer
                             THEN 'Planned' ELSE 'Unplanned'
                         END
                         ELSE %(jenisProject)s
                     END,
                     nama_aplikasi=%(namaAplikasi)s,
                     deskripsi=CASE WHEN %(ubahTeks)s THEN %(namaSystem)s ELSE deskripsi END,
                     keterangan=CASE WHEN %(ubahTeks)s THEN %(deskripsi)s ELSE keterangan END,
                     u_review=%(nikUser)s, tgl_review=now(),
                     tgl_update=now(), u_update=%(nikUser)s
                 WHERE id=%(no)s AND status_sinkronisasi='BELUM'
                   AND status_review <> 'DRAFT'
                 RETURNING id, no_faktur, deskripsi, keterangan, prioritas_user,
                           nama_pengusul, nik_pengusul, dept_pengaju, cost_centre,
                           kategori, kategori_grup, pic_fis, no_sr, jenis_project,
                           pic_it, programmer, kapasitas_modul, catatan_review,
                           u_review, to_char(tgl_review, 'DD Mon YYYY HH24:MI'),
                           tgl_input, nama_aplikasi, tahun_dev"""
        upd = conn.selectData(sql, param)
        if not upd.get('status'):
            conn.close()
            return {'status': 'error', 'message': 'Simpan Gagal!', 'title': 'Gagal'}
        if not upd.get('data'):
            conn.close()
            return {
                'status': 'error',
                'message': 'Pengajuan tidak ditemukan atau sudah diproses.',
                'title': 'Gagal',
            }

        row = upd['data'][0]
        main_no = None
        if param['status'] == 'APPROVE':
            insert_main = conn.selectData(
                """INSERT INTO public.fis_workplan_dtl
                   (deskripsi, keterangan, prioritas_user, nama_pengusul, nik_pengusul,
                    dept_pengaju, cost_centre, no_faktur, status_review, catatan_review,
                    kategori, kategori_grup, pic_fis, no_sr, jenis_project, tahun_dev, pic_it,
                    programmer, kapasitas_modul, u_review, tgl_review, tgl_input,
                    nama_aplikasi, nm_file_upload)
                   VALUES
                   (%(deskripsi)s, %(keterangan)s, %(prioritas)s, %(nama)s, %(nik)s,
                    %(dept)s, %(costCenter)s, %(noFaktur)s, 'APPROVE', %(catatan)s,
                    %(jenis)s, %(grup)s, %(pic)s, %(noSr)s, %(jenisProject)s, %(tahunDev)s,
                    %(picIt)s, %(programmer)s, %(kapasitas)s, %(uReview)s,
                    now(), %(tglInput)s, %(namaAplikasi)s,
                    (SELECT string_agg(nama_file, '; ' ORDER BY kategori)
                     FROM public.penampung_pengajuan_file
                     WHERE pengajuan_id=%(stageNo)s))
                   RETURNING no""",
                {
                    'deskripsi': row[2],
                    'keterangan': row[3],
                    'prioritas': row[4],
                    'nama': row[5],
                    'nik': row[6],
                    'dept': row[7],
                    'costCenter': row[8],
                    'jenis': row[9],
                    'grup': row[10],
                    'pic': row[11],
                    'noSr': row[12],
                    'jenisProject': row[13],
                    'tahunDev': row[22],
                    'picIt': row[14],
                    'programmer': row[15],
                    'kapasitas': row[16],
                    'catatan': row[17],
                    'uReview': row[18],
                    'tglInput': row[20],
                    'namaAplikasi': row[21],
                    'noFaktur': row[1],
                    'stageNo': row[0],
                },
            )
            if not insert_main.get('status') or not insert_main.get('data'):
                conn.close()
                return {
                    'status': 'error',
                    'message': 'Data gagal dipindahkan ke Workplan.',
                    'title': 'Gagal',
                }
            main_no = insert_main['data'][0][0]

            copied_files = conn.executeDataNoCommit(
                """INSERT INTO public.file_workplan
                   (pengajuan_id, nama_file, kategori, isi, ukuran, uploaded_by, uploaded_at)
                   SELECT %(mainNo)s, nama_file, kategori, isi, ukuran, uploaded_by, uploaded_at
                   FROM public.penampung_pengajuan_file
                   WHERE pengajuan_id=%(stageNo)s""",
                {'mainNo': main_no, 'stageNo': row[0]},
            )
            if not copied_files.get('status'):
                conn.close()
                return {
                    'status': 'error',
                    'message': 'File pengajuan gagal dipindahkan ke Workplan.',
                    'title': 'Gagal',
                }

            marked = conn.executeDataNoCommit(
                """UPDATE public.penampung_pengajuan
                   SET status_sinkronisasi='TERKIRIM', fis_workplan_no=%(mainNo)s,
                       tgl_update=now(), u_update=%(nikUser)s
                   WHERE id=%(stageNo)s AND status_sinkronisasi='BELUM'""",
                {'mainNo': main_no, 'stageNo': row[0], 'nikUser': param['nikUser']},
            )
            if not marked.get('status') or int(marked.get('rowcount') or 0) != 1:
                conn.close()
                return {
                    'status': 'error',
                    'message': 'Status pemindahan pengajuan gagal diperbarui.',
                    'title': 'Gagal',
                }

        committed = conn.forCommit()
        if not committed.get('status'):
            conn.close()
            return {'status': 'error', 'message': 'Perubahan review gagal disimpan.', 'title': 'Gagal'}
        conn.close()
        return {'status': 'success', 'message': 'Keputusan review berhasil disimpan!',
                'title': 'Berhasil', 'tglReview': row[19], 'workplanNo': main_no,
                'jenisProject': row[13]}
    except Exception as e:
        Log.error(message="Simpan Review Pengajuan: " + str(e))
        return {'status': 'error', 'message': f'Terjadi kesalahan: {str(e)}', 'title': 'Gagal'}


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
                             AND lower(btrim(ra.role_name)) IN ('admin', 'administrator')
                       )
                       -- Admin: hanya boleh dihapus jika masih ada akun Admin lain
                       OR EXISTS (
                           SELECT 1 FROM public.fis_ms_user ou
                           JOIN public.fis_ms_role_apl ra2
                             ON ra2.role_id=ou.role_id AND ra2.kd_apl=ou.kd_apl
                           WHERE ou.kd_apl='D_FIS' AND ou.nik <> mu.nik
                             AND lower(btrim(ra2.role_name)) IN ('admin', 'administrator')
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
                         (select k.cost_center from karyawan_all k where k.nik = mu.nik limit 1)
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