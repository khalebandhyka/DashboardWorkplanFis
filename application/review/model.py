from datetime import datetime
from common.satconnectserver2 import DatabasePG
import globalVar
from common.satconnectserver2.satlog import Logger

Log = Logger()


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


def getReviewPengajuanFile_model(param):
    conn = DatabasePG(globalVar.DB_APL)
    try:
        sql = """select f.nama_file, f.isi, f.file_path
                 from public.penampung_pengajuan_file f
                 join public.penampung_pengajuan p on p.id=f.pengajuan_id
                 where f.id=%(id)s and p.status_review <> 'DRAFT'"""
        data = conn.selectData(sql, param)
        conn.close()
        return data
    except Exception as e:
        Log.error(message="getReviewPengajuanFile_model: " + str(e))
        return {'status': False, 'message': 'Failed to retrieve review file'}


def SimpanReview_model(param):
    # Jam server aplikasi (WIB): jam server database tidak akurat
    param = dict(param, waktu=datetime.now())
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
                     u_review=%(nikUser)s, tgl_review=%(waktu)s,
                     tgl_update=%(waktu)s, u_update=%(nikUser)s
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
                    %(waktu)s, %(tglInput)s, %(namaAplikasi)s,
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
                    'waktu': param['waktu'],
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
                   (pengajuan_id, nama_file, kategori, isi, file_path, ukuran, uploaded_by, uploaded_at)
                   SELECT %(mainNo)s, nama_file, kategori, isi, file_path, ukuran, uploaded_by, uploaded_at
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
                       tgl_update=%(waktu)s, u_update=%(nikUser)s
                   WHERE id=%(stageNo)s AND status_sinkronisasi='BELUM'""",
                {'mainNo': main_no, 'stageNo': row[0], 'nikUser': param['nikUser'], 'waktu': param['waktu']},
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
