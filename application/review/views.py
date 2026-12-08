import io
import mimetypes
from flask import abort, render_template, request, Blueprint, session, jsonify, send_file
from common.decorators import login_required
from . import transaction
from application.master_kategori import transaction as master_kategori_trx

review_bp = Blueprint("review", __name__)


@review_bp.route('/review-pengajuan/file/<int:file_id>/')
@login_required
def bukaFileReviewPengajuan(file_id):
    file_data = transaction.getReviewPengajuanFile(file_id)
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


@review_bp.route('/review-pengajuan/')
@login_required
def reviewPengajuan():
    master = master_kategori_trx.getMasterKategori()
    context = {
        'listPengajuan':     transaction.getReviewPengajuan(),
        'listPic':           master_kategori_trx.getPicFis(),
        'listJenisAplikasi': master_kategori_trx.getJenisAplikasi(),
        'listKategoriGrup':  [g['nama'] for g in master['grup']],
        'listNamaAplikasi':  [a['nama'] for a in master['aplikasi']],
    }
    return render_template('review-pengajuan.html', **context)


@review_bp.route('/review-pengajuan/simpan/', methods=['POST'])
@login_required
def simpanReviewPengajuan():
    result = transaction.SimpanReview(request.get_json(silent=True) or {}, session['nik_portal'])
    return jsonify(result), (200 if result['status'] == 'success' else 400)
