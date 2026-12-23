"""Refresh public aggregate snapshots; generation itself works offline.
Requires requests. Refreshing changes the source snapshot and therefore generated data.
"""
import csv
import io
import json
from pathlib import Path
import zipfile
import requests

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'source_data'
API = 'https://services1.arcgis.com/UWYHeuuJISiGmgXx/ArcGIS/rest/services/NIBRS_GroupA_Crime_Data/FeatureServer/0'
PAGES = {
    'bpd_open_data': 'https://www.baltimorepolice.org/crime-stats/open-data',
    'maryland_about': 'https://www.mdcourts.gov/dashboard/about',
    'bjs_scps': 'https://bjs.ojp.gov/data-collection/state-court-processing-statistics-scps-and-national-pretrial-reporting-program-nprp',
    'bjs_case_processing': 'https://bjs.ojp.gov/topics/courts/case-processing',
}


# this function is meant to calculate distirbutions from saved aggregates
def derive():
    """Calculate distributions from saved aggregates and published table cells."""
    raw = json.loads((DEST / 'bpd_2024_counts.json').read_text())['response']
    assert not raw.get('exceededTransferLimit') and 'error' not in raw
    joint = []
    for f in raw['features']:
        a = f['attributes']
        joint.append({'offense': ((a['Description'] or '').strip() or 'Unknown'),
                      'district': ((a['New_District'] or '').strip() or 'Unknown'),
                      'count': a['record_count']})
    total = sum(x['count'] for x in joint)
    assert total == json.loads((DEST / 'bpd_2024_total.json').read_text())['response']['count']
    with zipfile.ZipFile(DEST / 'fdluc09.zip') as z:
        for name in ['fdluc09t20.csv', 'fdluc09t21.csv']:
            (DEST / name).write_bytes(z.read(name))
    def all_offenses(name):
        return next(r for r in csv.reader(io.StringIO((DEST / name).read_text(encoding='cp1252')))
                    if len(r) > 1 and r[1] == 'All offenses')
    timing = all_offenses('fdluc09t20.csv')
    outcomes = all_offenses('fdluc09t21.csv')
    cumulative = [int(timing[i]) for i in (4, 6, 8, 10, 12)]
    weights = [cumulative[0]] + [b-a for a,b in zip(cumulative, cumulative[1:])] + [100-cumulative[-1]]
    distribution = {
        'police_population': '2024 API records, not deduplicated incidents or court cases',
        'police_record_count': total, 'police_joint': joint,
        'scps_2009_arrest_to_adjudication': {'cumulative_percent': cumulative,
             'day_bounds': [[3,7],[8,30],[31,90],[91,180],[181,365],None], 'weights': weights,
             'note': 'First bin simulated as 3-7 days; last bin represented as pending. Within-bin uniform draws are assumptions.'},
        'scps_2009_closed_outcome_weights': dict(zip(
            ['Convicted','Dismissed','Not guilty','Diversion'], [int(outcomes[i]) for i in (3,21,23,25)])),
        'cjssc_2005_trial_claim_percent': {'Tort':61,'Contract':33,'Real property':6},
        'cjssc_source': PAGES['bjs_case_processing'],
        'cjssc_extraction': 'Published FAQ: types of general civil cases disposed of by bench or jury trial; used ONLY for synthetic civil judgments.'
    }
    (DEST / 'distributions.json').write_text(json.dumps(distribution, indent=2)+'\n')
    return distribution


# we need to download all the data
def download():
    DEST.mkdir(parents=True, exist_ok=True)
    log = []
    def get(name, url, params=None):
        r = requests.get(url, params=params, timeout=60)
        log.append({'file': name, 'url': r.url, 'status': r.status_code})
        (DEST / name).write_bytes(r.content)
        r.raise_for_status()
        return r
    for name,url in PAGES.items():
        try:
            get(name+'.html',url)
        except requests.RequestException:
            pass
    try:
        get('maryland_circuit_download.txt','https://www.mdcourts.gov/sites/default/files/import/dashboard/files/CC_FD_ByCaseType.csv')
    except requests.RequestException:
        pass
    get('bpd_metadata.json',API,{'f':'pjson'})
    where = "CrimeDateTime >= TIMESTAMP '2024-01-01 00:00:00' AND CrimeDateTime < TIMESTAMP '2025-01-01 00:00:00'"
    for name,extra in [('bpd_2024_counts',{'groupByFieldsForStatistics':'Description,New_District',
            'outStatistics':json.dumps([{'statisticType':'count','onStatisticField':'RowID','outStatisticFieldName':'record_count'}]),
            'returnGeometry':'false','orderByFields':'Description,New_District'}),
            ('bpd_2024_total',{'returnCountOnly':'true'})]:
        r = get(name+'.json',API+'/query',dict(f='json',where=where,**extra))
        (DEST / (name+'.json')).write_text(json.dumps({'url':r.url,'response':r.json()},indent=2)+'\n')
    get('fdluc09.pdf','https://bjs.ojp.gov/content/pub/pdf/fdluc09.pdf')
    get('fdluc09.zip','https://bjs.ojp.gov/content/pub/sheets/fdluc09.zip')
    from datetime import datetime, timezone
    (DEST / 'access_log.json').write_text(json.dumps({'retrieved_at':datetime.now(timezone.utc).isoformat(),'requests':log},indent=2)+'\n')
    derive()


if __name__ == '__main__':
    import sys
    if '--derive-only' in sys.argv:
        derive()
    else:
        download()
