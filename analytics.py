"""Streamlit analytical views. Load the companion SQL file from sql/."""
from pathlib import Path
import re

import pandas as pd
import plotly.express as px
import streamlit as st

from database import query


_CATEGORIES = {
    'Judicial processing': {'A01': 'Processing duration', 'A06': 'Complexity and duration'},
    'Forensic evidence': {'A03': 'Laboratory exclusions', 'A04': 'Custody documentation',
                         'A07': 'Recorded witness conflicts', 'A11': 'Expert conclusion text'},
    'Criminal outcomes': {'A02': 'Case dispositions', 'A09': 'Suppression motions'},
    'Civil litigation': {'A05': 'Requested and awarded damages'},
    'Appeals and related proceedings': {'A10': 'Appeal outcomes', 'A08': 'Shared evidence'},
}
_NOTES = {
    'A01': 'Days from filing to disposition; missing or reversed dates are excluded from duration statistics. Cases can appear in several offense categories.',
    'A02': 'One observation per criminal case. Not recorded does not necessarily mean pending. Percentages use all cases in each jurisdiction.',
    'A03': 'One evidence-case pair per laboratory/examination type, among pairs with an admissibility record. Ever excluded is not a latest or final ruling; laboratory association does not establish responsibility.',
    'A04': 'Documentation flags are screening indicators, not proven custody breaks. No custody records is a separate group. Percentages use evidence-case pairs with admissibility records.',
    'A05': 'Means use the same claims with all damage components recorded and nonnegative. Unknown awards are not zero. Currency is not stored in the schema.',
    'A06': 'Each point is a case with valid filing-to-disposition dates. Counts describe all recorded activity; longer cases may accumulate more activity. Correlation is descriptive, not causal.',
    'A07': 'Denominator: criminal cases with at least two distinct witnesses for the same known event. Only explicitly recorded conflicts count; reversed statement pairs are deduplicated.',
    'A08': 'Each unordered related case pair appears once, including pairs with no shared evidence. Both cases must satisfy filters. Appeals have no separate evidence-use link.',
    'A09': 'One observation per suppression motion, including motions without evidence links. Evidence links are not unique evidence items across motions. Rulings and scope retain recorded labels.',
    'A10': 'One observation per appeal; repeat appeals count separately. Filters refer to the original case filing date and jurisdiction. Original-case counts are not additive across outcomes.',
    'A11': 'Compares distinct prosecution/defense experts linked to the same evidence in the same case. Different nonempty text is not proof of contradictory scientific conclusions.',
}


def _load_queries():
    source = (Path(__file__).resolve().parent / 'sql/Judicial_Proceedings_Analytics.sql').read_text(encoding='utf-8')
    blocks = re.split(r'^-- (A\d{2}) \|[^\n]*\n', source, flags=re.MULTILINE)
    return {blocks[i]: blocks[i + 1].strip().rstrip(';') for i in range(1, len(blocks), 2)}


def _filtered_sql(sql, jurisdiction, start, end):
    params = []
    for marker, alias in [('/* CASE_FILTER */ 1=1', 'c'),
                          ('/* SECOND_CASE_FILTER */ 1=1', 'c2')]:
        if marker not in sql:
            continue
        clauses = []
        if jurisdiction is not None:
            clauses.append(f'{alias}.CourtID IN (SELECT CourtID FROM Courts WHERE Jurisdiction=%s)')
            params.append(jurisdiction)
        if start is not None:
            clauses.append(f'{alias}.FilingDate >= %s')
            params.append(start)
        if end is not None:
            clauses.append(f'{alias}.FilingDate <= %s')
            params.append(end)
        sql = sql.replace(marker, ' AND '.join(clauses) or '1=1')
    return sql, tuple(params)


