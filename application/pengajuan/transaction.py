from datetime import datetime
from common.satconnectserver2.satlog import Logger
from .model import cekPrioritasPengajuan_model, getDraftFiles_model, getDraftPengajuan_model, getMonitoringPengajuan_model, getWorkplanFile_model, hapusDraftPengajuan_model, kirimDraftPengajuan_model, simpanDraftPengajuan_model
from common.helpers import MAX_PRIORITY, countWords
from application.auth.transaction import getPengusulProfile

Log = Logger()


def getDraftPengajuan(nik, revisi=False):
    # revisi=True ikut mengambil pengajuan berstatus REVISI (dipakai saat kirim ulang)
    data = getDraftPengajuan_model({'nik': nik, 'revisi': revisi})
    if not data.get('status'):
        Log.error("getDraftPengajuan: " + str(data.get('msg') or data.get('message')))
        return []
    keys = ('no', 'noFaktur', 'namaSystem', 'namaPengusul', 'costCenter', 'prioritas',
            'tglInput', 'nikPengusul', 'departemen', 'deskripsi', 'legacyDokumen', 'yearDev')
    hasil = []
    for row in data['data']:
        item = dict(zip(keys, row))
        item['no'] = int(item['no'])
        item['prioritas'] = int(item['prioritas']) if item['prioritas'] is not None else None
        item['tglInput'] = str(item['tglInput']) if item['tglInput'] else ''
        item['flowchartName'] = ''
        item['dataExcelName'] = ''
        item['dokumen'] = ''
        hasil.append(item)

    files = getDraftFiles_model({'nik': nik, 'revisi': revisi})
    if not files.get('status'):
        Log.error("getDraftPengajuan files: " + str(files.get('msg') or files.get('message')))
        return []
    drafts_by_id = {item['no']: item for item in hasil}
    for file_id, pengajuan_id, kategori, nama_file in files['data']:
        item = drafts_by_id.get(int(pengajuan_id))
        if not item:
            continue
        if kategori == 'FLOWCHART':
            item['flowchartName'] = nama_file
            item['flowchartFileId'] = int(file_id)
        elif kategori == 'DATA_PENDUKUNG':
            item['dataExcelName'] = nama_file
            item['dataExcelFileId'] = int(file_id)
    for item in hasil:
        item['dokumen'] = '; '.join(
            name for name in (item['flowchartName'], item['dataExcelName']) if name
        )
    return hasil


def getMonitoringPengajuan(costCenter):
    costCenter = (costCenter or '').strip()
    if not costCenter:
        return []

    data = getMonitoringPengajuan_model({'costCenter': costCenter})
    if not data.get('status'):
        Log.error("getMonitoringPengajuan: " + str(data.get('msg') or data.get('message')))
        return []

    keys = (
        'no', 'noFaktur', 'namaSystem', 'deskripsi', 'namaPengusul', 'statusReview',
        'catatanReview', 'prioritas', 'legacyDokumen',
        'flowchartFileId', 'flowchartName', 'dataExcelFileId', 'dataExcelName',
        'yearDev', 'tglReview',
    )
    status_map = {
        'APPROVE': 'APPROVED',
        'REVISI': 'REVISI',
        'HOLD': 'HOLD',
        'REJECT': 'REJECTED',
    }
    hasil = []
    for row in data['data']:
        item = dict(zip(keys, row))
        item['no'] = int(item['no'])
        item['prioritas'] = int(item['prioritas']) if item['prioritas'] is not None else None
        item['status'] = status_map.get(
            (item['statusReview'] or '').strip().upper(),
            'PENDING',
        )
        item['flowchartFileId'] = (
            int(item['flowchartFileId']) if item['flowchartFileId'] is not None else None
        )
        item['dataExcelFileId'] = (
            int(item['dataExcelFileId']) if item['dataExcelFileId'] is not None else None
        )
        item['flowchartName'] = item['flowchartName'] or ''
        item['dataExcelName'] = item['dataExcelName'] or ''
        item['tglReview'] = str(item['tglReview']) if item['tglReview'] else ''
        item['dokumen'] = '; '.join(
            name for name in (item['flowchartName'], item['dataExcelName']) if name
        )
        hasil.append(item)
    return hasil


