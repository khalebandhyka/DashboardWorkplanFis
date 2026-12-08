from functools import wraps
import io
import mimetypes
from flask import abort, flash, json, redirect, render_template, request, Blueprint, session, jsonify, send_file, url_for
from werkzeug.utils import secure_filename
from . import transaction

dashboard_ap = Blueprint("pms_v2", __name__, template_folder="templates", static_folder="/static")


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


@dashboard_ap.route("/")
@login_required
def main():
    if 'nik_portal' in session:
        return render_template('home.html')
    return render_template('login.html')


@dashboard_ap.route('/data-master/')
@login_required
def dataMasterLama():
    # URL lama: halaman Data Master sekarang tampil sebagai menu Workplan
    return redirect(url_for('pms_v2.dataMaster'))

@dashboard_ap.route('/workplan-admin/')
@login_required
@role_required
def workplanAdmin():
    context = {
        'submenu': 'workplan_admin',
        'listData': transaction.getDataMaster(),
        'listPic': transaction.getPicFis(),
        'progress': transaction.getProgressBulanan(),
    }
    return render_template('workplan-admin.html', **context)


@dashboard_ap.route('/workplan-admin/progress/simpan/', methods=['POST'])
@login_required
@role_required
def simpanProgressBulanan():
    result = transaction.SimpanProgressBulanan(request.get_json(silent=True) or {}, session['nik_portal'])
    return jsonify(result), (200 if result['status'] == 'success' else 400)


@dashboard_ap.route('/workplan-admin/simpan/', methods=['POST'])
@login_required
@role_required
def simpanDataMasterAdmin():
    result = transaction.SimpanDataMaster(request.get_json(silent=True) or {}, session['nik_portal'])
    return jsonify(result), (200 if result['status'] == 'success' else 400)


@dashboard_ap.route('/dashboard-summary/')
@login_required
@role_required
def dashboardSummary():
    return render_template('dashboard-summary.html', submenu='dash_sum',
                           listData=transaction.getDashboardSummary())


# Menu "Workplan" di fis_ms_page mengarah ke /workplan/; isinya halaman Data Master.
# Template workplan.html lama (simulasi) tidak dipakai lagi.
@dashboard_ap.route('/monitoring-dan-progres/')
@login_required
def dataMaster():
    context = {
        'listData': transaction.getDataMaster(),
        'listPic':  transaction.getPicFis(),
    }
    return render_template('data-master.html', **context)


@dashboard_ap.route('/pengajuan-system/')
@login_required
def pengajuanSystem():
    nik = session['nik_portal']
    profile = transaction.getPengusulProfile(nik)
    context = {
        'nikPengusul': nik,
        'namaPengusul': profile.get('nama') or session.get('nama') or '',
        'costCenter': profile.get('costCenter') or '',
        'departemen': profile.get('jabatan') or '',
        'listDraft': transaction.getDraftPengajuan(nik),
        'listMonitoring': transaction.getMonitoringPengajuan(nik),
    }
    return render_template('pengajuan-system.html', **context)


@dashboard_ap.route('/pengajuan-system/draft/simpan/', methods=['POST'])
@login_required
def simpanDraftPengajuan():
    nik = session['nik_portal']
    if request.content_type and request.content_type.startswith('multipart/form-data'):
        form = request.form.to_dict(flat=True)
        file_fields = {
            'flowchart': ('FLOWCHART', {'pdf', 'png', 'jpg', 'jpeg'}),
            'data_excel': ('DATA_PENDUKUNG', {'xls', 'xlsx', 'csv'}),
        }
        form['files'] = {}
        for field_name, (category, allowed_extensions) in file_fields.items():
            uploaded = request.files.get(field_name)
            if uploaded and uploaded.filename:
                original_name = secure_filename(uploaded.filename)
                if not original_name:
                    return jsonify({
                        'status': 'error',
                        'message': 'Nama file tidak valid.',
                        'title': 'Gagal',
                    }), 400
                extension = original_name.rsplit('.', 1)[-1].lower() if '.' in original_name else ''
                if extension not in allowed_extensions:
                    return jsonify({
                        'status': 'error',
                        'message': 'Format file {} tidak didukung.'.format(original_name),
                        'title': 'Format file tidak valid',
                    }), 400
                if len(original_name) > 255:
                    return jsonify({
                        'status': 'error',
                        'message': 'Nama file maksimal 255 karakter.',
                        'title': 'Gagal',
                    }), 400
                contents = uploaded.read()
                form['files'][category] = {
                    'nama': original_name,
                    'isi': contents,
                    'ukuran': len(contents),
                }
    else:
        form = request.get_json(silent=True) or {}

    result = transaction.simpanDraftPengajuan(form, nik)
    return jsonify(result), (200 if result['status'] == 'success' else 400)


