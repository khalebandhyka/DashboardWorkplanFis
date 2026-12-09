from flask import redirect, render_template, request, Blueprint, session, jsonify, url_for
from common.decorators import login_required, role_required
from . import transaction
from application.master_kategori import transaction as master_kategori_trx
from application.auth import transaction as auth_trx

workplan_bp = Blueprint("workplan", __name__)


@workplan_bp.route('/data-master/')
@login_required
def dataMasterLama():
    # URL lama: halaman Data Master sekarang tampil sebagai menu Workplan
    return redirect(url_for('workplan.dataMaster'))


@workplan_bp.route('/workplan-admin/')
@login_required
@role_required
def workplanAdmin():
    cost_center = auth_trx.dataCostCenter()
    context = {
        'submenu': 'workplan_admin',
        'listData': transaction.getDataMaster(cost_center),
        'listPic': master_kategori_trx.getPicFis(),
        'progress': transaction.getProgressBulanan(cost_center),
    }
    return render_template('workplan-admin.html', **context)


@workplan_bp.route('/workplan-admin/progress/simpan/', methods=['POST'])
@login_required
@role_required
def simpanProgressBulanan():
    result = transaction.SimpanProgressBulanan(request.get_json(silent=True) or {}, session['nik_portal'])
    return jsonify(result), (200 if result['status'] == 'success' else 400)


@workplan_bp.route('/workplan-admin/simpan/', methods=['POST'])
@login_required
@role_required
def simpanDataMasterAdmin():
    result = transaction.SimpanDataMaster(request.get_json(silent=True) or {}, session['nik_portal'])
    return jsonify(result), (200 if result['status'] == 'success' else 400)


@workplan_bp.route('/dashboard-summary/')
@login_required
@role_required
def dashboardSummary():
    return render_template('dashboard-summary.html', submenu='dash_sum',
                           listData=transaction.getDashboardSummary(auth_trx.dataCostCenter()))


# Menu "Workplan" di fis_ms_page mengarah ke /workplan/; isinya halaman Data Master.
@workplan_bp.route('/monitoring-dan-progres/')
@login_required
def dataMaster():
    cost_center = auth_trx.dataCostCenter()
    context = {
        'listData': transaction.getDataMaster(cost_center),
        'listPic':  master_kategori_trx.getPicFis(),
        'progress': transaction.getProgressBulanan(cost_center),
    }
    return render_template('monitoring-dan-progres.html', **context)
