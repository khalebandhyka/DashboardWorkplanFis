from datetime import timedelta
from flask import Flask, jsonify
from common.satconnectserver2.satlog import Logger
from application.homepage.views import dashboard_ap
from context_processor.menu_context import inject_menus

Log = Logger()
app = Flask(__name__)

app.register_blueprint(dashboard_ap)

app.secret_key = 'M5rpm$v2.25'
app.permanent_session_lifetime = timedelta(minutes=10)
app.context_processor(inject_menus)

if __name__ == "__main__":
    app.run(port=8080, debug=True)
    # app.run(host='0.0.0.0', port=8080, debug=True)

@app.errorhandler(400)
def bad_request(e):
    return jsonify({
        'status': 'F',
        'data' : [],
        'msg': 'Server tidak dapat memproses permintaan dari client karena terdapat kesalahan pada permintaan'
    }), 400

@app.errorhandler(403)
def forbidden(e):
    return jsonify({
        'status': 'F',
        'data' : [],
        'msg': 'Server menolak permintaan dari client karena client tidak memiliki akses yang diizinkan ke konten yang diminta'
    }), 403

@app.errorhandler(404)
def page_not_found(e):
    return jsonify({
        'status': 'F',
        'data' : [],
        'msg': 'Server tidak dapat menemukan konten yang diminta oleh client'
    }), 404

@app.errorhandler(405)
def method_not_allowed(e):
    return jsonify({
        'status': 'F',
        'data' : [],
        'msg': 'Server tidak dapat memproses permintaan dari client karena metode yang digunakan tidak diizinkan'
    }), 405

@app.errorhandler(408)
def request_timeout(e):
    return jsonify({
        'status': 'F',
        'data' : [],
        'msg': 'Server tidak dapat memproses permintaan dari client karena waktu permintaan telah habis'
    }), 408

@app.errorhandler(413)
def request_entity_too_large(e):
    return jsonify({
        'status': 'F',
        'data' : [],
        'msg': 'Server tidak dapat memproses permintaan karena terlalu besar untuk server tangani'
    }), 413

@app.errorhandler(415)
def request_not_supported(e):
    return jsonify({
        'status': 'F',
        'data' : [],
        'msg': 'Tipe media tidak didukung'
    }), 415

@app.errorhandler(429)
def request_too_many(e):
    return jsonify({
        'status': 'F',
        'data' : [],
        'msg': 'Server menolak permintaan dari client karena terlalu banyak permintaan yang dilakukan dalam waktu yang singkat'
    }), 429

@app.errorhandler(500)
def internal_server_error(e):
    return jsonify({
        'status': 'F',
        'data' : [],
        'msg': 'Server mengalami kesalahan saat memproses permintaan dari client'
    }), 500
