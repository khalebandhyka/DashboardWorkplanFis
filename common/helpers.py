"""Helper yang dipakai lebih dari satu fitur."""
import json


def _err(message, title='Gagal'):
    return json.dumps({'status': 'error', 'message': message, 'title': title})


MAX_PRIORITY = 2147483647


def countWords(value):
    return len((value or '').strip().split()) if (value or '').strip() else 0
