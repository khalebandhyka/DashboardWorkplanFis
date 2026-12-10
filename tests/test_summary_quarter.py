import unittest
from unittest.mock import patch

from application.summary_quarter import transaction


def make_row(target, months):
    # Urutan kolom sama dengan SELECT di getSummaryMonthly_model: 14 kolom info, 8 dokumen, 12 bulan, tahun, prioritas
    info = [1, 'APP', 'Deskripsi', '', '', 'PIC', 'New', '', 'T', 'APPROVE', '', None, 'N', target]
    return info + ['N'] * 8 + list(months) + ['2026', 3]


class SummaryQuarterTests(unittest.TestCase):
    def quarter(self, target, months):
        data = {'status': True, 'data': [make_row(target, months)]}
        with patch('application.summary_monthly.transaction.getSummaryMonthly_model', return_value=data):
            return transaction.getSummaryQuarter()[0]

    def test_quarter_is_cumulative_from_january(self):
        x = self.quarter(10, [1, 1, 1, 2, 0, 0, 0, 0, 3, 0, 0, 2])
        self.assertEqual(x['q'], [3, 5, 8, 10])
        self.assertEqual(x['q'][3], x['totalRealisasi'])
        self.assertEqual(x['qPct'], [30.0, 50.0, 80.0, 100.0])
        self.assertEqual(x['qPctClass'], ['plow', 'pmid', 'pmid', 'p100'])
        self.assertEqual(x['prioritas'], 3)

    def test_no_target_gives_no_percentage(self):
        x = self.quarter(0, [0.1, 0.2] + [0] * 10)
        self.assertEqual(x['q'], [0.3, 0.3, 0.3, 0.3])
        self.assertEqual(x['qPct'], [None] * 4)
        self.assertEqual(x['qPctClass'], ['pn'] * 4)


if __name__ == '__main__':
    unittest.main()
