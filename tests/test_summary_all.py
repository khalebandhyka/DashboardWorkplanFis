import unittest
from unittest.mock import patch

from application.summary_all import transaction
from main import app


def make_record(year, category, application, approval, department, pic, target, months, legacy_category=''):
    month_values = list(months) + [0] * (12 - len(months))
    return transaction._normalize_record(
        [year, category, application, legacy_category, approval, department, pic, target] + month_values
    )


class SummaryAllTests(unittest.TestCase):
    def setUp(self):
        self.records = [
            make_record(
                '2026', 'MSM', '', 'Disetujui', 'ACCOUNT PAYABLE',
                'HERUL SANJAYA', 4, [1, 1, 1, 1],
            ),
            make_record(
                '2026', 'Aplikasi Core', 'B2B', 'NOK', 'ACCOUNT PAYABLE',
                'HERUL SANJAYA', 2, [],
            ),
            make_record(
                '2026', 'Aplikasi Core', 'BST', 'Disetujui', 'ACCOUNT RECEIVABLE',
                'JOSHUA KRISTIAN WIJAKSONO', 3, [1],
            ),
            make_record(
                '2027', 'DIVISIONAL', '', 'APPROVE', 'TAX',
                'RICKY ALEXANDER BIANCO', 2, [2],
            ),
        ]
        self.filters = {key: '' for key in transaction.FILTER_CHOICES}

    def test_builds_counts_and_module_percentages_from_approved_rows(self):
        result = transaction.buildSummaryAll(self.records, self.filters)
        total = result['rows'][-1]

        self.assertEqual(total['submitted_sr'], 4)
        self.assertEqual(total['target_modules'], 11)
        self.assertEqual(total['approved_sr'], 3)
        self.assertEqual(total['approved_sr_percentage'], 75)
        self.assertEqual(total['approved_modules'], 9)
        self.assertAlmostEqual(total['monthly_percentages'][0], 44.44)
        self.assertAlmostEqual(total['ytd_percentage'], 77.78)

    def test_filters_by_year_category_and_derived_development_status(self):
        filters = dict(self.filters, year='2026', category='Aplikasi Core', status_dev='Progress')
        result = transaction.buildSummaryAll(self.records, filters)
        total = result['rows'][-1]

        self.assertEqual(result['filtered_count'], 1)
        self.assertEqual(total['submitted_sr'], 1)
        self.assertEqual(total['approved_sr'], 1)
        self.assertEqual(total['approved_modules'], 3)

    def test_approval_filter_keeps_nok_out_of_approved_module_totals(self):
        filters = dict(self.filters, status_approval='nok')
        result = transaction.buildSummaryAll(self.records, filters)
        total = result['rows'][-1]

        self.assertEqual(result['filtered_count'], 1)
        self.assertEqual(total['submitted_sr'], 1)
        self.assertEqual(total['approved_sr'], 0)
        self.assertEqual(total['approved_modules'], 0)

    def test_parses_only_supported_filter_values(self):
        with self.assertRaises(ValueError):
            transaction.parseFilters({'year': '2029; DROP TABLE fis_workplan_dtl'})

    def test_legacy_rows_are_classified_and_blank_status_counts_as_approved(self):
        records = [
            make_record(
                '2026', '', '', '', 'ACCOUNT PAYABLE',
                'HERUL SANJAYA', 3, [1, 1, 0], legacy_category='MSM',
            ),
            make_record(
                '2026', '', '', '', 'TAX',
                'RICKY ALEXANDER BIANCO', 2, [1, 0, 0], legacy_category='DIVISIONAL',
            ),
            make_record(
                '2026', '', '', '', 'FIN PLAN',
                'JOSHUA KRISTIAN WIJAKSONO', 4, [1, 1, 0], legacy_category='TAF REGULER',
            ),
            make_record(
                '2026', 'Aplikasi Core', 'DASHBOARD TAX', 'APPROVE', 'TAX',
                'RICKY ALEXANDER BIANCO', 5, [1, 0, 0], legacy_category='DIVISIONAL',
            ),
            make_record(
                '2026', '', '', '', 'ACCOUNT PAYABLE',
                'HERUL SANJAYA', 1, [0],
            ),
        ]
        result = transaction.buildSummaryAll(records, self.filters)
        rows = {row['label']: row for row in result['rows']}
        total = rows['TOTAL KESELURUHAN']
        application_rows = [
            row for row in result['rows']
            if row['type'] == 'application'
        ]

        self.assertEqual(total['submitted_sr'], 5)
        self.assertEqual(total['approved_sr'], 5)
        self.assertEqual(total['target_modules'], 15)
        self.assertEqual(total['approved_modules'], 15)
        self.assertEqual(total['ytd_percentage'], 40)
        self.assertEqual(
            rows['ATAS PROJECT MSM']['target_modules']
            + rows['ATAS PROJECT NON MSM']['target_modules']
            + rows['TOTAL PENYAMAAN APLIKASI CORE']['target_modules']
            + rows['KATEGORI LAIN / BELUM TERKLASIFIKASI']['target_modules'],
            total['target_modules'],
        )
        self.assertEqual(
            sum(row['target_modules'] for row in application_rows),
            rows['TOTAL PENYAMAAN APLIKASI CORE']['target_modules'],
        )
        self.assertIn('- DASHBOARD TAX', [row['label'] for row in application_rows])
        self.assertIn('DASHBOARD TAX', result['applications'])
        self.assertEqual(
            transaction.parseFilters({'application': 'DASHBOARD TAX'})['application'],
            'DASHBOARD TAX',
        )

    def test_summary_all_route_renders_filters_and_table(self):
        summary = transaction.buildSummaryAll([], self.filters)
        summary.update({'status': True, 'record_count': 0})
        client = app.test_client()
        with patch('application.auth.transaction.getMenu', return_value=[]), \
                patch('application.auth.transaction.getMenuDet', return_value=['/summary-all/']), \
                patch('application.summary_all.views.transaction.getSummaryAll', return_value=summary) as get_summary:
            with client.session_transaction() as session:
                session['nik_portal'] = 'test-user'

            response = client.get('/summary-all/?year=2026')

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'SUMMARY DEVELOPMENT TAHUN <span>2026</span>', response.data)
        self.assertIn(b'YTD 2026', response.data)
        get_summary.assert_called_once_with(dict(self.filters, year='2026'))


if __name__ == '__main__':
    unittest.main()
