from datetime import datetime
from common.satconnectserver2 import DatabasePG
import globalVar
from common.satconnectserver2.satlog import Logger
from .local_uploads import delete_uploaded_file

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


def _get_archived_upload_paths(conn, file_paths):
    archived_paths = set()
    for file_path in set(file_paths):
        result = conn.selectData(
            """select file_path from public.file_workplan
               where file_path=%(filePath)s limit 1""",
            {'filePath': file_path},
        )
        if not result.get('status'):
            Log.error("Gagal memeriksa referensi file workplan: " + str(result.get('msg')))
            return None
        if result.get('data'):
            archived_paths.add(file_path)
    return archived_paths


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
                 where (%(costCenter)s::text is null
                        or upper(btrim(p.cost_centre))=upper(btrim(%(costCenter)s)))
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
        sql = """select nama_file, isi, file_path
                 from public.penampung_pengajuan_file
                 where id=%(id)s and (%(nik)s::text is null or uploaded_by=%(nik)s)"""
        data = conn.selectData(sql, param)
        conn.close()
        return data
    except Exception as e:
        Log.error(message="getWorkplanFile_model: " + str(e))
        return {'status': False, 'message': 'Failed to retrieve file'}


def simpanDraftPengajuan_model(param):
    # Jam server aplikasi (WIB): jam server database tidak akurat
    param = dict(param, waktu=datetime.now())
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
                         tgl_input=coalesce(tgl_input, %(waktu)s), tgl_update=%(waktu)s, u_update=%(nik)s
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
                            'DRAFT', %(waktu)s, %(waktu)s, %(nik)s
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

        replaced_paths = []
        for category, uploaded_file in (param.get('files') or {}).items():
            previous = conn.selectData(
                """select file_path from public.penampung_pengajuan_file
                   where pengajuan_id=%(pengajuanId)s and kategori=%(kategori)s""",
                {'pengajuanId': pengajuan_id, 'kategori': category},
            )
            if not previous.get('status'):
                conn.close()
                return {'status': 'error', 'message': 'File gagal disimpan ke database.', 'title': 'Gagal'}
            replaced_paths.extend(row[0] for row in previous['data'] if row[0])

            file_param = {
                'pengajuanId': pengajuan_id,
                'kategori': category,
                'namaFile': uploaded_file['nama'],
                'isi': None,
                'filePath': uploaded_file['path'],
                'ukuran': uploaded_file['ukuran'],
                'uploadedBy': param['nik'],
                'waktu': param['waktu'],
            }
            saved_file = conn.executeDataNoCommit(
                """insert into public.penampung_pengajuan_file
                   (pengajuan_id, nama_file, kategori, isi, file_path, ukuran, uploaded_by, uploaded_at)
                   values (%(pengajuanId)s, %(namaFile)s, %(kategori)s, %(isi)s, %(filePath)s,
                           %(ukuran)s, %(uploadedBy)s, %(waktu)s)
                   on conflict (pengajuan_id, kategori)
                   do update set nama_file=excluded.nama_file, isi=excluded.isi,
                                 file_path=excluded.file_path,
                                 ukuran=excluded.ukuran, uploaded_by=excluded.uploaded_by,
                                 uploaded_at=%(waktu)s""",
                file_param,
            )
            if not saved_file.get('status'):
                conn.close()
                return {'status': 'error', 'message': 'File gagal disimpan ke database.', 'title': 'Gagal'}

        archived_paths = _get_archived_upload_paths(conn, replaced_paths)
        if archived_paths is None:
            conn.close()
            return {'status': 'error', 'message': 'File gagal disimpan ke database.', 'title': 'Gagal'}

        committed = conn.forCommit()
        if not committed.get('status'):
            conn.close()
            return {'status': 'error', 'message': 'Draft gagal disimpan ke database.', 'title': 'Gagal'}
        conn.close()

        cleanup_failed = False
        for path in replaced_paths:
            if path in archived_paths:
                continue
            try:
                delete_uploaded_file(path)
            except (OSError, ValueError) as e:
                cleanup_failed = True
                Log.error("Gagal menghapus file upload lama {}: {}".format(path, e))

        if is_revisi:
            message = 'Perubahan revisi disimpan. Klik Kirim Revisi jika sudah lengkap.'
        else:
            message = 'Draft berhasil disimpan.'
        if cleanup_failed:
            message += ' File lokal lama gagal dibersihkan.'
        return {
            'status': 'success',
            'message': message,
            'title': 'Berhasil',
            'revisi': is_revisi,
            'no': int(pengajuan_id),
            'noFaktur': no_faktur,
        }
    except Exception as e:
        Log.error(message="simpanDraftPengajuan_model: " + str(e))
        return {'status': 'error', 'message': f'Terjadi kesalahan: {str(e)}', 'title': 'Gagal'}


def kirimDraftPengajuan_model(param):
    # Jam server aplikasi (WIB): jam server database tidak akurat
    param = dict(param, waktu=datetime.now())
    conn = DatabasePG(globalVar.DB_APL)
    try:
        sql = """update public.penampung_pengajuan
                 set status_review='PENDING', tgl_kirim=%(waktu)s,
                     tgl_update=%(waktu)s, u_update=%(nik)s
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
        files = conn.selectData(
            """select f.file_path
               from public.penampung_pengajuan_file f
               join public.penampung_pengajuan p on p.id=f.pengajuan_id
               where p.id=%(no)s and p.nik_pengusul=%(nik)s
                 and p.status_review='DRAFT' and p.status_sinkronisasi='BELUM'""",
            param,
        )
        if not files.get('status'):
            conn.close()
            return {'status': 'error', 'message': 'Draft gagal dihapus.', 'title': 'Gagal'}

        file_paths = [row[0] for row in files['data'] if row[0]]
        archived_paths = _get_archived_upload_paths(conn, file_paths)
        if archived_paths is None:
            conn.close()
            return {'status': 'error', 'message': 'Draft gagal dihapus.', 'title': 'Gagal'}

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

        cleanup_failed = False
        for row in files['data']:
            if not row[0] or row[0] in archived_paths:
                continue
            try:
                delete_uploaded_file(row[0])
            except (OSError, ValueError) as e:
                cleanup_failed = True
                Log.error("Gagal menghapus file lokal {}: {}".format(row[0], e))
        return {
            'status': 'success',
            'message': (
                'Draft berhasil dihapus, tetapi file lokal gagal dibersihkan.'
                if cleanup_failed else 'Draft berhasil dihapus.'
            ),
            'title': 'Berhasil',
        }
    except Exception as e:
        Log.error(message="hapusDraftPengajuan_model: " + str(e))
        return {'status': 'error', 'message': f'Terjadi kesalahan: {str(e)}', 'title': 'Gagal'}
