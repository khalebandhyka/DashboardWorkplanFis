from application.summary_monthly.transaction import (
    BULAN_KEYS, _angka, _kelas_persen, _persen, getSummaryMonthly
)


def getSummaryQuarter(costCenter=None):
    """Data Summary Monthly ditambah realisasi kumulatif per quarter (YTD), seperti dashboard Apps Script:
    Q1 = Jan-Mar, Q2 = Jan-Jun, Q3 = Jan-Sep, Q4 = Jan-Des (= Total Realisasi YTD)."""
    data = getSummaryMonthly(costCenter)
    for x in data:
        bulan = [x[b] for b in BULAN_KEYS]
        x['q'] = [_angka(round(sum(bulan[:3 * (i + 1)]), 2)) for i in range(4)]
        x['qPct'] = [_persen(m, x['target']) for m in x['q']]
        x['qPctClass'] = [_kelas_persen(p) for p in x['qPct']]
    return data