def _figure(key, df):
    """Return a chart and the exact table supporting it."""
    if key == 'A01':
        return px.bar(df, x='OffenseCategory', y='AvgDays', color='Jurisdiction',
                      barmode='group', hover_data=['CaseCount', 'ValidDurationCount', 'StdDevDays']), df
    if key == 'A02':
        df['CasePercent'] = 100 * df.CaseCount / df.groupby('Jurisdiction').CaseCount.transform('sum')
        return px.bar(df, x='Jurisdiction', y='CasePercent', color='Disposition', hover_data=['CaseCount']), df
    if key == 'A03':
        df['Laboratory'] = df.LabName + ' [' + df.LabID.astype(str) + ']'
        return px.bar(df, x='Laboratory', y='ExcludedPercent', color='ExamType', barmode='group',
                      hover_data=['EvidenceCaseCount', 'EverExcludedCount', 'MixedStatusCount']), df
    if key == 'A04':
        return px.bar(df, x='CustodyGroup', y='ExcludedPercent',
                      hover_data=['EvidenceCaseCount', 'EverExcludedCount']), df
    if key == 'A05':
        return px.bar(df, x='ClaimType', y=['AvgRequested', 'AvgAwarded'], barmode='group',
                      labels={'value': 'Mean recorded amount', 'variable': 'Amount'},
                      hover_data=['ClaimCount', 'PairedClaimCount']), df
    if key == 'A06':
        proxy = st.selectbox('Complexity measure', ['EvidenceCount', 'PersonCount', 'MotionCount', 'HearingCount'], key='analytics_proxy')
        valid = df.dropna(subset=['DurationDays', proxy])
        st.caption(f'{len(valid)} of {len(df)} cases have valid durations.')
        if len(valid) >= 3 and valid[proxy].nunique() > 1 and valid.DurationDays.nunique() > 1:
            r = valid[[proxy, 'DurationDays']].corr().iloc[0, 1]
            st.caption(f'Descriptive Pearson r = {r:.3f}; n = {len(valid)}. Synthetic observations are not independent empirical evidence.')
        else:
            st.caption('Correlation unavailable: need at least three complete cases and variation in both measures.')
        return px.scatter(valid, x=proxy, y='DurationDays', color='CaseType', hover_data=['CaseID'], opacity=0.65), df
    if key == 'A07':
        return px.bar(df, x='Jurisdiction', y='ConflictCasePercent',
                      hover_data=['EligibleCaseCount', 'ConflictCaseCount', 'ConflictPairCount']), df
    if key == 'A08':
        counts = df.groupby('SharedEvidenceCount').size().reset_index(name='RelatedPairCount')
        return px.bar(counts, x='SharedEvidenceCount', y='RelatedPairCount'), df
    if key == 'A09':
        return px.bar(df, x='Ruling', y='MotionCount', color='RulingScope', hover_data=['EvidenceLinkCount']), df
    if key == 'A10':
        return px.bar(df, x='OriginalCaseType', y='AppealCount', color='Decision', hover_data=['OriginalCaseCount']), df
    return px.bar(df, x='Jurisdiction', y='DifferentTextPercent',
                  hover_data=['ComparableEvidenceCaseCount', 'DifferentTextCount']), df


def render_analytics():
    """Render results from the shared query(sql, params=None) DataFrame interface."""
    st.subheader('Judicial proceedings analytics')
    st.info('Judicial records and outcomes in this project are synthetic. Charts describe the loaded simulation, not empirical findings about Baltimore. Source aggregate statistics are separate inputs.')
    try:
        sqls = _load_queries()
        jurisdictions = query('SELECT DISTINCT Jurisdiction FROM Courts ORDER BY Jurisdiction')
    except Exception:
        st.error('Analytics could not load. Check the database connection, schema, and companion SQL file.')
        return
    category = st.selectbox('Category', list(_CATEGORIES), key='analytics_category')
    analyses = _CATEGORIES[category]
    key = st.selectbox('Analysis', list(analyses), format_func=analyses.get, key='analytics_analysis')
    jurisdiction = st.selectbox('Original case jurisdiction', [None] + jurisdictions.Jurisdiction.dropna().tolist(),
                                format_func=lambda value: 'All jurisdictions' if value is None else value,
                                key='analytics_jurisdiction')
    start = end = None
    if st.checkbox('Filter by case filing dates', key='analytics_dates'):
        cols = st.columns(2)
        start = cols[0].date_input('Filed on or after', key='analytics_start')
        end = cols[1].date_input('Filed on or before', key='analytics_end')
        if start > end:
            st.warning('The start date must be on or before the end date.')
            return
    st.caption(_NOTES[key])
    sql, params = _filtered_sql(sqls[key], jurisdiction, start, end)
    try:
        df = query(sql, params=params or None).copy()
    except Exception:
        st.error('This analysis could not run. Check database availability and schema compatibility.')
        return
    if df.empty:
        st.info('No matching records. Load data or adjust the filters.')
        return
    # MySQL DECIMAL aggregates may arrive as Python Decimal objects.
    numeric = ('Count', 'Percent', 'Days', 'Requested', 'Awarded')
    for column in df.columns:
        if column.endswith(numeric):
            df[column] = pd.to_numeric(df[column], errors='coerce')
    fig, table = _figure(key, df)
    fig.update_layout(legend_title_text='', margin=dict(t=20))
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(table, use_container_width=True, hide_index=True)
    st.download_button('Download result table', table.to_csv(index=False),
                       file_name=f'{key}_synthetic_analytics.csv', mime='text/csv', key='analytics_download')
    with st.expander('SQL and filter parameters'):
        st.code(sql, language='sql')
        st.write(params)
