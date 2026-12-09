import io
import mimetypes
from flask import abort, render_template, request, Blueprint, session, jsonify, send_file
from werkzeug.utils import secure_filename
from common.decorators import login_required
from . import transaction
from application.auth import transaction as auth_trx

pengajuan_bp = Blueprint("pengajuan", __name__)


@pengajuan_bp.route('/pengajuan-system/')
@login_required
def pengajuanSystem():
    nik = session['nik_portal']
    profile = auth_trx.getPengusulProfile(nik)
    context = {
        'nikPengusul': nik,
        'namaPengusul': profile.get('nama') or session.get('nama') or '',
        'costCenter': profile.get('costCenter') or '',
        'departemen': profile.get('jabatan') or '',
        'listDraft': transaction.getDraftPengajuan(nik),
        'listMonitoring': transaction.getMonitoringPengajuan(
            None if auth_trx.isAdminUser(nik) else profile.get('costCenter') or ''),
    }
    return render_template('pengajuan-system.html', **context)


@pengajuan_bp.route('/pengajuan-system/draft/simpan/', methods=['POST'])
@login_required
def simpanDraftPengajuan():
    nik = session['nik_portal']
    if request.content_type and request.content_type.startswith('multipart/form-data'):
        form = request.form.to_dict(flat=True)
        file_fields = {
            'flowchart': ('FLOWCHART', {'pdf', 'png', 'jpg', 'jpeg'}),
            'data_excel': ('DATA_PENDUKUNG', {'xls', 'xlsx', 'csv'}),
        }
        form['files'] = {}
        for field_name, (category, allowed_extensions) in file_fields.items():
            uploaded = request.files.get(field_name)
            if uploaded and uploaded.filename:
                original_name = secure_filename(uploaded.filename)
                if not original_name:
                    return jsonify({
                        'status': 'error',
                        'message': 'Nama file tidak valid.',
                        'title': 'Gagal',
                    }), 400
                extension = original_name.rsplit('.', 1)[-1].lower() if '.' in original_name else ''
                if extension not in allowed_extensions:
                    return jsonify({
                        'status': 'error',
                        'message': 'Format file {} tidak didukung.'.format(original_name),
                        'title': 'Format file tidak valid',
                    }), 400
                if len(original_name) > 255:
                    return jsonify({
                        'status': 'error',
                        'message': 'Nama file maksimal 255 karakter.',
                        'title': 'Gagal',
                    }), 400
                contents = uploaded.read()
                form['files'][category] = {
                    'nama': original_name,
                    'isi': contents,
                    'ukuran': len(contents),
                }
    else:
        form = request.get_json(silent=True) or {}

    result = transaction.simpanDraftPengajuan(form, nik)
    return jsonify(result), (200 if result['status'] == 'success' else 400)


@pengajuan_bp.route('/pengajuan-system/prioritas/cek/', methods=['POST'])
@login_required
def cekPrioritasPengajuan():
    form = request.get_json(silent=True) or {}
    result = transaction.cekPrioritasPengajuan(
        form.get('prioritas'),
        form.get('no'),
        session['nik_portal'],
    )
    return jsonify(result), (200 if result['status'] == 'success' else 400)


@pengajuan_bp.route('/pengajuan-system/draft/kirim/', methods=['POST'])
@login_required
def kirimDraftPengajuan():
    form = request.get_json(silent=True) or {}
    result = transaction.kirimDraftPengajuan(form.get('no'), session['nik_portal'])
    return jsonify(result), (200 if result['status'] == 'success' else 400)


@pengajuan_bp.route('/pengajuan-system/draft/hapus/', methods=['POST'])
@login_required
def hapusDraftPengajuan():
    form = request.get_json(silent=True) or {}
    result = transaction.hapusDraftPengajuan(form.get('no'), session['nik_portal'])
    return jsonify(result), (200 if result['status'] == 'success' else 400)


@pengajuan_bp.route('/pengajuan-system/file/<int:file_id>/')
@login_required
def bukaFilePengajuan(file_id):
    nik = session['nik_portal']
    # Admin/FIS boleh membuka semua file (nik None = tanpa filter pengunggah)
    file_data = transaction.getWorkplanFile(file_id, None if auth_trx.isAdminUser(nik) else nik)
    if file_data['status'] == 'not_found':
        abort(404)
    if file_data['status'] != 'success':
        abort(500)

    mimetype = mimetypes.guess_type(file_data['nama'])[0] or 'application/octet-stream'
    file_source = (
        file_data['path'] if 'path' in file_data
        else io.BytesIO(bytes(file_data['isi']))
    )
    response = send_file(
        file_source,
        mimetype=mimetype,
        as_attachment=False,
        download_name=file_data['nama'],
    )
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response
