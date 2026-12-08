import json
import re
from datetime import datetime
from common.satconnectserver2.satlog import Logger
from flask import flash, render_template, session, redirect, url_for
from .model import (
    Get_listMenu_model, HapusRole_model, HapusUser_model, SimpanRolePage_model, SimpanUser_model,
    get_nama_user_model, getMenu_model, getRole_model,
    SimpanRole_model, getUserAkses_model, get_pengusul_profile_model,
    getReviewPengajuan_model, getPicFis_model, getJenisAplikasi_model, SimpanReview_model,
    getDraftPengajuan_model, getMonitoringPengajuan_model,
    getDraftFiles_model, getWorkplanFile_model,
    getReviewPengajuanFile_model,
    cekPrioritasPengajuan_model, simpanDraftPengajuan_model,
    kirimDraftPengajuan_model, hapusDraftPengajuan_model, getDataMaster_model, getDashboardSummary_model,
    isAdminUser_model, getMasterKategori_model, MasterKategori_model,
    getProgressBulanan_model, simpanProgressBulanan_model, simpanDataMaster_model
)

STATUS_REVIEW = ('APPROVE', 'REVISI', 'HOLD', 'REJECT')
# Batas panjang = kolom fis_workplan_dtl tempat nilai ini disimpan (kategori, nama_aplikasi, kategori_grup)
MASTER_KATEGORI_MAX = {'jenis': 50, 'grup': 20, 'aplikasi': 150}
MASTER_KATEGORI_LABEL = {'jenis': 'Jenis Aplikasi', 'grup': 'Kategori', 'aplikasi': 'Nama Aplikasi'}
MAX_PRIORITY = 2147483647
FIXED_LOGIN_PIN = '122333'
ADMIN_ROLE_NAMES = ('admin', 'administrator')
# Batas karakter catatan progress per bulan (sesuaikan dengan tipe kolom progress_01..progress_12)
PROGRESS_MAX = 2000

Log = Logger()


def _err(message, title='Gagal'):
    return json.dumps({'status': 'error', 'message': message, 'title': title})


def isAdminUser(nik):
    nik = str(nik or '').strip()
    if not nik:
        return False
    data = isAdminUser_model({'nik': nik})
    return bool(data.get('status') and data.get('data') and data['data'][0][0])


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
    return redirect(url_for('pms_v2.main'))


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
                    "name": i[0],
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


