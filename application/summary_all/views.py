from flask import Blueprint, render_template, request
from common.decorators import login_required, role_required
from . import transaction


summary_all_bp = Blueprint('summary_all', __name__)


@summary_all_bp.route('/summary-all/')
@login_required
@role_required
def summaryAll():
    try:
        filters = transaction.parseFilters(request.args)
    except ValueError as e:
        return render_template(
            'summary_all.html',
            submenu='sum_all',
            filters={key: '' for key in transaction.FILTER_CHOICES},
            filterChoices=transaction.FILTER_CHOICES,
            approvalChoices=transaction.STATUS_APPROVAL_OPTIONS,
            filterLabels=transaction.FILTER_LABELS,
            applications=transaction.APPLICATIONS,
            departments=transaction.DEPARTMENTS,
            picOptions=transaction.PIC_OPTIONS,
            months=transaction.MONTH_LABELS,
            result={'status': False, 'message': str(e), 'rows': [], 'recap': []},
        ), 400

    result = transaction.getSummaryAll(filters)
    return render_template(
        'summary_all.html',
        submenu='sum_all',
        filters=filters,
        filterChoices=transaction.FILTER_CHOICES,
        approvalChoices=transaction.STATUS_APPROVAL_OPTIONS,
        filterLabels=transaction.FILTER_LABELS,
        applications=result.get('applications', transaction.APPLICATIONS),
        departments=transaction.DEPARTMENTS,
        picOptions=transaction.PIC_OPTIONS,
        months=transaction.MONTH_LABELS,
        result=result,
    )