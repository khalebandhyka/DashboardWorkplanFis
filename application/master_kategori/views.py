from flask import render_template, request, Blueprint, jsonify
from common.decorators import login_required, role_required
from . import transaction

master_kategori_bp = Blueprint("master_kategori", __name__)


@master_kategori_bp.route('/master-kategori/')
@login_required
@role_required
def masterKategori():
    return render_template('master-kategori.html', submenu='ms_kategori', master=transaction.getMasterKategori(),
                           maxLen=transaction.MASTER_KATEGORI_MAX)


@master_kategori_bp.route('/master-kategori/simpan/', methods=['POST'])
@login_required
@role_required
def simpanMasterKategori():
    result = transaction.SimpanMasterKategori(request.get_json(silent=True) or {})
    return jsonify(result), (200 if result['status'] == 'success' else 400)


@master_kategori_bp.route('/master-kategori/hapus/', methods=['POST'])
@login_required
@role_required
def hapusMasterKategori():
    result = transaction.HapusMasterKategori(request.get_json(silent=True) or {})
    return jsonify(result), (200 if result['status'] == 'success' else 400)