@dashboard_ap.route('/pengajuan-system/prioritas/cek/', methods=['POST'])
@login_required
def cekPrioritasPengajuan():
    form = request.get_json(silent=True) or {}
    result = transaction.cekPrioritasPengajuan(
        form.get('prioritas'),
        form.get('no'),
        session['nik_portal'],
    )
    return jsonify(result), (200 if result['status'] == 'success' else 400)


@dashboard_ap.route('/pengajuan-system/draft/kirim/', methods=['POST'])
@login_required
def kirimDraftPengajuan():
    form = request.get_json(silent=True) or {}
    result = transaction.kirimDraftPengajuan(form.get('no'), session['nik_portal'])
    return jsonify(result), (200 if result['status'] == 'success' else 400)


@dashboard_ap.route('/pengajuan-system/draft/hapus/', methods=['POST'])
@login_required
def hapusDraftPengajuan():
    form = request.get_json(silent=True) or {}
    result = transaction.hapusDraftPengajuan(form.get('no'), session['nik_portal'])
    return jsonify(result), (200 if result['status'] == 'success' else 400)


@dashboard_ap.route('/pengajuan-system/file/<int:file_id>/')
@login_required
def bukaFilePengajuan(file_id):
    file_data = transaction.getWorkplanFile(file_id, session['nik_portal'])
    if file_data['status'] == 'not_found':
        abort(404)
    if file_data['status'] != 'success':
        abort(500)

    mimetype = mimetypes.guess_type(file_data['nama'])[0] or 'application/octet-stream'
    response = send_file(
        io.BytesIO(bytes(file_data['isi'])),
        mimetype=mimetype,
        as_attachment=False,
        download_name=file_data['nama'],
    )
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response


@dashboard_ap.route('/review-pengajuan/file/<int:file_id>/')
@login_required
def bukaFileReviewPengajuan(file_id):
    file_data = transaction.getReviewPengajuanFile(file_id)
    if file_data['status'] == 'not_found':
        abort(404)
    if file_data['status'] != 'success':
        abort(500)

    mimetype = mimetypes.guess_type(file_data['nama'])[0] or 'application/octet-stream'
    response = send_file(
        io.BytesIO(bytes(file_data['isi'])),
        mimetype=mimetype,
        as_attachment=False,
        download_name=file_data['nama'],
    )
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response


@dashboard_ap.route('/review-pengajuan/')
@login_required
def reviewPengajuan():
    master = transaction.getMasterKategori()
    context = {
        'listPengajuan':     transaction.getReviewPengajuan(),
        'listPic':           transaction.getPicFis(),
        'listJenisAplikasi': transaction.getJenisAplikasi(),
        'listKategoriGrup':  [g['nama'] for g in master['grup']],
        'listNamaAplikasi':  [a['nama'] for a in master['aplikasi']],
    }
    return render_template('review-pengajuan.html', **context)


@dashboard_ap.route('/master-kategori/')
@login_required
@role_required
def masterKategori():
    return render_template('master-kategori.html', submenu='ms_kategori', master=transaction.getMasterKategori(),
                           maxLen=transaction.MASTER_KATEGORI_MAX)


@dashboard_ap.route('/master-kategori/simpan/', methods=['POST'])
@login_required
@role_required
def simpanMasterKategori():
    result = transaction.SimpanMasterKategori(request.get_json(silent=True) or {})
    return jsonify(result), (200 if result['status'] == 'success' else 400)


@dashboard_ap.route('/master-kategori/hapus/', methods=['POST'])
@login_required
@role_required
def hapusMasterKategori():
    result = transaction.HapusMasterKategori(request.get_json(silent=True) or {})
    return jsonify(result), (200 if result['status'] == 'success' else 400)


@dashboard_ap.route('/review-pengajuan/simpan/', methods=['POST'])
@login_required
def simpanReviewPengajuan():
    result = transaction.SimpanReview(request.get_json(silent=True) or {}, session['nik_portal'])
    return jsonify(result), (200 if result['status'] == 'success' else 400)


