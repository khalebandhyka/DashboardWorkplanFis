from functools import wraps
from flask import abort, render_template, request, session, jsonify
from application.auth import transaction


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'nik_portal' not in session:
            return render_template('login.html')
        return f(*args, **kwargs)
    return decorated_function


def role_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'nik_portal' in session:
            idUser = session["nik_portal"]
            allowed_urls = transaction.getMenuDet(idUser)
            current_path = request.path
            permission_path = {
                '/msrole/hapus/': '/msrole/',
                '/ms-user/hapus/': '/ms-user/',
                '/master-kategori/simpan/': '/master-kategori/',
                '/master-kategori/hapus/': '/master-kategori/',
                '/master-departemen/simpan/': '/master-departemen/',
                '/master-departemen/hapus/': '/master-departemen/',
                '/workplan-admin/progress/simpan/': '/workplan-admin/',
                '/workplan-admin/simpan/': '/workplan-admin/',
            }.get(current_path, current_path)
            if permission_path not in allowed_urls:
                abort(403)
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """Hanya akun dengan role Admin/Administrator. Taruh di bawah @login_required."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not transaction.isAdminUser(session.get('nik_portal')):
            if request.method == 'POST':
                return jsonify({
                    'status': 'error',
                    'title': 'Ditolak',
                    'message': 'Hanya akun dengan role Admin yang dapat melakukan aksi ini.',
                }), 403
            abort(403)
        return f(*args, **kwargs)
    return decorated_function
