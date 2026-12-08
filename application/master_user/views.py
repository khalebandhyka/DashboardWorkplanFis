from flask import abort, flash, json, render_template, request, Blueprint, session, jsonify
from common.decorators import login_required, role_required, admin_required
from . import transaction
from application.auth import transaction as auth_trx
from application.master_role import transaction as master_role_trx

master_user_bp = Blueprint("master_user", __name__)


@master_user_bp.route('/ms-user/', methods=['POST', 'GET'])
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
        'aksesRole': master_role_trx.getRingkasanAksesRole(u['kdRole'] for u in users),
        'is_admin': auth_trx.isAdminUser(session['nik_portal']),
        'current_nik': str(session['nik_portal']).strip(),
    }
    return render_template('master-user.html', **context)


@master_user_bp.route('/ms-user/input-role/', methods=['POST', 'GET'])
@login_required
def inputUser():
    nik_login = str(session['nik_portal']).strip()
    is_admin = auth_trx.isAdminUser(nik_login)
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
        'listRole': master_role_trx.getRole('a'),
        'is_admin': is_admin,
    }
    return render_template('modal-user.html', **context)


@master_user_bp.route('/ms-user/simpan/', methods=['POST', 'GET'])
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


@master_user_bp.route('/ms-user/hapus/', methods=['POST'])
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


@master_user_bp.route('/get-nama-user/<nik>', methods=['POST', 'GET'])
@login_required
def getNamaUser(nik):
    try:
        namaKar = transaction.getnamaKar(nik)
        return jsonify(namaKar)
    except Exception as e:
        return jsonify({"status": False, "message": str(e)})
