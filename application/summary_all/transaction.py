from .model import getSummaryAll_model
from common.satconnectserver2.satlog import Logger

Log = Logger()


SUMMARY_YEARS = tuple(str(year) for year in range(2022, 2029))
STATUS_DEV_OPTIONS = ('Belum Mulai', 'Progress', 'DONE')
STATUS_APPROVAL_OPTIONS = (
    ('approved', 'Hanya Disetujui'),
    ('not_approved', 'Tidak Disetujui'),
    ('nok', 'NOK'),
)
CATEGORIES = ('Aplikasi Core', 'DIVISIONAL', 'MSM')
PIC_OPTIONS = (
    'ALL TIM FIS',
    'HERUL SANJAYA',
    'HIKMATULOH',
    'JOSHUA KRISTIAN WIJAKSONO',
    'RICKY ALEXANDER BIANCO',
)
APPLICATIONS = (
    'B2B', 'BST', 'DCS', 'H2H', 'IMS', 'MR', 'PJO', 'PJU', 'POS',
    'TAF FRANCHISE', 'TAR REGULER',
)
DEPARTMENTS = (
    'ACCOUNT PAYABLE', 'ACCOUNT RECEIVABLE', 'ADMIN CONTROL', 'FA&RENT',
    'FIN PLAN', 'FINANCE INFORMATION SYSTEM', 'GENERAL LEDGER',
    'INTERNAL CONTROL', 'INVENTORY CONTROL', 'SOP', 'TAF FRC', 'TAX',
    'TREASURY OPR', 'VIRTUAL ACCOUNT',
)

FILTER_CHOICES = {
    'year': SUMMARY_YEARS,
    'status_dev': STATUS_DEV_OPTIONS,
    'status_approval': tuple(value for value, _ in STATUS_APPROVAL_OPTIONS),
    'category': CATEGORIES,
    'pic': PIC_OPTIONS,
    'application': APPLICATIONS,
    'department': DEPARTMENTS,
}

FILTER_LABELS = {
    'year': 'Periode Tahun SR',
    'status_dev': 'Status Dev',
    'status_approval': 'Status Approval',
    'category': 'Kategori',
    'pic': 'User PIC (PIC FIS)',
    'application': 'Aplikasi/Sistem',
    'department': 'Dept yang Mengajukan',
}

CORE_APPLICATIONS = APPLICATIONS
MONTH_LABELS = (
    'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
    'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
)


def parseFilters(args):
    filters = {}
    for key, choices in FILTER_CHOICES.items():
        value = str(args.get(key) or '').strip()
        if value and value not in choices:
            if key == 'application' and len(value) <= 120:
                filters[key] = value
                continue
            raise ValueError('Pilihan filter {} tidak valid.'.format(FILTER_LABELS[key]))
        filters[key] = value
    return filters


def _text(value):
    return ' '.join(str(value or '').split())


def _key(value):
    return _text(value).upper()


def _category_key(value):
    value = _key(value)
    if value in ('APLIKASI CORE', 'APPLICATION CORE'):
        return 'APLIKASI CORE'
    return value


def _application_key(value):
    value = _key(value)
    if value == 'TAF REGULER':
        return 'TAR REGULER'
    return value


def _department_key(value):
    return _key(value).replace(' & ', '&').replace('& ', '&').replace(' &', '&')


def _number(value):
    try:
        number = float(value or 0)
    except (TypeError, ValueError):
        return 0
    return int(number) if number.is_integer() else number


def _approval_bucket(value):
    value = _key(value)
    if not value:
        return 'approved'
    if value in ('APPROVE', 'APPROVED', 'SETUJU', 'DISSETUJUI', 'DISETUJUI', 'DONE'):
        return 'approved'
    if value in ('NOK', 'NO', 'REJECT', 'REJECTED'):
        return 'nok'
    return 'not_approved'


def _summary_category(category_group, legacy_category):
    category = _category_key(category_group)
    if category in ('MSM', 'DIVISIONAL', 'APLIKASI CORE'):
        return category
    if category:
        return category

    legacy_category = _category_key(legacy_category)
    if legacy_category in ('MSM', 'DIVISIONAL'):
        return legacy_category
    return 'APLIKASI CORE' if legacy_category else ''


def _development_status(record):
    target = record['target_modules']
    realized = sum(record['monthly_modules'])
    if target > 0 and realized >= target:
        return 'DONE'
    if realized > 0:
        return 'Progress'
    return 'Belum Mulai'


def _normalize_record(row):
    keys = (
        'year', 'category_group', 'application', 'legacy_category', 'approval_status',
        'department', 'pic', 'target_modules',
    ) + tuple('month_%02d' % month for month in range(1, 13))
    record = dict(zip(keys, row))
    record['year'] = _text(record['year'])
    record['category_group'] = _summary_category(record['category_group'], record['legacy_category'])
    record['application'] = _text(record['application'])
    if record['category_group'] == 'APLIKASI CORE' and not record['application']:
        legacy_category = _text(record['legacy_category'])
        if _category_key(legacy_category) not in ('MSM', 'DIVISIONAL'):
            record['application'] = legacy_category
    record['approval_status'] = _text(record['approval_status'])
    record['legacy_category'] = _text(record['legacy_category'])
    record['department'] = _text(record['department'])
    record['pic'] = _text(record['pic'])
    record['target_modules'] = _number(record['target_modules'])
    record['monthly_modules'] = [
        _number(record.pop('month_%02d' % month)) for month in range(1, 13)
    ]
    record['approval_bucket'] = _approval_bucket(record['approval_status'])
    record['development_status'] = _development_status(record)
    return record