def getWorkplanFile(file_id, nik):
    try:
        file_id = int(file_id)
    except (TypeError, ValueError):
        return {'status': 'not_found'}

    data = getWorkplanFile_model({'id': file_id, 'nik': nik})
    if not data.get('status'):
        Log.error("getWorkplanFile: " + str(data.get('msg') or data.get('message')))
        return {'status': 'error', 'message': 'Gagal mengambil file dari database.'}
    if not data.get('data'):
        return {'status': 'not_found'}
    return {
        'status': 'success',
        'nama': data['data'][0][0],
        'isi': data['data'][0][1],
    }


def cekPrioritasPengajuan(prioritas, no, nik):
    if isinstance(prioritas, bool) or (
        isinstance(prioritas, float) and not prioritas.is_integer()
    ):
        return {'status': 'error', 'message': 'Prioritas harus berupa bilangan bulat positif.'}
    try:
        prioritas = int(prioritas)
    except (TypeError, ValueError):
        return {'status': 'error', 'message': 'Prioritas harus berupa bilangan bulat positif.'}
    if prioritas < 1 or prioritas > MAX_PRIORITY:
        return {'status': 'error', 'message': 'Prioritas harus berupa bilangan bulat positif.'}

    try:
        no = int(no) if no not in (None, '') else None
    except (TypeError, ValueError):
        return {'status': 'error', 'message': 'Draft tidak valid.'}

    profile = getPengusulProfile(nik)
    if not profile.get('status'):
        return {'status': 'error', 'message': 'Data Cost Center tidak ditemukan.'}
    cost_center = (profile.get('costCenter') or '').strip()
    if not cost_center:
        return {'status': 'error', 'message': 'Cost Center belum tersedia pada data karyawan.'}

    data = cekPrioritasPengajuan_model({
        'costCenter': cost_center,
        'prioritas': prioritas,
        'no': no,
        'nik': nik,
    })
    if not data.get('status') or not data.get('data'):
        Log.error("cekPrioritasPengajuan: " + str(data.get('msg') or data.get('message')))
        return {'status': 'error', 'message': 'Gagal memeriksa prioritas.'}

    available = not data['data'][0][0]
    return {
        'status': 'success',
        'available': available,
        'message': (
            'Prioritas tersedia untuk Cost Center {}.'.format(cost_center)
            if available else
            'Prioritas {} sudah digunakan pada Cost Center {}.'.format(prioritas, cost_center)
        ),
    }


