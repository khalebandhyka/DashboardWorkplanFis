from flask import Blueprint, render_template, session
from common.decorators import login_required, role_required
from application.auth import transaction as auth_transaction
from . import transaction

summary_quarter_bp = Blueprint("summary_quarter", __name__)


@summary_quarter_bp.route('/summary-quarter/')
@login_required
@role_required
def summaryQuarter():
    # Sama seperti Summary Monthly: Admin / FIS melihat semua cost center dan Take Out; selain itu hanya cost center sendiri.
    cost_center = auth_transaction.dataCostCenter()
    bisa_take_out = auth_transaction.isAdminUser(session.get('nik_portal'))
    data = transaction.getSummaryQuarter(cost_center)
    if not bisa_take_out:
        data = [d for d in data if d['statusDevKode'] != 'T']
    context = {
        'submenu': 'sum_qtd',
        'listData': data,
        'bisaTakeOut': bisa_take_out,
    }
    return render_template('summary_quarter.html', **context)
