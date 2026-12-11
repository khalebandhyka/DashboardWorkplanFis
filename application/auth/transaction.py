from flask import flash, redirect, render_template, session, url_for
from common.satconnectserver2.satlog import Logger
from .model import getMenu_model, get_pengusul_profile_model, isAdminUser_model

Log = Logger()


FIXED_LOGIN_PIN = '122333'


def isAdminUser(nik):
    nik = str(nik or '').strip()
    if not nik:
        return False
    data = isAdminUser_model({'nik': nik})
    return bool(data.get('status') and data.get('data') and data['data'][0][0])


def dataCostCenter():
    """Filter data: None (semua data) untuk Admin/FIS, selain itu cost center user login ('' = tidak ada data)."""
    if isAdminUser(session.get('nik_portal')):
        return None
    return session.get('cost_center') or ''


def cek_login(nik, pin):
    nik = (nik or '').strip()
    if len(nik) != 10:
        flash('NIK Tidak Sesuai!')
        return render_template('login.html')
    if pin != FIXED_LOGIN_PIN:
        flash('PIN Tidak Sesuai!')
        return render_template('login.html')

    profile = getPengusulProfile(nik)
    if not profile.get('status'):
        if profile.get('message') == 'User tidak ditemukan':
            flash('NIK Tidak Terdaftar!')
        else:
            Log.error("cek_login: " + str(profile.get('message')))
            flash('Gagal membaca data karyawan.')
        return render_template('login.html')

    profile_nik = str(profile.get('nik') or '').strip()
    if not profile_nik:
        Log.error("cek_login: NIK karyawan kosong untuk NIK " + nik)
        flash('Gagal membaca data karyawan.')
        return render_template('login.html')

    session['nik_portal'] = profile_nik
    session['nama'] = profile.get('nama') or ''
    session['jabatan'] = profile.get('jabatan') or ''
    session['cost_center'] = profile.get('costCenter') or ''
    session['toko_absen'] = '-'
    session['kd_branch'] = '-'
    session['email'] = '-'
    session['divisi'] = '-'
    session.permanent = True
    return redirect(url_for('auth.main'))


# Ikon menu dari database (kd_page -> Font Awesome solid); halaman baru tanpa entri memakai lingkaran
SUBMENU_ICON = {
    'dash_sum': 'fa-chart-pie',
    'sum_all': 'fa-layer-group',
    'sum_month': 'fa-calendar-alt',
    'sum_qtd': 'fa-chart-bar',
    'pengajuan_sys': 'fa-file-upload',
    'review_pengajuan': 'fa-clipboard-check',
    'workplan': 'fa-table',
    'workplan_admin': 'fa-user-lock',
    'det_role': 'fa-user-cog',
    'ms_role': 'fa-user-shield',
    'ms_user': 'fa-users',
    'ms_kategori': 'fa-tags',
    'ms_dept': 'fa-sitemap',
}


GROUP_ORDER = {
    'DASHBOARD': 1,
    'PENGAJUAN': 2,
    'DATA': 3,
    'MASTER DATA': 4,
}


def _group_sort_key(group_dict):
    name = (group_dict.get("name") or "").strip().upper()
    return (GROUP_ORDER.get(name, 99), name)


def getMenu(idUser):
    menu_dict = {}
    try:
        values = {'nikUser': idUser}
        data = getMenu_model(values)
        for i in data['data']:
            if i[2] is None:
                menu_dict[str(i[3])] = {
                    "code": str(i[3]),
                    "name": i[0],
                    "icon": "fa-book",
                    "submenus": []
                }
        for i in data['data']:
            # Sembunyikan 'det_role' di sidebar karena dibuka lewat tombol Detail Role di Master Role
            if i[2] is not None and str(i[2]) in menu_dict and i[4] != 'det_role':
                menu_dict[str(i[2])]["submenus"].append({
                    "code": i[4],
                    "name": 'Dashboard Workplan' if i[4] == 'dash_sum' else i[0],
                    "url":  i[1],
                    "icon": SUBMENU_ICON.get(i[4], "fa-circle")
                })

        menus = [m for m in menu_dict.values() if m["submenus"]]
        menus.sort(key=_group_sort_key)
        return menus
    except Exception as e:
        Log.error(str(e))
        return []


def getMenuDet(idUser):
    hasil = []
    try:
        values = {'nikUser': idUser}
        data = getMenu_model(values)
        for i in data['data']:
            if i[1]:
                hasil.append(i[1])
        return hasil
    except Exception as e:
        Log.error(str(e))
        return {'status': False, 'error': ''}


def getPengusulProfile(nik):
    try:
        return get_pengusul_profile_model({'nik': nik})
    except Exception as e:
        Log.error(str(e))
        return {'status': False, 'message': 'Failed to retrieve data'}
