from flask import flash, redirect, render_template, request, Blueprint, session, url_for
from common.decorators import login_required
from . import transaction

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
@login_required
def main():
    if 'nik_portal' in session:
        return render_template('home.html')
    return render_template('login.html')


@auth_bp.route('/login', methods=['POST', 'GET'])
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
        return redirect(url_for('auth.main'))
    return render_template('login.html')


@auth_bp.route('/logout/', methods=['POST', 'GET'])
def user_logout():
    session.clear()
    return redirect(url_for('auth.ceklogin'))
