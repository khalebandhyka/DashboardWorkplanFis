from flask import render_template, request, Blueprint, jsonify, session
from common.decorators import login_required, role_required
from . import transaction

master_departemen_bp = Blueprint("master_departemen", __name__)


@master_departemen_bp.route('/master-departemen/')
@login_required
@role_required
def masterDepartemen():
    return render_template('master-departemen.html', submenu='ms_dept', listDept=transaction.getDepartemen(),
                           maxLen=transaction.MAX_LEN)


@master_departemen_bp.route('/master-departemen/simpan/', methods=['POST'])
@login_required
@role_required
def simpanDepartemen():
    result = transaction.SimpanDepartemen(request.get_json(silent=True) or {}, session['nik_portal'])
    return jsonify(result), (200 if result['status'] == 'success' else 400)


@master_departemen_bp.route('/master-departemen/hapus/', methods=['POST'])
@login_required
@role_required
def hapusDepartemen():
    result = transaction.HapusDepartemen(request.get_json(silent=True) or {})
    return jsonify(result), (200 if result['status'] == 'success' else 400)