@dashboard_ap.route('/login', methods=['POST', 'GET'])
def ceklogin():
    if request.method == 'POST':
        nik = (request.form.get('sks_nik') or '').strip()
        password = request.form.get('sks_pin') or ''
        if len(nik) != 10:
            flash('NIK Tidak Sesuai!')
            return render_template('login.html')
        # cek_login mengembalikan redirect ke Home jika berhasil (pola Post/Redirect/Get),
        # atau render login.html + flash jika gagal.
        return transaction.cek_login(nik, password)
    # GET: kalau sudah login langsung ke Home, kalau belum tampilkan form login
    if 'nik_portal' in session:
        return redirect(url_for('pms_v2.main'))
    return render_template('login.html')


@dashboard_ap.route('/logout/', methods=['POST', 'GET'])
def user_logout():
    session.clear()
    return redirect(url_for('pms_v2.ceklogin'))


@dashboard_ap.route('/msrole/', methods=['POST', 'GET'])
@login_required
@role_required
def masterRole():
    roles = transaction.getRole('a')
    if not isinstance(roles, list):  # getRole mengembalikan dict saat gagal
        roles = []
    users = transaction.getUserAkses('a')
    jumlah_user = {}
    for u in (users if isinstance(users, list) else []):
        key = str(u['kdRole'])
        jumlah_user[key] = jumlah_user.get(key, 0) + 1
    context = {
        'submenu': 'ms_role',
        'menu': '38',
        'listDept': roles,
        'aksesRole': transaction.getRingkasanAksesRole(r['kodeDept'] for r in roles),
        'jumlahUser': jumlah_user,
        'is_admin': transaction.isAdminUser(session['nik_portal']),
    }
    return render_template('master-role.html', **context)


@dashboard_ap.route('/msrole/input-role/', methods=['POST', 'GET'])
@login_required
@admin_required
def inputRole():
    dept_id = request.form.get("dept_id")
    try:
        dept = transaction.getRole(dept_id)
        detail_dept = dept.get('data')
        dept_dict = detail_dept[0]
        dtl_dept = {
            'kodeDept': dept_dict[0],
            'namaDept': dept_dict[1],
        }
    except Exception as e:
        flash(f"An error occurred: {str(e)}", "error")
        dtl_dept = None
    context = {
        'deptUser': dtl_dept,
    }
    return render_template('modal-role.html', **context)


@dashboard_ap.route('/msrole/simpan/', methods=['POST', 'GET'])
@login_required
@admin_required
def simpanRole():
    if request.method == 'POST':
        try:
            txt_kdDept   = request.form.get("txt_kdDept").upper()
            txt_nama_apl = request.form.get("txt_nama_dept").upper()
            idUser = session["nik_portal"]
            response = transaction.SimpanRole(txt_nama_apl, idUser, txt_kdDept)
            data_dict = json.loads(response)
            return json.dumps({
                "status": data_dict['status'],
                "message": data_dict['message'],
                "title": data_dict['title'],
            })
        except Exception as e:
            print(e)
            return json.dumps({
                'status': 'error',
                'message': f'Terjadi kesalahan: {str(e)}',
                'title': 'Gagal',
            })
    return render_template('master-role.html')


@dashboard_ap.route('/msrole/hapus/', methods=['POST'])
@login_required
@role_required
@admin_required
def hapusRole():
    role_id = request.form.get('role_id')
    if not role_id:
        return jsonify({'status': 'error', 'message': 'Role tidak valid.', 'title': 'Gagal'})
    try:
        return jsonify(json.loads(transaction.HapusRole(role_id)))
    except Exception as e:
        print(e)
        return jsonify({'status': 'error', 'message': 'Terjadi kesalahan saat menghapus role.', 'title': 'Gagal'})


@dashboard_ap.route('/master-role/input-role/', methods=['POST', 'GET'])
@login_required
@admin_required
def inputdetRole():
    idrole = request.args.get('idrole')
    menu_data = transaction.Get_listMenu(idrole)
    context = {
        'idrole': idrole,
        'roleName': menu_data['roleName'],
        'isAdminRole': menu_data['isAdminRole'],
        'listMenu': menu_data['menus'],
        'submenu': 'ms_role',
        'menu': '23',
    }
    return render_template('input-det-role.html', **context)