def _matches(record, filters):
    if filters['year'] and record['year'] != filters['year']:
        return False
    if filters['status_dev'] and record['development_status'] != filters['status_dev']:
        return False
    if filters['status_approval'] and record['approval_bucket'] != filters['status_approval']:
        return False
    if filters['category'] and _category_key(record['category_group']) != _category_key(filters['category']):
        return False
    if filters['pic'] and _key(record['pic']) != _key(filters['pic']):
        return False
    if filters['application'] and _application_key(record['application']) != _application_key(filters['application']):
        return False
    if filters['department'] and _department_key(record['department']) != _department_key(filters['department']):
        return False
    return True


def _percent(numerator, denominator):
    return round(numerator * 100.0 / denominator, 2) if denominator else 0


def _summary_row(label, records, row_type='detail'):
    approved = [record for record in records if record['approval_bucket'] == 'approved']
    target_modules = sum(record['target_modules'] for record in records)
    approved_modules = sum(record['target_modules'] for record in approved)
    monthly_percentages = [
        _percent(sum(record['monthly_modules'][month] for record in approved), approved_modules)
        for month in range(12)
    ]
    ytd_percentage = _percent(
        sum(sum(record['monthly_modules']) for record in approved),
        approved_modules,
    )
    return {
        'label': label,
        'type': row_type,
        'submitted_sr': len(records),
        'target_modules': target_modules,
        'approved_sr': len(approved),
        'approved_sr_percentage': _percent(len(approved), len(records)),
        'approved_modules': approved_modules,
        'monthly_percentages': monthly_percentages,
        'ytd_percentage': ytd_percentage,
    }


def _recap_row(label, records, row_type='detail'):
    approved = [record for record in records if record['approval_bucket'] == 'approved']
    target = sum(record['target_modules'] for record in approved)
    completed = sum(sum(record['monthly_modules']) for record in approved)
    return {
        'label': label,
        'type': row_type,
        'approved_modules': target,
        'completed_modules': completed,
        'percentage': _percent(completed, target),
    }


def buildSummaryAll(records, filters):
    filtered = [record for record in records if _matches(record, filters)]
    msm = [
        record for record in filtered
        if _category_key(record['category_group']) == 'MSM'
    ]
    non_msm = [
        record for record in filtered
        if _category_key(record['category_group']) == 'DIVISIONAL'
    ]
    core = [
        record for record in filtered
        if _category_key(record['category_group']) == 'APLIKASI CORE'
    ]
    unclassified = [
        record for record in filtered
        if _category_key(record['category_group']) not in ('MSM', 'DIVISIONAL', 'APLIKASI CORE')
    ]
    rows = [
        _summary_row('ATAS PROJECT MSM', msm, 'category'),
        _summary_row('ATAS PROJECT NON MSM', non_msm, 'category'),
        {'label': 'PENYAMAAN APLIKASI CORE :', 'type': 'section'},
    ]
    application_names = list(CORE_APPLICATIONS)
    known_applications = {_application_key(application) for application in application_names}
    for record in core:
        application = record['application']
        application_key = _application_key(application)
        if application and application_key not in known_applications:
            application_names.append(application.upper())
            known_applications.add(application_key)
    if any(not record['application'] for record in core):
        application_names.append('NAMA APLIKASI BELUM DIISI')

    for application in application_names:
        is_unassigned = application == 'NAMA APLIKASI BELUM DIISI'
        rows.append(_summary_row(
            '- ' + application,
            [
                record for record in core
                if (
                    not record['application'] if is_unassigned
                    else _application_key(record['application']) == _application_key(application)
                )
            ],
            'application',
        ))
    rows.append(_summary_row('TOTAL PENYAMAAN APLIKASI CORE', core, 'subtotal'))
    if unclassified:
        rows.append(_summary_row(
            'KATEGORI LAIN / BELUM TERKLASIFIKASI',
            unclassified,
            'category',
        ))
    rows.append(_summary_row('TOTAL KESELURUHAN', filtered, 'total'))

    recap = [
        _recap_row('MSM', msm, 'category'),
        _recap_row('DIVISIONAL', non_msm, 'category'),
        _recap_row('APLIKASI CORE', core, 'category'),
    ]
    for application in CORE_APPLICATIONS:
        recap.append(_recap_row(
            application,
            [
                record for record in core
                if _application_key(record['application']) == _application_key(application)
            ],
        ))
    recap.append(_recap_row('TOTAL KESELURUHAN', filtered, 'total'))
    application_options = list(APPLICATIONS)
    known_options = {_application_key(application) for application in application_options}
    for record in records:
        application = record['application']
        application_key = _application_key(application)
        if application and application_key not in known_options:
            application_options.append(application.upper())
            known_options.add(application_key)
    return {
        'rows': rows,
        'recap': recap,
        'filtered_count': len(filtered),
        'applications': application_options,
    }


def getSummaryAll(filters):
    result = getSummaryAll_model()
    if not result.get('status'):
        message = result.get('msg') or result.get('message') or 'Failed to retrieve Summary All data'
        Log.error("getSummaryAll: " + str(message))
        return {'status': False, 'message': 'Data Summary All gagal dimuat.'}

    records = [_normalize_record(row) for row in result.get('data') or []]
    summary = buildSummaryAll(records, filters)
    return {
        'status': True,
        'record_count': len(records),
        **summary,
    }