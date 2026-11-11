from flask import session
from application.homepage import transaction

def inject_menus():
    menus = []
    if "nik_portal" in session:
        idUser = session["nik_portal"]
        menus = transaction.getMenu(idUser)
        # print(menus)
    return dict(menus=menus)