def SimpanRole(txt_nama_apl, idUser, txt_kdDept):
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
                if nama != nama_lama:
                    return _err('Nama role Admin tidak dapat diubah.')
            elif nama_admin:
                return _err('Nama Admin/Administrator tidak boleh dipakai role lain.')
        elif nama_admin:
            return _err('Nama Admin/Administrator tidak boleh dipakai role lain.')

        return SimpanRole_model({
            'namaDept': nama,
            'nikUser':  idUser,
            'kdDept':   kode,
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


def getUserAkses(user):
    hasil = []
    values = {'user': user}
    try:
        data = getUserAkses_model(values)
        for i in data['data']:
            x = {}
            x['nikUser']  = i[0]
            x['namaUser'] = i[1]
            x['kdRole']   = i[2]
            x['namaRole'] = i[3]
            if len(i) > 5:  # hanya query daftar ('a') yang membawa jabatan & cost center
                x['jabatan']    = i[4]
                x['costCenter'] = i[5]
            hasil.append(x)
        if user == 'a':
            return hasil
        else:
            return data
    except Exception as e:
        Log.error(str(e))
        return {'status': False, 'error': ''}


def TrxSimpanUser(txt_kd_role, idUser, txt_nik):
    try:
        txt_nik = (txt_nik or '').strip()
        txt_kd_role = (txt_kd_role or '').strip()
        idUser = str(idUser or '').strip()
        if not txt_nik or not txt_kd_role:
            return _err('NIK dan role wajib diisi.')

        if not isAdminUser(idUser):
            # Non-admin: hanya boleh akun sendiri, dan role tidak boleh berubah
            # (kalau boleh, user biasa bisa menaikkan dirinya jadi Admin).
            if txt_nik != idUser:
                return _err('Anda hanya dapat mengubah akun sendiri.', 'Ditolak')
            current = getUserAkses_model({'user': idUser})
            if not (current.get('status') and current.get('data')) \
                    or str(current['data'][0][2]) != txt_kd_role:
                return _err('Perubahan role hanya dapat dilakukan oleh Admin.', 'Ditolak')

        return SimpanUser_model({
            'txt_kd_role': txt_kd_role,
            'nikUser':     idUser,
            'txt_nik':     txt_nik,
        })
    except Exception as e:
        Log.error(str(e))
        return _err('Terjadi kesalahan saat menyimpan user.')


def getReviewPengajuan():
    data = getReviewPengajuan_model()
    if not data.get('status'):
        Log.error("getReviewPengajuan: " + str(data.get('msg') or data.get('message')))
        return []
    keys = ('no', 'noFaktur', 'deskripsi', 'nikPengusul', 'namaPengusul', 'dept', 'costCenter',
            'jenisAplikasi', 'kategoriGrup', 'prioritas', 'status', 'catatan',
            'pic', 'jenisProject', 'keterangan', 'uReview', 'tglReview', 'picIt', 'programmer',
            'kapasitas', 'statusSinkronisasi', 'namaAplikasi', 'yearDev',
            'flowchartFileId', 'flowchartName', 'dataExcelFileId', 'dataExcelName')
    hasil = []
    for row in data['data']:
        x = dict(zip(keys, row))
        x['no'] = int(x['no'])
        if x['kapasitas'] is not None:  # numeric -> angka JSON; 1.0 tampil sebagai 1
            k = float(x['kapasitas'])
            x['kapasitas'] = int(k) if k.is_integer() else k
        x['status'] = x['status'] or 'PENDING'
        x['isTransferred'] = x['statusSinkronisasi'] == 'TERKIRIM'
        for key in ('flowchartFileId', 'dataExcelFileId'):
            x[key] = int(x[key]) if x[key] is not None else None
        x['flowchartName'] = x['flowchartName'] or ''
        x['dataExcelName'] = x['dataExcelName'] or ''
        hasil.append(x)
    return hasil


DOK_KEYS = ('formFmb', 'prosedur', 'package', 'uat', 'toDok', 'production', 'dummy', 'userManual')
BULAN_KEYS = ('jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec')


def _flag(v):
    return str(v).strip().upper() in ('Y', 'T', '1', 'TRUE', 'DONE', 'OK')


def _int(v):
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        return 0


def _tahun(v):
    # sr_tahun bisa bertipe angka atau teks; samakan jadi teks "2025" (tanpa ".0" / spasi)
    s = str(v).strip() if v is not None else ''
    return s[:-2] if s.endswith('.0') else s


def getDataMaster():
    data = getDataMaster_model()
    if not data.get('status'):
        Log.error("getDataMaster: " + str(data.get('msg') or data.get('message')))
        return []
    keys = (
        'no', 'deskripsi', 'dept', 'kategoriGrup', 'pic', 'jenisProject',
        'noSr', 'approvalIt', 'statusSr', 'keterangan',
        'jadwal', 'statusDev', 'targetModul', 'modulDisetujui', 'totalRealisasi'
    ) + DOK_KEYS + BULAN_KEYS + ('tahun', 'prioritas', 'jadwalMulai', 'jadwalSelesai')

    hasil = []
    for row in data['data']:
        x = dict(zip(keys, row))
        for k in ('targetModul', 'modulDisetujui') + BULAN_KEYS:
            x[k] = _int(x[k])
        x['totalRealisasi'] = sum(x[b] for b in BULAN_KEYS)
        x['tahun'] = _tahun(x['tahun'])

        # Progres (%) = total realisasi / modul disetujui.
        # None jika modul disetujui belum ada (hindari bagi nol dan 0% yang menyesatkan).
        x['progres'] = (
            round(x['totalRealisasi'] * 100 / x['modulDisetujui'])
            if x['modulDisetujui'] > 0 else None
        )

        for k in DOK_KEYS:
            x[k] = _flag(x[k])
        hasil.append(x)
    return hasil


def getProgressBulanan():
    """Catatan progress per bulan: {'<no workplan>': {'1': teks Januari, ..., '12': teks Desember}}.
    Bulan yang kosong tidak dimasukkan."""
    data = getProgressBulanan_model()
    if not data.get('status'):
        Log.error("getProgressBulanan: " + str(data.get('msg') or data.get('message')))
        return {}
    hasil = {}
    for row in data['data']:
        isi = {}
        for i in range(1, 13):          # row[1] = progress_01 (Januari) ... row[12] = progress_12 (Desember)
            v = row[i]
            if v is not None and str(v).strip():
                isi[str(i)] = str(v)
        hasil[str(int(row[0]))] = isi
    return hasil


def SimpanProgressBulanan(form, idUser):
    try:
        no = int(form.get('no'))
    except (TypeError, ValueError):
        return {'status': 'error', 'message': 'Workplan tidak valid.', 'title': 'Gagal'}
    raw = form.get('bulan')
    if not isinstance(raw, dict):
        return {'status': 'error', 'message': 'Data progress tidak valid.', 'title': 'Gagal'}
    bulan = {}
    for k in range(1, 13):
        v = raw.get(str(k))
        v = v.strip() if isinstance(v, str) else ''
        if len(v) > PROGRESS_MAX:
            return {'status': 'error',
                    'message': 'Progress bulan ke-%d maksimal %d karakter.' % (k, PROGRESS_MAX),
                    'title': 'Gagal'}
        bulan[k] = v
    return simpanProgressBulanan_model({'no': no, 'bulan': bulan, 'nik': str(idUser)})


def SimpanDataMaster(form, idUser):
    def teks(k, maks):
        v = ' '.join(str(form.get(k) or '').split()) if k != 'noted' else str(form.get(k) or '').strip()
        return v, len(v) > maks

    try:
        no = int(form.get('no'))
    except (TypeError, ValueError):
        return {'status': 'error', 'message': 'Workplan tidak valid.', 'title': 'Gagal'}

    deskripsi, bad1 = teks('deskripsi', 500)
    pic, bad2 = teks('pic', 100)
    jenis, bad3 = teks('jenisProject', 50)
    no_sr, bad4 = teks('noSr', 500)
    app_it, bad5 = teks('approvalIt', 50)
    status_sr, bad6 = teks('statusSr', 50)
    noted, bad7 = teks('noted', 2000)
    if not deskripsi:
        return {'status': 'error', 'message': 'Deskripsi aplikasi wajib diisi.', 'title': 'Gagal'}
    if any((bad1, bad2, bad3, bad4, bad5, bad6, bad7)):
        return {'status': 'error', 'message': 'Ada isian yang terlalu panjang.', 'title': 'Gagal'}

    def angka(v, label):
        v = str(v if v is not None else '').strip()
        if not v:
            return None, None
        try:
            n = float(v)
        except ValueError:
            return None, label + ' harus berupa angka.'
        if not (0 <= n <= 9999):
            return None, label + ' harus antara 0 dan 9999.'
        return int(n) if n.is_integer() else n, None

    prioritas = None
    p_raw = str(form.get('prioritas') if form.get('prioritas') is not None else '').strip()
    if p_raw:
        if not p_raw.isdigit() or not (1 <= int(p_raw) <= MAX_PRIORITY):
            return {'status': 'error', 'message': 'Prioritas harus berupa bilangan bulat positif.', 'title': 'Gagal'}
        prioritas = int(p_raw)

    kapasitas, err = angka(form.get('kapasitas'), 'Target kapasitas')
    if err:
        return {'status': 'error', 'message': err, 'title': 'Gagal'}

    raw_bulan = form.get('bulan') if isinstance(form.get('bulan'), dict) else {}
    bulan = []
    for k in range(1, 13):
        n, err = angka(raw_bulan.get(str(k)), 'Realisasi bulan ke-%d' % k)
        if err:
            return {'status': 'error', 'message': err, 'title': 'Gagal'}
        bulan.append(n)

    mulai = str(form.get('jadwalMulai') or '').strip()
    selesai = str(form.get('jadwalSelesai') or '').strip()
    if bool(mulai) != bool(selesai):
        return {'status': 'error', 'message': 'Jadwal Mulai dan Selesai harus diisi keduanya atau dikosongkan.', 'title': 'Gagal'}
    if mulai and not (re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', mulai) and re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', selesai)):
        return {'status': 'error', 'message': 'Format jadwal tidak valid.', 'title': 'Gagal'}
    if mulai and selesai < mulai:
        return {'status': 'error', 'message': 'Jadwal selesai tidak boleh sebelum jadwal mulai.', 'title': 'Gagal'}

    raw_dok = form.get('dok') if isinstance(form.get('dok'), dict) else {}
    dok = ['Y' if raw_dok.get(k) is True else None for k in DOK_KEYS]  # tidak dicentang = NULL

    return simpanDataMaster_model({
        'no': no, 'deskripsi': deskripsi, 'pic': pic or None, 'jenisProject': jenis or None,
        'prioritas': prioritas, 'noSr': no_sr or None, 'approvalIt': app_it or None,
        'statusSr': status_sr or None, 'statusSrUbah': bool(form.get('statusSrUbah')),
        'mulai': (mulai + '-01') if mulai else None,
        'selesai': (selesai + '-01') if selesai else None,
        'kapasitas': kapasitas, 'noted': noted or None, 'bulan': bulan, 'dok': dok,
    })


def _num(v):
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


DASH_KEYS = ('status', 'noSr', 'deskripsi', 'aplikasi', 'namaAplikasi', 'kategori', 'pic', 'jenis', 'dept',
             'tahun', 'mulai', 'selesai', 'target') + BULAN_KEYS + DOK_KEYS + ('catatan',)


def _status_dev(x):
    # Seperti dashboard Apps Script, tetapi realisasi penuh dicek dulu: SR selesai tanpa jadwal tetap DONE
    if x['status'] != 'APPROVE':
        return None
    if x['realisasi'] > 0 and x['realisasi'] >= x['target']:
        return 'DONE'
    return 'Progres' if x['mulai'] or x['realisasi'] > 0 else 'Belum Mulai'


def getDashboardSummary():
    data = getDashboardSummary_model()
    if not data.get('status'):
        Log.error("getDashboardSummary: " + str(data.get('msg') or data.get('message')))
        return []
    hasil = []
    for row in data['data']:
        x = dict(zip(DASH_KEYS, row))
        x['target'] = _num(x['target'])
        x['bulan'] = [_num(x.pop(b)) for b in BULAN_KEYS]
        x['realisasi'] = sum(x['bulan'])
        x['dok'] = [_flag(x.pop(k)) for k in DOK_KEYS]
        x['tahun'] = _tahun(x['tahun'])
        for k in ('noSr', 'deskripsi', 'aplikasi', 'namaAplikasi', 'kategori', 'pic', 'jenis', 'dept', 'catatan'):
            x[k] = ' '.join(str(x[k] or '').split())
        x['statusDev'] = _status_dev(x)
        hasil.append(x)
    return hasil


def getPicFis():
    data = getPicFis_model()
    return [{'nik': r[0], 'nama': r[1]} for r in data['data']] if data.get('status') else []


def getJenisAplikasi():
    data = getJenisAplikasi_model()
    return [r[0] for r in data['data']] if data.get('status') else []


def getMasterKategori():
    data = getMasterKategori_model()

    def rows(key):
        res = data.get(key) or {}
        return (res.get('data') or []) if res.get('status') else []

    return {
        'jenis':    [{'id': r[0], 'nama': r[1]} for r in rows('jenis')],
        'grup':     [{'id': r[0], 'nama': r[0]} for r in rows('grup')],
        'aplikasi': [{'id': r[0], 'nama': r[1]} for r in rows('aplikasi')],
    }


def _mk_err(message):
    return {'status': 'error', 'message': message, 'title': 'Gagal'}


def _mk_nama(v):
    # Data master yang sudah ada huruf besar semua; spasi ganda dirapikan agar "TAF  X" tidak dianggap beda dari "TAF X"
    return ' '.join(str(v or '').split()).upper()


def SimpanMasterKategori(form):
    tipe = form.get('tipe')
    if tipe not in MASTER_KATEGORI_MAX:
        return _mk_err('Jenis data tidak valid.')
    label = MASTER_KATEGORI_LABEL[tipe]
    nama = _mk_nama(form.get('nama'))
    if not nama:
        return _mk_err(label + ' wajib diisi.')
    if len(nama) > MASTER_KATEGORI_MAX[tipe]:
        return _mk_err('%s maksimal %d karakter.' % (label, MASTER_KATEGORI_MAX[tipe]))

    hasil, id_baru = MasterKategori_model(tipe, 'insert', {'nama': nama})
    if hasil == 'error':
        return _mk_err('Terjadi kesalahan saat menyimpan.')
    if hasil == 'none':
        return _mk_err('"%s" sudah ada di %s.' % (nama, label))
    return {'status': 'success', 'message': '"%s" ditambahkan ke %s.' % (nama, label), 'title': 'Berhasil',
            'id': id_baru, 'nama': nama}


def HapusMasterKategori(form):
    tipe = form.get('tipe')
    id_ = str(form.get('id') or '').strip()
    if tipe not in MASTER_KATEGORI_MAX or not id_:
        return _mk_err('Data tidak valid.')
    if tipe == 'grup':  # id Kategori = namanya sendiri
        id_ = _mk_nama(id_)
    hasil, _ = MasterKategori_model(tipe, 'delete', {'id': id_})
    if hasil == 'error':
        return _mk_err('Terjadi kesalahan saat menghapus.')
    if hasil == 'none':
        return _mk_err('Data tidak ditemukan, mungkin sudah dihapus.')
    return {'status': 'success', 'message': 'Dihapus dari ' + MASTER_KATEGORI_LABEL[tipe] + '.', 'title': 'Berhasil'}


def SimpanReview(form, idUser):
    try:
        no = int(form.get('no', ''))
    except (TypeError, ValueError):
        return {'status': 'error', 'message': 'ID pengajuan tidak valid.', 'title': 'Gagal'}

    status  = (form.get('status') or '').strip()
    catatan = (form.get('catatan') or '').strip()
    jenis   = (form.get('jenisAplikasi') or '').strip()
    grup    = (form.get('kategoriGrup') or '').strip()
    pic     = (form.get('pic') or '').strip()
    pic_it     = (form.get('picIt') or '').strip()
    programmer = (form.get('programmer') or '').strip()
    kapasitas_raw = str(form.get('kapasitas') if form.get('kapasitas') is not None else '').strip()
    jenis_project = (form.get('jenisProject') or '').strip()
    nama_aplikasi = (form.get('namaAplikasi') or '').strip()
    # Nama sistem & deskripsi pengajuan hanya dikirim kalau reviewer membuka mode ubah
    ubah_teks = 'namaSystem' in form
    nama_system = (form.get('namaSystem') or '').strip()
    deskripsi = (form.get('deskripsi') or '').strip()
    master = getMasterKategori()

    errors = []
    # Catatan selalu opsional. Approve: semua field klasifikasi wajib. Hold/Tolak: field klasifikasi boleh kosong, tapi kalau diisi tetap harus valid.
    approve = status == 'APPROVE'
    kapasitas = None
    if kapasitas_raw:
        try:
            kapasitas = float(kapasitas_raw)
        except ValueError:
            kapasitas = -1
        if not (0 < kapasitas <= 9999):
            errors.append('Kapasitas modul harus angka lebih dari 0.')
    elif approve:
        errors.append('Kapasitas modul wajib diisi.')
    if (approve or jenis_project) and jenis_project not in ('Planned', 'Unplanned'):
        errors.append('Jenis project wajib dipilih (Planned atau Unplanned).')
    if status not in STATUS_REVIEW:
        errors.append('Status keputusan wajib dipilih.')
    if (approve or grup) and grup not in [g['nama'] for g in master['grup']]:
        errors.append('Kategori wajib dipilih.')
    if (approve or nama_aplikasi) and nama_aplikasi not in [a['nama'] for a in master['aplikasi']]:
        errors.append('Nama aplikasi wajib dipilih.')
    if (approve or jenis) and jenis not in getJenisAplikasi():
        errors.append('Jenis aplikasi tidak valid.')
    if (approve or pic) and pic not in [p['nama'] for p in getPicFis()]:
        errors.append('PIC FIS tidak valid.')
    if ubah_teks and not nama_system:
        errors.append('Nama Pengajuan wajib diisi.')
    if countWords(nama_system) > 75:
        errors.append('Nama Pengajuan maksimal 75 kata.')
    if countWords(deskripsi) > 255:
        errors.append('Deskripsi maksimal 255 kata.')
    if status == 'REVISI' and not catatan:
        errors.append('Catatan wajib diisi untuk Revisi agar pengusul tahu apa yang harus diperbaiki.')
    if len(catatan) > 2000:
        errors.append('Catatan maksimal 2000 karakter.')
    if len(pic_it) > 50 or len(programmer) > 50:
        errors.append('PIC IT dan Programmer maksimal 50 karakter.')
    if errors:
        return {'status': 'error', 'message': ' '.join(errors), 'title': 'Data belum lengkap'}

    return SimpanReview_model({
        'no': no, 'status': status, 'catatan': catatan or None,
        'jenis': jenis or None, 'grup': grup or None, 'pic': pic or None, 'nikUser': idUser,
        'picIt': pic_it or None, 'programmer': programmer or None,
        'kapasitas': kapasitas, 'jenisProject': jenis_project or None, 'namaAplikasi': nama_aplikasi or None,
        'ubahTeks': ubah_teks, 'namaSystem': nama_system, 'deskripsi': deskripsi or None,
    })


def HapusUser(nik, idUser):
    try:
        nik = str(nik or '').strip()
        idUser = str(idUser or '').strip()
        if nik == idUser:
            return _err('Anda tidak dapat menghapus akun sendiri.')
        return HapusUser_model({'nik': nik, 'nikUser': idUser})
    except Exception as e:
        Log.error(str(e))
        return _err('Terjadi kesalahan saat menghapus akun.')


def getnamaKar(user):
    values = {'nik': user}
    try:
        return get_nama_user_model(values)
    except Exception as e:
        Log.error(str(e))
        return {'status': False, 'error': ''}


def getPengusulProfile(nik):
    try:
        return get_pengusul_profile_model({'nik': nik})
    except Exception as e:
        Log.error(str(e))
        return {'status': False, 'message': 'Failed to retrieve data'}


def getDraftPengajuan(nik, revisi=False):
    # revisi=True ikut mengambil pengajuan berstatus REVISI (dipakai saat kirim ulang)
    data = getDraftPengajuan_model({'nik': nik, 'revisi': revisi})
    if not data.get('status'):
        Log.error("getDraftPengajuan: " + str(data.get('msg') or data.get('message')))
        return []
    keys = ('no', 'noFaktur', 'namaSystem', 'namaPengusul', 'costCenter', 'prioritas',
            'tglInput', 'nikPengusul', 'departemen', 'deskripsi', 'legacyDokumen', 'yearDev')
    hasil = []
    for row in data['data']:
        item = dict(zip(keys, row))
        item['no'] = int(item['no'])
        item['prioritas'] = int(item['prioritas']) if item['prioritas'] is not None else None
        item['tglInput'] = str(item['tglInput']) if item['tglInput'] else ''
        item['flowchartName'] = ''
        item['dataExcelName'] = ''
        item['dokumen'] = ''
        hasil.append(item)

    files = getDraftFiles_model({'nik': nik, 'revisi': revisi})
    if not files.get('status'):
        Log.error("getDraftPengajuan files: " + str(files.get('msg') or files.get('message')))
        return []
    drafts_by_id = {item['no']: item for item in hasil}
    for file_id, pengajuan_id, kategori, nama_file in files['data']:
        item = drafts_by_id.get(int(pengajuan_id))
        if not item:
            continue
        if kategori == 'FLOWCHART':
            item['flowchartName'] = nama_file
            item['flowchartFileId'] = int(file_id)
        elif kategori == 'DATA_PENDUKUNG':
            item['dataExcelName'] = nama_file
            item['dataExcelFileId'] = int(file_id)
    for item in hasil:
        item['dokumen'] = '; '.join(
            name for name in (item['flowchartName'], item['dataExcelName']) if name
        )
    return hasil


def getMonitoringPengajuan(nik):
    data = getMonitoringPengajuan_model({'nik': nik})
    if not data.get('status'):
        Log.error("getMonitoringPengajuan: " + str(data.get('msg') or data.get('message')))
        return []

    keys = (
        'no', 'noFaktur', 'namaSystem', 'deskripsi', 'namaPengusul', 'statusReview',
        'catatanReview', 'prioritas', 'legacyDokumen',
        'flowchartFileId', 'flowchartName', 'dataExcelFileId', 'dataExcelName',
        'yearDev', 'tglReview',
    )
    status_map = {
        'APPROVE': 'APPROVED',
        'REVISI': 'REVISI',
        'HOLD': 'HOLD',
        'REJECT': 'REJECTED',
    }
    hasil = []
    for row in data['data']:
        item = dict(zip(keys, row))
        item['no'] = int(item['no'])
        item['prioritas'] = int(item['prioritas']) if item['prioritas'] is not None else None
        item['status'] = status_map.get(
            (item['statusReview'] or '').strip().upper(),
            'PENDING',
        )
        item['flowchartFileId'] = (
            int(item['flowchartFileId']) if item['flowchartFileId'] is not None else None
        )
        item['dataExcelFileId'] = (
            int(item['dataExcelFileId']) if item['dataExcelFileId'] is not None else None
        )
        item['flowchartName'] = item['flowchartName'] or ''
        item['dataExcelName'] = item['dataExcelName'] or ''
        item['tglReview'] = str(item['tglReview']) if item['tglReview'] else ''
        item['dokumen'] = '; '.join(
            name for name in (item['flowchartName'], item['dataExcelName']) if name
        )
        hasil.append(item)
    return hasil


def getWorkplanFile(file_id, nik):
    try:
        file_id = int(file_id)
    except (TypeError, ValueError):
        return {'status': 'not_found'}

    data = getWorkplanFile_model({'id': file_id, 'nik': nik})
    if not data.get('status'):
        Log.error("getWorkplanFile: " + str(data.get('msg') or data.get('message')))
        return {'status': 'error', 'message': 'Gagal mengambil file dari database.'}
    if not data.get('data'):
        return {'status': 'not_found'}
    return {
        'status': 'success',
        'nama': data['data'][0][0],
        'isi': data['data'][0][1],
    }


def getReviewPengajuanFile(file_id):
    try:
        file_id = int(file_id)
    except (TypeError, ValueError):
        return {'status': 'not_found'}

    data = getReviewPengajuanFile_model({'id': file_id})
    if not data.get('status'):
        Log.error("getReviewPengajuanFile: " + str(data.get('msg') or data.get('message')))
        return {'status': 'error', 'message': 'Gagal mengambil dokumen pengajuan.'}
    if not data.get('data'):
        return {'status': 'not_found'}
    return {
        'status': 'success',
        'nama': data['data'][0][0],
        'isi': data['data'][0][1],
    }


def cekPrioritasPengajuan(prioritas, no, nik):
    if isinstance(prioritas, bool) or (
        isinstance(prioritas, float) and not prioritas.is_integer()
    ):
        return {'status': 'error', 'message': 'Prioritas harus berupa bilangan bulat positif.'}
    try:
        prioritas = int(prioritas)
    except (TypeError, ValueError):
        return {'status': 'error', 'message': 'Prioritas harus berupa bilangan bulat positif.'}
    if prioritas < 1 or prioritas > MAX_PRIORITY:
        return {'status': 'error', 'message': 'Prioritas harus berupa bilangan bulat positif.'}

    try:
        no = int(no) if no not in (None, '') else None
    except (TypeError, ValueError):
        return {'status': 'error', 'message': 'Draft tidak valid.'}

    profile = getPengusulProfile(nik)
    if not profile.get('status'):
        return {'status': 'error', 'message': 'Data Cost Center tidak ditemukan.'}
    cost_center = (profile.get('costCenter') or '').strip()
    if not cost_center:
        return {'status': 'error', 'message': 'Cost Center belum tersedia pada data karyawan.'}

    data = cekPrioritasPengajuan_model({
        'costCenter': cost_center,
        'prioritas': prioritas,
        'no': no,
        'nik': nik,
    })
    if not data.get('status') or not data.get('data'):
        Log.error("cekPrioritasPengajuan: " + str(data.get('msg') or data.get('message')))
        return {'status': 'error', 'message': 'Gagal memeriksa prioritas.'}

    available = not data['data'][0][0]
    return {
        'status': 'success',
        'available': available,
        'message': (
            'Prioritas tersedia untuk Cost Center {}.'.format(cost_center)
            if available else
            'Prioritas {} sudah digunakan pada Cost Center {}.'.format(prioritas, cost_center)
        ),
    }


def countWords(value):
    return len((value or '').strip().split()) if (value or '').strip() else 0


def simpanDraftPengajuan(form, nik):
    namaSystem = (form.get('namaSystem') or '').strip()
    deskripsi = (form.get('deskripsi') or '').strip()
    nama = (form.get('nama') or '').strip()
    prioritas = form.get('prioritas')
    year_dev_raw = str(form.get('tahunDev') or '').strip()
    costCenter = (form.get('costCenter') or '').strip()
    departemen = (form.get('departemen') or '').strip()
    files = form.get('files') or {}
    no = form.get('no')

    if len(nama) == 0:
        return {'status': 'error', 'message': 'Nama pengusul tidak tersedia.', 'title': 'Gagal'}
    if not namaSystem:
        return {'status': 'error', 'message': 'Nama Pengajuan wajib diisi.', 'title': 'Gagal'}
    if countWords(namaSystem) > 75:
        return {'status': 'error', 'message': 'Nama Pengajuan maksimal 75 kata.', 'title': 'Gagal'}
    if countWords(deskripsi) > 255:
        return {'status': 'error', 'message': 'Deskripsi maksimal 255 kata.', 'title': 'Gagal'}
    if year_dev_raw and year_dev_raw not in ('2026', '2027', '2028', '2029'):
        return {'status': 'error', 'message': 'Tahun Dev harus dipilih antara 2026 dan 2029.', 'title': 'Gagal'}
    year_dev = int(year_dev_raw) if year_dev_raw else None
    if isinstance(prioritas, bool) or (
        isinstance(prioritas, float) and not prioritas.is_integer()
    ):
        return {
            'status': 'error',
            'message': 'Prioritas harus berupa bilangan bulat positif.',
            'title': 'Gagal',
        }
    try:
        prioritas = int(prioritas) if prioritas not in (None, '') else None
    except (TypeError, ValueError):
        return {
            'status': 'error',
            'message': 'Prioritas harus berupa bilangan bulat positif.',
            'title': 'Gagal',
        }
    if prioritas is not None and (prioritas < 1 or prioritas > MAX_PRIORITY):
        return {
            'status': 'error',
            'message': 'Prioritas harus berupa bilangan bulat positif.',
            'title': 'Gagal',
        }

    try:
        no = int(no) if no not in (None, '') else None
    except (TypeError, ValueError):
        no = None

    profile = getPengusulProfile(nik)
    if not profile.get('status'):
        return {'status': 'error', 'message': 'Data pengusul tidak ditemukan.', 'title': 'Gagal'}
    costCenter = (profile.get('costCenter') or '').strip()
    departemen = (profile.get('jabatan') or '').strip()
    if not costCenter:
        return {'status': 'error', 'message': 'Cost Center belum tersedia pada data karyawan.', 'title': 'Gagal'}

    return simpanDraftPengajuan_model({
        'no': no, 'namaSystem': namaSystem, 'deskripsi': deskripsi or None, 'prioritas': prioritas,
        'nama': nama, 'nik': nik, 'dept': departemen or None,
        'costCenter': costCenter or None, 'files': files,
        'tahunDev': year_dev,
        'tahunFaktur': datetime.now().year,
    })


def kirimDraftPengajuan(no, nik):
    try:
        no = int(no)
    except (TypeError, ValueError):
        return {'status': 'error', 'message': 'ID draft tidak valid.', 'title': 'Gagal'}
    draft = next((item for item in getDraftPengajuan(nik, revisi=True) if item['no'] == no), None)
    if not draft:
        return {'status': 'error', 'message': 'Draft tidak ditemukan.', 'title': 'Gagal'}
    if draft.get('prioritas') is not None and draft['prioritas'] > 0:
        priority_check = cekPrioritasPengajuan(draft.get('prioritas'), no, nik)
        if priority_check.get('status') != 'success':
            return {'status': 'error', 'message': priority_check['message'], 'title': 'Gagal'}
        if not priority_check['available']:
            return {
                'status': 'error',
                'message': priority_check['message'],
                'title': 'Prioritas sudah digunakan',
            }
    missing = []
    if not draft.get('namaSystem'):
        missing.append('Nama sistem')
    if not draft.get('deskripsi'):
        missing.append('Deskripsi')
    if draft.get('prioritas') is None or draft['prioritas'] < 1:
        missing.append('Prioritas berupa bilangan bulat positif')
    if draft.get('yearDev') is None:
        missing.append('Tahun Dev')
    if not draft.get('flowchartName'):
        missing.append('Flowchart')
    if not draft.get('dataExcelName'):
        missing.append('Data Pendukung')
    if missing:
        return {
            'status': 'error',
            'message': 'Draft belum lengkap: ' + ', '.join(missing) + '.',
            'title': 'Belum siap dikirim',
        }
    return kirimDraftPengajuan_model({'no': no, 'nik': nik})


def hapusDraftPengajuan(no, nik):
    try:
        no = int(no)
    except (TypeError, ValueError):
        return {'status': 'error', 'message': 'ID draft tidak valid.', 'title': 'Gagal'}
    return hapusDraftPengajuan_model({'no': no, 'nik': nik})