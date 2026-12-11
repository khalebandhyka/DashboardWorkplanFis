import unittest
from unittest.mock import patch

from flask import Flask, jsonify, Response

from application.activity_log import model
from application.activity_log.views import activity_log_bp


class ActivityLogTests(unittest.TestCase):
    def make_app(self, testing=True):
        app = Flask(__name__, template_folder='../templates')
        app.secret_key = 'test-secret'
        app.testing = testing
        app.register_blueprint(activity_log_bp)
        return app

    def test_log_page_uses_admin_guard_and_renders_results(self):
        app = self.make_app()
        with patch('common.decorators.transaction.isAdminUser', return_value=True), \
                patch('application.activity_log.views.model.get_activity_logs',
                      return_value=([], 0, [], None)) as fetch:
            with app.test_client() as client:
                with client.session_transaction() as user_session:
                    user_session['nik_portal'] = '1234567890'
                response = client.get('/log-aktivitas/?per_page=25')

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Log Aktivitas', response.data)
        fetch.assert_called_once_with(
            {'q': '', 'kategori': '', 'dari': '', 'sampai': ''}, 1, 25
        )

    def test_invalid_date_is_reported_without_querying_database(self):
        app = self.make_app()
        with patch('common.decorators.transaction.isAdminUser', return_value=True), \
                patch('application.activity_log.views.model.get_activity_logs') as fetch:
            with app.test_client() as client:
                with client.session_transaction() as user_session:
                    user_session['nik_portal'] = '1234567890'
                response = client.get('/log-aktivitas/?dari=not-a-date')

        self.assertEqual(response.status_code, 200)
        self.assertIn('Tanggal filter tidak valid.'.encode(), response.data)
        fetch.assert_not_called()

    def test_post_activity_does_not_store_form_values(self):
        app = self.make_app(testing=False)
        app.add_url_rule(
            '/sample-change',
            endpoint='sample.change',
            view_func=lambda: jsonify({'status': 'success'}),
            methods=['POST'],
        )
        with patch('application.activity_log.views.model.record_activity') as record:
            with app.test_client() as client:
                with client.session_transaction() as user_session:
                    user_session['nik_portal'] = '1234567890'
                    user_session['nama'] = 'Test User'
                    user_session['role'] = 'Administrator'
                response = client.post(
                    '/sample-change',
                    data={'password': 'must-not-be-recorded'},
                )

        self.assertEqual(response.status_code, 200)
        record.assert_called_once()
        values = record.call_args.args[0]
        self.assertEqual(values['kategori'], 'UBAH_DATA')
        self.assertEqual(values['nik'], '1234567890')
        self.assertEqual(values['user_level'], 'Administrator')
        self.assertEqual(values['detail'], '')
        self.assertNotIn('password', repr(values))
        self.assertNotIn('must-not-be-recorded', repr(values))

    def test_file_view_is_recorded_as_view_activity(self):
        app = self.make_app(testing=False)
        app.add_url_rule(
            '/sample-file',
            endpoint='pengajuan.bukaFilePengajuan',
            view_func=lambda: Response(b'pdf', mimetype='application/pdf'),
        )
        with patch('application.activity_log.views.model.record_activity') as record:
            with app.test_client() as client:
                with client.session_transaction() as user_session:
                    user_session['nik_portal'] = '1234567890'
                response = client.get('/sample-file')

        self.assertEqual(response.status_code, 200)
        values = record.call_args.args[0]
        self.assertEqual(values['kategori'], 'LIHAT_DATA')
        self.assertEqual(values['aksi'], 'Membuka file pengajuan')


if __name__ == '__main__':
    unittest.main()