@dashboard_ap.route('/master-role/input-role/simpan/', methods=['POST', 'GET'])
@login_required
@admin_required
def simpanPageRole():
    idrole = request.args.get('idrole')
    if request.method == 'POST':
        try:
            kd_page     = [nik for nik in request.form.getlist('kd_page[]') if nik.strip() != '']
            txt_kd_role = request.form.get("txt_kd_role")
            idUser      = session["nik_portal"]
            response    = transaction.TrxSimpanPageRole(txt_kd_role, idUser, kd_page)
            data_dict   = json.loads(response)
            return json.dumps({
                "status": data_dict['status'],
                "message": data_dict['message'],
                "title": data_dict['title'],
            })
        except Exception as e:
            print(e)
            return json.dumps({
                'status': 'error',
                'message': f'Terjadi kesalahan: {str(e)}',
                'title': 'Gagal',
            })
    menu_data = transaction.Get_listMenu(idrole)
    context = {
        'idrole': idrole,
        'roleName': menu_data['roleName'],
        'isAdminRole': menu_data['isAdminRole'],
        'listMenu': menu_data['menus'],
    }
    return render_template('input-det-role.html', **context)


@dashboard_ap.route('/ms-user/', methods=['POST', 'GET'])
@login_required
@role_required
def masterUserAkses():
    users = transaction.getUserAkses('a')
    if not isinstance(users, list):  # getUserAkses mengembalikan dict saat gagal
        users = []
    context = {
        'submenu': 'ms_user',
        'menu': '23',
        'listDept': users,
        'aksesRole': transaction.getRingkasanAksesRole(u['kdRole'] for u in users),
        'is_admin': transaction.isAdminUser(session['nik_portal']),
        'current_nik': str(session['nik_portal']).strip(),
    }
    return render_template('master-user.html', **context)


@dashboard_ap.route('/ms-user/input-role/', methods=['POST', 'GET'])
@login_required
def inputUser():
    nik_login = str(session['nik_portal']).strip()
    is_admin = transaction.isAdminUser(nik_login)
    id_nik = request.form.get("id_nik")
    # Non-admin hanya boleh membuka akun sendiri (tidak bisa "Tambah" maupun akun orang lain)
    if not is_admin and str(id_nik or '').strip() != nik_login:
        abort(403)
    try:
        dept = transaction.getUserAkses(id_nik)
        detail_dept = dept.get('data')
        dept_dict = detail_dept[0]
        dtl_dept = {
            'kodeDept': dept_dict[0],
            'namaDept': dept_dict[1],
            'kdRole':   dept_dict[2],
        }
    except Exception as e:
        flash(f"An error occurred: {str(e)}", "error")
        dtl_dept = None
    context = {
        'deptUser': dtl_dept,
        'listRole': transaction.getRole('a'),
        'is_admin': is_admin,
    }
    return render_template('modal-user.html', **context)


@dashboard_ap.route('/ms-user/simpan/', methods=['POST', 'GET'])
@login_required
def simpanUser():
    if request.method == 'POST':
        try:
            txt_nik     = request.form.get("txt_nik")
            txt_kd_role = request.form.get("txt_kd_role")
            idUser = session["nik_portal"]
            response = transaction.TrxSimpanUser(txt_kd_role, idUser, txt_nik)
            data_dict = json.loads(response)
            return json.dumps({
                "status": data_dict['status'],
                "message": data_dict['message'],
                "title": data_dict['title'],
            })
        except Exception as e:
            print(e)
            return json.dumps({
                'status': 'error',
                'message': f'Terjadi kesalahan: {str(e)}',
                'title': 'Gagal',
            })
    return render_template('master-user.html')


@dashboard_ap.route('/ms-user/hapus/', methods=['POST'])
@login_required
@role_required
@admin_required
def hapusUser():
    nik = request.form.get('nik')
    if not nik:
        return jsonify({'status': 'error', 'message': 'Akun tidak valid.', 'title': 'Gagal'})
    try:
        return jsonify(json.loads(transaction.HapusUser(nik, session['nik_portal'])))
    except Exception as e:
        print(e)
        return jsonify({'status': 'error', 'message': 'Terjadi kesalahan saat menghapus akun.', 'title': 'Gagal'})


@dashboard_ap.route('/get-nama-user/<nik>', methods=['POST', 'GET'])
@login_required
def getNamaUser(nik):
    try:
        namaKar = transaction.getnamaKar(nik)
        return jsonify(namaKar)
    except Exception as e:
        return jsonify({"status": False, "message": str(e)})