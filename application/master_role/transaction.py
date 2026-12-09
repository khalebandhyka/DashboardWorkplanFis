import json
from common.satconnectserver2.satlog import Logger
from .model import Get_listMenu_model, HapusRole_model, SimpanRolePage_model, SimpanRole_model, getRole_model
from common.helpers import _err
from application.auth.transaction import _group_sort_key

Log = Logger()


ADMIN_ROLE_NAMES = ('admin', 'administrator', 'fis', 'finance information system')


def getRole(dept_id):
    hasil = []
    values = {'dept_id': dept_id}
    try:
        data = getRole_model(values)
        for i in data['data']:
            x = {}
            x['kodeDept'] = i[0]
            x['namaDept'] = i[1]
            hasil.append(x)
        if dept_id == 'a':
            return hasil
        else:
            return data
    except Exception as e:
        Log.error(str(e))
        return {'status': False, 'error': ''}


def SimpanRole(txt_nama_apl, idUser, txt_kdDept, kd_page=None):
    try:
        nama = (txt_nama_apl or '').strip().upper()
        kode = (txt_kdDept or '').strip()
        if not nama:
            return _err('Nama role wajib diisi.')
        nama_admin = nama.lower() in ADMIN_ROLE_NAMES

        if kode:
            current = getRole_model({'dept_id': kode})
            if not (current.get('status') and current.get('data')):
                return _err('Role tidak ditemukan.')
            nama_lama = (current['data'][0][1] or '').strip().upper()
            if nama_lama.lower() in ADMIN_ROLE_NAMES:
                # Status admin ditentukan dari nama role, jadi nama baru harus tetap nama admin
                if not nama_admin:
                    return _err('Role admin hanya bisa diganti ke nama FIS, FINANCE INFORMATION SYSTEM, '
                                'ADMIN, atau ADMINISTRATOR supaya akses penuhnya tidak hilang.')
            elif nama_admin:
                return _err('Nama Admin/Administrator tidak boleh dipakai role lain.')
        elif nama_admin:
            return _err('Nama Admin/Administrator tidak boleh dipakai role lain.')

        return SimpanRole_model({
            'namaDept': nama,
            'nikUser':  idUser,
            'kdDept':   kode,
            'pages':    kd_page or [],  # hanya dipakai saat role baru
        })
    except Exception as e:
        Log.error(str(e))
        return _err('Terjadi kesalahan saat menyimpan role.')


def HapusRole(role_id):
    try:
        return HapusRole_model({'role_id': role_id})
    except Exception as e:
        Log.error(str(e))
        return json.dumps({'status': 'error', 'message': 'Terjadi kesalahan saat menghapus role.', 'title': 'Gagal'})


def Get_listMenu(roleId):
    menu_dict = {}
    orphan_submenus = []
    try:
        data = Get_listMenu_model({'roleId': roleId})
        if not data.get('status'):
            return {'menus': [], 'roleName': '', 'isAdminRole': False}

        # 1. Kumpulkan semua kategori Parent (parent is None)
        for i in data['data']:
            kd_page, desc_page, parent, cek, form_url = i[0], i[1], i[2], i[3], i[4]
            if parent is None:
                # Jika parent juga memiliki URL langsung (seperti Home)
                menu_dict[str(kd_page)] = {
                    "kode": str(kd_page),
                    "name": desc_page,
                    "url": form_url,
                    "cek": cek,
                    "submenus": []
                }

        # 2. Masukkan setiap submenu ke parent-nya secara dinamis
        for i in data['data']:
            kd_page, desc_page, parent, cek, form_url = i[0], i[1], i[2], i[3], i[4]
            if parent is not None:
                p_key = str(parent)
                item = {
                    "kode": str(kd_page),
                    "name": desc_page,
                    "url": form_url,
                    "cek": cek,
                }
                if p_key in menu_dict:
                    menu_dict[p_key]["submenus"].append(item)
                else:
                    orphan_submenus.append(item)

        # Jika ada parent yang berdiri sendiri tanpa anak (contoh: Home) tapi punya form_url,
        # jadikan item di dalam grup "Menu Utama" agar tetap bisa dicentang
        standalone_items = []
        final_groups = []
        for m in menu_dict.values():
            if m["submenus"]:
                final_groups.append(m)
            elif m.get("url"):
                standalone_items.append({
                    "kode": m["kode"],
                    "name": m["name"],
                    "url": m["url"],
                    "cek": m["cek"],
                    "is_standalone": True
                })

        if standalone_items:
            final_groups.insert(0, {
                "kode": "MAIN_MENU",
                "name": "Menu Utama",
                "is_virtual": True,
                "submenus": standalone_items
            })

        if orphan_submenus:
            final_groups.append({
                "kode": "OTHER_MENU",
                "name": "Menu Lainnya",
                "is_virtual": True,
                "submenus": orphan_submenus
            })
        
        final_groups.sort(
            key=lambda x: (0, '') if x.get("kode") == "MAIN_MENU" else _group_sort_key(x)
        )

        return {
            'menus': final_groups,
            'roleName': data.get('role_name', ''),
            'isAdminRole': data.get('is_admin_role', False)
        }
    except Exception as e:
        Log.error(str(e))
        return {'menus': [], 'roleName': '', 'isAdminRole': False}


def getRingkasanAksesRole(role_ids):
    """Ringkasan hak akses menu per role untuk tabel Master User: {role_id: {admin, total, menu[]}}."""
    hasil = {}
    for rid in set(str(r) for r in role_ids if r is not None):
        data = Get_listMenu(rid)
        items = [s for g in data['menus'] for s in g['submenus']]
        hasil[rid] = {
            'admin': data['isAdminRole'],
            'total': len(items),
            'menu':  [s['name'] for s in items if s['cek']],
        }
    return hasil


def TrxSimpanPageRole(txt_kd_role, idUser, kd_page):
    try:
        values = {
            'kd_role':    txt_kd_role,
            'pilihanpage': kd_page,
            'nikUser':    idUser,
        }
        return SimpanRolePage_model(values)
    except Exception as e:
        Log.error(str(e))
        return {'status': False, 'error': ''}
