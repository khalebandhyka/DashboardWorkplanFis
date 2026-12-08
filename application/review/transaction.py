from common.satconnectserver2.satlog import Logger
from .model import SimpanReview_model, getReviewPengajuanFile_model, getReviewPengajuan_model
from common.helpers import countWords
from application.master_kategori.transaction import getJenisAplikasi, getMasterKategori, getPicFis
from application.pengajuan.local_uploads import resolve_uploaded_file

Log = Logger()


STATUS_REVIEW = ('APPROVE', 'REVISI', 'HOLD', 'REJECT')


def getReviewPengajuan():
    data = getReviewPengajuan_model()
    if not data.get('status'):
        Log.error("getReviewPengajuan: " + str(data.get('msg') or data.get('message')))
        return []
    keys = ('no', 'noFaktur', 'deskripsi', 'nikPengusul', 'namaPengusul', 'dept', 'costCenter',
            'jenisAplikasi', 'kategoriGrup', 'prioritas', 'status', 'catatan',
            'pic', 'jenisProject', 'keterangan', 'uReview', 'tglReview', 'picIt', 'programmer',
            'kapasitas', 'statusSinkronisasi', 'namaAplikasi', 'yearDev',
            'flowchartFileId', 'flowchartName', 'dataExcelFileId', 'dataExcelName')
    hasil = []
    for row in data['data']:
        x = dict(zip(keys, row))
        x['no'] = int(x['no'])
        if x['kapasitas'] is not None:  # numeric -> angka JSON; 1.0 tampil sebagai 1
            k = float(x['kapasitas'])
            x['kapasitas'] = int(k) if k.is_integer() else k
        x['status'] = x['status'] or 'PENDING'
        x['isTransferred'] = x['statusSinkronisasi'] == 'TERKIRIM'
        for key in ('flowchartFileId', 'dataExcelFileId'):
            x[key] = int(x[key]) if x[key] is not None else None
        x['flowchartName'] = x['flowchartName'] or ''
        x['dataExcelName'] = x['dataExcelName'] or ''
        hasil.append(x)
    return hasil


def getReviewPengajuanFile(file_id):
    try:
        file_id = int(file_id)
    except (TypeError, ValueError):
        return {'status': 'not_found'}

    data = getReviewPengajuanFile_model({'id': file_id})
    if not data.get('status'):
        Log.error("getReviewPengajuanFile: " + str(data.get('msg') or data.get('message')))
        return {'status': 'error', 'message': 'Gagal mengambil dokumen pengajuan.'}
    if not data.get('data'):
        return {'status': 'not_found'}

    nama, isi, file_path = data['data'][0]
    if file_path:
        try:
            path = resolve_uploaded_file(file_path)
        except (OSError, ValueError) as e:
            Log.error("getReviewPengajuanFile: Path file lokal tidak valid: " + str(e))
            return {'status': 'error', 'message': 'Path file lokal tidak valid.'}
        if path is None:
            return {'status': 'not_found'}
        return {'status': 'success', 'nama': nama, 'path': path}
    if isi is None:
        return {'status': 'error', 'message': 'Konten file tidak tersedia.'}
    return {
        'status': 'success',
        'nama': nama,
        'isi': isi,
    }


def SimpanReview(form, idUser):
    try:
        no = int(form.get('no', ''))
    except (TypeError, ValueError):
        return {'status': 'error', 'message': 'ID pengajuan tidak valid.', 'title': 'Gagal'}

    status  = (form.get('status') or '').strip()
    catatan = (form.get('catatan') or '').strip()
    jenis   = (form.get('jenisAplikasi') or '').strip()
    grup    = (form.get('kategoriGrup') or '').strip()
    pic     = (form.get('pic') or '').strip()
    pic_it     = (form.get('picIt') or '').strip()
    programmer = (form.get('programmer') or '').strip()
    kapasitas_raw = str(form.get('kapasitas') if form.get('kapasitas') is not None else '').strip()
    jenis_project = (form.get('jenisProject') or '').strip()
    nama_aplikasi = (form.get('namaAplikasi') or '').strip()
    # Nama sistem & deskripsi pengajuan hanya dikirim kalau reviewer membuka mode ubah
    ubah_teks = 'namaSystem' in form
    nama_system = (form.get('namaSystem') or '').strip()
    deskripsi = (form.get('deskripsi') or '').strip()
    master = getMasterKategori()

    errors = []
    # Catatan selalu opsional. Approve: semua field klasifikasi wajib. Hold/Tolak: field klasifikasi boleh kosong, tapi kalau diisi tetap harus valid.
    approve = status == 'APPROVE'
    kapasitas = None
    if kapasitas_raw:
        try:
            kapasitas = float(kapasitas_raw)
        except ValueError:
            kapasitas = -1
        if not (0 < kapasitas <= 9999):
            errors.append('Kapasitas modul harus angka lebih dari 0.')
    elif approve:
        errors.append('Kapasitas modul wajib diisi.')
    if (approve or jenis_project) and jenis_project not in ('Planned', 'Unplanned'):
        errors.append('Jenis project wajib dipilih (Planned atau Unplanned).')
    if status not in STATUS_REVIEW:
        errors.append('Status keputusan wajib dipilih.')
    if (approve or grup) and grup not in [g['nama'] for g in master['grup']]:
        errors.append('Kategori wajib dipilih.')
    if (approve or nama_aplikasi) and nama_aplikasi not in [a['nama'] for a in master['aplikasi']]:
        errors.append('Nama aplikasi wajib dipilih.')
    if (approve or jenis) and jenis not in getJenisAplikasi():
        errors.append('Jenis aplikasi tidak valid.')
    if (approve or pic) and pic not in [p['nama'] for p in getPicFis()]:
        errors.append('PIC FIS tidak valid.')
    if ubah_teks and not nama_system:
        errors.append('Nama Pengajuan wajib diisi.')
    if countWords(nama_system) > 75:
        errors.append('Nama Pengajuan maksimal 75 kata.')
    if countWords(deskripsi) > 255:
        errors.append('Deskripsi maksimal 255 kata.')
    if status == 'REVISI' and not catatan:
        errors.append('Catatan wajib diisi untuk Revisi agar pengusul tahu apa yang harus diperbaiki.')
    if len(catatan) > 2000:
        errors.append('Catatan maksimal 2000 karakter.')
    if len(pic_it) > 50 or len(programmer) > 50:
        errors.append('PIC IT dan Programmer maksimal 50 karakter.')
    if errors:
        return {'status': 'error', 'message': ' '.join(errors), 'title': 'Data belum lengkap'}

    return SimpanReview_model({
        'no': no, 'status': status, 'catatan': catatan or None,
        'jenis': jenis or None, 'grup': grup or None, 'pic': pic or None, 'nikUser': idUser,
        'picIt': pic_it or None, 'programmer': programmer or None,
        'kapasitas': kapasitas, 'jenisProject': jenis_project or None, 'namaAplikasi': nama_aplikasi or None,
        'ubahTeks': ubah_teks, 'namaSystem': nama_system, 'deskripsi': deskripsi or None,
    })
