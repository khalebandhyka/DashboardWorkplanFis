from flask import redirect, render_template, request, Blueprint, session, jsonify, url_for
from common.decorators import login_required, role_required
from . import transaction
from application.master_kategori import transaction as master_kategori_trx
from application.auth import transaction as auth_transaction

workplan_bp = Blueprint("workplan", __name__)


# ===== Aturan akses data Workplan Admin =====
# Role Admin/Administrator dan FIS (dicek ke database lewat isAdminUser): melihat semua cost center dan data Take Out.
# Role lain hanya melihat data cost center miliknya, tanpa Take Out.
def _is_admin():
    return auth_transaction.isAdminUser(session.get('nik_portal'))


def _cost_center_filter():
    """None = semua cost center (Admin/FIS); selain itu cost center user login ('' = tidak ada data)."""
    return auth_transaction.dataCostCenter()


@workplan_bp.route('/data-master/')
@login_required
def dataMasterLama():
    # URL lama: halaman Data Master sekarang tampil sebagai menu Workplan
    return redirect(url_for('workplan.dataMaster'))


@workplan_bp.route('/workplan-admin/')
@login_required
@role_required
def workplanAdmin():
    cost_center = _cost_center_filter()
    bisa_take_out = _is_admin()
    data = transaction.getDataMaster(cost_center)
    if not bisa_take_out:
        # Take Out hanya boleh dilihat admin
        data = [d for d in data if d['statusDevKode'] != 'T']
    context = {
        'submenu': 'workplan_admin',
        'listData': data,
        'bisaTakeOut': bisa_take_out,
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
                           listData=transaction.getDashboardSummary())


# Menu "Workplan" di fis_ms_page mengarah ke /workplan/; isinya halaman Data Master.
@workplan_bp.route('/monitoring-dan-progres/')
@login_required
def dataMaster():
    # Admin / FIS: semua cost center. Selain itu cost center sendiri ('' = tidak ada data, bukan semua data)
    cost_center = auth_transaction.dataCostCenter()
    bisa_take_out = _is_admin()
    data = transaction.getDataMaster(cost_center)
    if not bisa_take_out:
        # Take Out hanya boleh dilihat admin (sama seperti Workplan Admin)
        data = [d for d in data if d['statusDevKode'] != 'T']
    context = {
        'listData': data,
        'bisaTakeOut': bisa_take_out,
        'listPic':  master_kategori_trx.getPicFis(),
        'progress': transaction.getProgressBulanan(cost_center),
    }
    return render_template('monitoring-dan-progres.html', **context)