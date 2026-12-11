from flask import session
from application.auth import transaction

def inject_menus():
    menus = []
    is_admin = False
    if "nik_portal" in session:
        idUser = session["nik_portal"]
        menus = transaction.getMenu(idUser)
        is_admin = transaction.isAdminUser(idUser)
        # print(menus)
    return dict(menus=menus, is_admin=is_admin)