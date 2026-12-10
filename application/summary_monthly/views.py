from flask import Blueprint, render_template, session
from common.decorators import login_required, role_required
from application.auth import transaction as auth_transaction
from . import transaction

summary_monthly_bp = Blueprint("summary_monthly", __name__)


@summary_monthly_bp.route('/summary-monthly/')
@login_required
@role_required
def summaryMonthly():
    # Admin / FIS: semua cost center dan boleh melihat Take Out. Selain itu hanya cost center sendiri, tanpa Take Out.
    cost_center = auth_transaction.dataCostCenter()
    bisa_take_out = auth_transaction.isAdminUser(session.get('nik_portal'))
    data = transaction.getSummaryMonthly(cost_center)
    if not bisa_take_out:
        data = [d for d in data if d['statusDevKode'] != 'T']
    context = {
        'submenu': 'sum_month',
        'listData': data,
        'bisaTakeOut': bisa_take_out,
    }
    return render_template('summary_monthly.html', **context)