from datetime import datetime

from flask import Blueprint, current_app, g, render_template, request, session

from common.decorators import admin_required, login_required
from . import model

activity_log_bp = Blueprint('activity_log', __name__, url_prefix='/log-aktivitas')

PER_PAGE_OPTIONS = (25, 50, 100)

PAGE_NAMES = {
    'auth.main': 'Dashboard',
    'workplan.dashboardSummary': 'Dashboard Workplan',
    'workplan.workplanAdmin': 'Workplan Admin',
    'workplan.dataMaster': 'Monitoring dan Progres',
    'workplan.dataMasterLama': 'Data Master',
    'summary_all.index': 'Summary Semua Workplan',
    'summary_monthly.index': 'Summary Bulanan',
    'summary_quarter.index': 'Summary Kuartal',
    'activity_log.index': 'Log Aktivitas',
}

VIEW_ACTIONS = {
    'pengajuan.bukaFilePengajuan': 'Membuka file pengajuan',
    'review.bukaFileReviewPengajuan': 'Membuka file review pengajuan',
}

POST_ACTIONS = {
    'workplan.simpanProgressBulanan': ('UBAH_DATA', 'Menyimpan progress bulanan'),
    'workplan.simpanDataMasterAdmin': ('UBAH_DATA', 'Mengubah data workplan'),
    'master_user.hapusUser': ('HAPUS_DATA', 'Menghapus user'),
    'master_role.hapusRole': ('HAPUS_DATA', 'Menghapus role'),
    'master_role.simpanRole': ('UBAH_DATA', 'Menyimpan role'),
    'master_role.simpanPageRole': ('UBAH_DATA', 'Mengubah akses role'),
    'master_role.aksesRole': ('LIHAT_DATA', 'Melihat akses role'),
    'master_user.getNamaUser': ('LIHAT_DATA', 'Melihat data user'),
    'master_user.simpanUser': ('UBAH_DATA', 'Menyimpan akses user'),
    'master_kategori.simpanMasterKategori': ('TAMBAH_DATA', 'Menyimpan master kategori'),
    'master_kategori.hapusMasterKategori': ('HAPUS_DATA', 'Menghapus master kategori'),
    'pengajuan.simpanDraftPengajuan': ('TAMBAH_DATA', 'Menyimpan draft pengajuan'),
    'pengajuan.cekPrioritasPengajuan': ('LIHAT_DATA', 'Memeriksa prioritas pengajuan'),
    'pengajuan.kirimDraftPengajuan': ('UBAH_DATA', 'Mengirim pengajuan'),
    'pengajuan.hapusDraftPengajuan': ('HAPUS_DATA', 'Menghapus draft pengajuan'),
    'review.simpanReviewPengajuan': ('UBAH_DATA', 'Menyimpan review pengajuan'),
}


@activity_log_bp.before_app_request
def remember_activity_actor():
    g._activity_actor = {
        'nik': session.get('nik_portal'),
        'nama': session.get('nama'),
        'kd_store': session.get('kd_store') or session.get('cost_center'),
        'user_level': session.get('user_level') or session.get('role'),
    }


def _record_request(response):
    endpoint = request.endpoint or ''
    if current_app.testing or endpoint == 'static':
        return response

    actor = g.get('_activity_actor', {})
    nik = actor.get('nik') or session.get('nik_portal')
    nama = actor.get('nama') or session.get('nama')
    kategori = None
    aksi = None
    detail = ''

    if request.method == 'POST' and endpoint == 'auth.ceklogin':
        nik = nik or (request.form.get('sks_nik') or '').strip()[:50] or None
        if 'nik_portal' in session:
            kategori, aksi = 'LOGIN', 'Login berhasil'
        else:
            kategori, aksi = 'LOGIN', 'Login gagal'
            detail = 'Autentikasi gagal.'
    elif endpoint == 'auth.user_logout' and actor.get('nik'):
        kategori, aksi = 'LOGOUT', 'Logout'
    elif actor.get('nik') or session.get('nik_portal'):
        if request.method == 'POST':
            kategori, aksi = POST_ACTIONS.get(
                endpoint, ('UBAH_DATA', 'Aksi ' + (endpoint or request.path))
            )
            result = response.get_json(silent=True)
            failed = response.status_code >= 400 or (
                isinstance(result, dict) and result.get('status') in ('error', 'failed', False)
            )
            if failed:
                aksi += ' (gagal)'
                detail = 'Permintaan gagal diproses (HTTP %d).' % response.status_code
        elif request.method == 'GET' and 200 <= response.status_code < 300:
            if response.mimetype == 'text/html':
                kategori = 'AKSES_HALAMAN'
                aksi = 'Membuka halaman ' + PAGE_NAMES.get(
                    endpoint, endpoint.replace('.', ' ').replace('_', ' ').title()
                )
            elif endpoint in VIEW_ACTIONS:
                kategori = 'LIHAT_DATA'
                aksi = VIEW_ACTIONS[endpoint]
            else:
                return response

    if kategori:
        model.record_activity({
            'waktu': datetime.now(),
            'nik': nik,
            'nama': nama,
            'user_level': actor.get('user_level'),
            'kd_store': actor.get('kd_store') or session.get('cost_center'),
            'ip': request.remote_addr,
            'user_agent': (request.user_agent.string or '')[:300],
            'kategori': kategori,
            'aksi': aksi[:300],
            'path': request.path[:500],
            'method': request.method[:10],
            'status': response.status_code,
            'detail': detail,
        })
    return response


activity_log_bp.after_app_request(_record_request)


@activity_log_bp.route('/')
@login_required
@admin_required
def index():
    filters = {key: (request.args.get(key) or '').strip() for key in ('q', 'kategori', 'dari', 'sampai')}
    filters['q'] = filters['q'][:100]
    page = max(request.args.get('page', 1, type=int), 1)
    per_page = request.args.get('per_page', 50, type=int)
    if per_page not in PER_PAGE_OPTIONS:
        per_page = 50

    error = None
    for key in ('dari', 'sampai'):
        if filters[key]:
            try:
                datetime.strptime(filters[key], '%Y-%m-%d')
            except ValueError:
                error = 'Tanggal filter tidak valid.'
                break

    if error:
        rows, total, categories = [], 0, []
    else:
        rows, total, categories, error = model.get_activity_logs(filters, page, per_page)
        pages = max((total + per_page - 1) // per_page, 1)
        page = min(page, pages)

    pages = max((total + per_page - 1) // per_page, 1)
    return render_template(
        'workplan-activity-log.html',
        rows=rows,
        total=total,
        page=page,
        pages=pages,
        per_page=per_page,
        per_page_options=PER_PAGE_OPTIONS,
        filters=filters,
        kategori_list=categories,
        ringkas=model.RINGKAS,
        db_error=error,
    )