def simpanDraftPengajuan(form, nik):
    namaSystem = (form.get('namaSystem') or '').strip()
    deskripsi = (form.get('deskripsi') or '').strip()
    nama = (form.get('nama') or '').strip()
    prioritas = form.get('prioritas')
    year_dev_raw = str(form.get('tahunDev') or '').strip()
    costCenter = (form.get('costCenter') or '').strip()
    departemen = (form.get('departemen') or '').strip()
    files = form.get('files') or {}
    no = form.get('no')

    if len(nama) == 0:
        return {'status': 'error', 'message': 'Nama pengusul tidak tersedia.', 'title': 'Gagal'}
    if not namaSystem:
        return {'status': 'error', 'message': 'Nama Pengajuan wajib diisi.', 'title': 'Gagal'}
    if countWords(namaSystem) > 75:
        return {'status': 'error', 'message': 'Nama Pengajuan maksimal 75 kata.', 'title': 'Gagal'}
    if countWords(deskripsi) > 255:
        return {'status': 'error', 'message': 'Deskripsi maksimal 255 kata.', 'title': 'Gagal'}
    if year_dev_raw and year_dev_raw not in ('2026', '2027', '2028', '2029'):
        return {'status': 'error', 'message': 'Tahun SR harus dipilih antara 2026 dan 2029.', 'title': 'Gagal'}
    year_dev = int(year_dev_raw) if year_dev_raw else None
    if isinstance(prioritas, bool) or (
        isinstance(prioritas, float) and not prioritas.is_integer()
    ):
        return {
            'status': 'error',
            'message': 'Prioritas harus berupa bilangan bulat positif.',
            'title': 'Gagal',
        }
    try:
        prioritas = int(prioritas) if prioritas not in (None, '') else None
    except (TypeError, ValueError):
        return {
            'status': 'error',
            'message': 'Prioritas harus berupa bilangan bulat positif.',
            'title': 'Gagal',
        }
    if prioritas is not None and (prioritas < 1 or prioritas > MAX_PRIORITY):
        return {
            'status': 'error',
            'message': 'Prioritas harus berupa bilangan bulat positif.',
            'title': 'Gagal',
        }

    try:
        no = int(no) if no not in (None, '') else None
    except (TypeError, ValueError):
        no = None

    profile = getPengusulProfile(nik)
    if not profile.get('status'):
        return {'status': 'error', 'message': 'Data pengusul tidak ditemukan.', 'title': 'Gagal'}
    costCenter = (profile.get('costCenter') or '').strip()
    departemen = (profile.get('jabatan') or '').strip()
    if not costCenter:
        return {'status': 'error', 'message': 'Cost Center belum tersedia pada data karyawan.', 'title': 'Gagal'}

    return simpanDraftPengajuan_model({
        'no': no, 'namaSystem': namaSystem, 'deskripsi': deskripsi or None, 'prioritas': prioritas,
        'nama': nama, 'nik': nik, 'dept': departemen or None,
        'costCenter': costCenter or None, 'files': files,
        'tahunDev': year_dev,
        'tahunFaktur': datetime.now().year,
    })


def kirimDraftPengajuan(no, nik):
    try:
        no = int(no)
    except (TypeError, ValueError):
        return {'status': 'error', 'message': 'ID draft tidak valid.', 'title': 'Gagal'}
    draft = next((item for item in getDraftPengajuan(nik, revisi=True) if item['no'] == no), None)
    if not draft:
        return {'status': 'error', 'message': 'Draft tidak ditemukan.', 'title': 'Gagal'}
    if draft.get('prioritas') is not None and draft['prioritas'] > 0:
        priority_check = cekPrioritasPengajuan(draft.get('prioritas'), no, nik)
        if priority_check.get('status') != 'success':
            return {'status': 'error', 'message': priority_check['message'], 'title': 'Gagal'}
        if not priority_check['available']:
            return {
                'status': 'error',
                'message': priority_check['message'],
                'title': 'Prioritas sudah digunakan',
            }
    missing = []
    if not draft.get('namaSystem'):
        missing.append('Nama sistem')
    if not draft.get('deskripsi'):
        missing.append('Deskripsi')
    if draft.get('prioritas') is None or draft['prioritas'] < 1:
        missing.append('Prioritas berupa bilangan bulat positif')
    if draft.get('yearDev') is None:
        missing.append('Tahun SR')
    if not draft.get('flowchartName'):
        missing.append('Flowchart')
    if not draft.get('dataExcelName'):
        missing.append('Data Pendukung')
    if missing:
        return {
            'status': 'error',
            'message': 'Draft belum lengkap: ' + ', '.join(missing) + '.',
            'title': 'Belum siap dikirim',
        }
    return kirimDraftPengajuan_model({'no': no, 'nik': nik})


def hapusDraftPengajuan(no, nik):
    try:
        no = int(no)
    except (TypeError, ValueError):
        return {'status': 'error', 'message': 'ID draft tidak valid.', 'title': 'Gagal'}
    return hapusDraftPengajuan_model({'no': no, 'nik': nik})
