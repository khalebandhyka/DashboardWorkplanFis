from flask import flash, json, render_template, request, Blueprint, session, jsonify
from common.decorators import login_required, role_required, admin_required
from . import transaction
from application.auth import transaction as auth_trx
from application.master_user import transaction as master_user_trx

master_role_bp = Blueprint("master_role", __name__)


@master_role_bp.route('/msrole/', methods=['POST', 'GET'])
@login_required
@role_required
def masterRole():
    roles = transaction.getRole('a')
    if not isinstance(roles, list):  # getRole mengembalikan dict saat gagal
        roles = []
    users = master_user_trx.getUserAkses('a')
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
        'is_admin': auth_trx.isAdminUser(session['nik_portal']),
    }
    return render_template('master-role.html', **context)


@master_role_bp.route('/msrole/input-role/', methods=['POST', 'GET'])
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


@master_role_bp.route('/msrole/simpan/', methods=['POST', 'GET'])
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


@master_role_bp.route('/msrole/hapus/', methods=['POST'])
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


@master_role_bp.route('/master-role/input-role/', methods=['POST', 'GET'])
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


@master_role_bp.route('/master-role/input-role/simpan/', methods=['POST', 'GET'])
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
