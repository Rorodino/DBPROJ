"""Run with: streamlit run app.py"""
import importlib
import logging
from pathlib import Path
import re

import pandas as pd
import plotly.express as px
import streamlit as st

from database import DatabaseError, query

ROOT = Path(__file__).resolve().parent
LOGGER = logging.getLogger(__name__)

# Original English questions, transcribed verbatim from the project document.
QUESTIONS = ['Return all criminal cases that are a homicide; specifically return their case number, '
 'jurisdiction, date of the alleged offense, defendant’s name, victim’s name, specific charges, '
 'and current procedural status.',
 'Return all civil cases where plaintiff has alleged multiple causes of action, and we are '
 'identifying each allegation: the corresponding defendant the damages that have been requested, '
 'and disposition of each claim',
 'Return the  calculated average time between date of an alleged criminal offense, the defendant’s '
 'arrest, the filing of formal charges, and final disposition. The returned information should be '
 'grouped by offense category and jurisdiction.',
 'Return all cases where an individual participated in multiple capacities, like serving as a '
 'witness in one proceeding, a defendant in another, or a plaintiff in a related civil action.',
 'Return all cases where an alleged victim sustained multiple injuries, listing the injury type, '
 'anatomical location, severity, suspected cause, and whether medical/ forensic evidence supports '
 'the allegations.',
 'Return all civil cases that have multiple plaintiffs and defendants; specifically identify the '
 'relationships between the parties, the specific claims asserted against each defendant, and the '
 'outcome of each claim.',
 'Return all homicide investigations that involve multiple crime scenes; specifically include the '
 'location of each scene, the estimated time of relevant events, physical evidence collected, and '
 'individuals that were believed to have been present.',
 'Return all criminal cases where multiple weapons were recovered, identifying the weapon type, '
 'recovery location, forensic examination results, and whether each weapon was connected to the '
 'offense.',
 'Return all cases involving suspected poisoning, including the substance allegedly administered, '
 'toxicological findings, biological samples tested, and the medical examiner’s final conclusions.',
 'Return all the physical evidence that underwent multiple forensic examinations, listing the '
 'evidence identifier, type of examination, testing laboratory, examiner, date of analysis, and '
 'reported conclusions.',
 'Return all forensic evidence items for which chain-of-custody records contain missing '
 'information, unexplained transfers, or gaps that go over a specified number of hours.',
 'Return all cases in which a single forensic expert examined evidence from multiple '
 'investigations, including number of examinations conducted, types of examinations, and courts in '
 'which the expert testified.',
 'Return all criminal cases in which two or more witnesses provided conflicting accounts of the '
 'same event, identifying the witnesses, disputed event, relevant statements, and dates on which '
 'the statements were recorded.',
 'Return all criminal proceedings in which the prosecution and defense presented expert witnesses '
 'who reached different conclusions about the same forensic evidence.',
 'Return all criminal cases that involve  surveillance recordings, including the recording '
 'location, date and time, individuals identified in the footage, and events documented.',
 'Return all cases where text messages, emails, telephone records, or social media communications '
 'were submitted as evidence, identifying the parties involved, communication timestamps, relevant '
 'allegations, and admissibility determinations.',
 'Return all cases where digital evidence was challenged because of authenticity or integrity '
 'concerns, specifically identifying the evidence item, alleged defect, expert examination '
 'results, and the court’s ruling.',
 'Return all motions to suppress evidence filed in criminal cases, along with the moving party, '
 'evidence challenged, legal basis for suppression, filing date, judicial ruling, and whether the '
 'motion was granted in whole or in part.',
 'Return all civil cases involving requests for temporary restraining orders or preliminary '
 'injunctions, including the requested relief, supporting allegations, hearing dates, judicial '
 'findings, and final decisions.',
 'Return all cases involving appeals, including the original judgment, grounds for appeal, '
 'appellate court, issues reviewed, and whether the lower court’s decision was affirmed, reversed, '
 'modified, or remanded.',
 'Return all criminal cases where a defendant was convicted of some charges but acquitted of '
 'others, identifying the original charges, verdict for each charge, and the final sentence '
 'imposed.',
 'Return all civil cases in which the final monetary award differed from the damages initially '
 'requested, showing the amount requested, amount awarded, categories of damages, and percentage '
 'difference.',
 'Return all cases involving multiple defendants who received different dispositions despite being '
 'charged in connection with the same incident, identifying the charges, evidence associated with '
 'each defendant, and final outcomes.',
 'Return all cases where the same forensic laboratory, examiner, or investigative agency was '
 'associated with evidence that was subsequently excluded by a court, and calculate the frequency '
 'of exclusion by laboratory, examiner, and reason.',
 'Return all homicide cases that involved firearm evidence in which both ballistic examination '
 'results and eyewitness testimony were presented, identifying whether the documented conclusions '
 'were consistent or contradictory.',
 'Return all cases in which evidence collected during a single investigation was used in multiple '
 'judicial proceedings, including separate criminal prosecutions, related civil cases, and '
 'appeals.']


def fetch(sql, params=None):
    """Return None on failure; distinguish unavailable data from zero records."""
    try:
        return query(sql, params)
    except DatabaseError as exc:
        st.error(str(exc))
        return None


def show_table(title, sql, params=None):
    st.subheader(title)
    frame = fetch(sql, params)
    if frame is not None:
        if frame.empty:
            st.info('No records available.')
        else:
            st.dataframe(frame, hide_index=True, use_container_width=True)
    return frame


def chart(frame, x, y, title):
    if frame is None or frame.empty:
        return
    fig = px.bar(frame, x=x, y=y, title=title, color_discrete_sequence=['#385772'])
    fig.update_layout(template='plotly_white', margin=dict(l=15, r=15, t=50, b=15),
                      font=dict(family='Arial', color='#263746'), title_font_size=17)
    st.plotly_chart(fig, use_container_width=True)


def integration(module_name, function_name, *args):
    try:
        module = importlib.import_module(module_name)
    except ModuleNotFoundError as exc:
        if exc.name == module_name:
            st.info(f'{module_name.title()} is not installed yet. This section is ready for integration.')
        else:
            st.warning(f'{module_name.title()} requires a dependency that is not installed.')
        return
    except Exception:
        st.warning(f'{module_name.title()} could not be loaded.')
        return
    renderer = getattr(module, function_name, None)
    if not callable(renderer):
        st.info(f'This module does not yet provide {function_name}().')
        return
    try:
        renderer(*args)
    except Exception:
        LOGGER.exception('Optional renderer failed: %s.%s', module_name, function_name)
        st.warning('This view could not be rendered. The other application sections remain available.')


def dashboard():
    st.header('Dashboard')
    totals = fetch('''SELECT
        (SELECT COUNT(*) FROM Cases) AS Cases,
        (SELECT COUNT(*) FROM Cases WHERE LOWER(CaseType) = 'criminal') AS Criminal,
        (SELECT COUNT(*) FROM Cases WHERE LOWER(CaseType) = 'civil') AS Civil,
        (SELECT COUNT(*) FROM CaseParticipants) AS Participations,
        (SELECT COUNT(DISTINCT PersonID) FROM CaseParticipants) AS Participants,
        (SELECT COUNT(*) FROM Evidence) AS Evidence,
        (SELECT COUNT(*) FROM ForensicExaminations) AS Examinations''')
    if totals is None:
        return
    row = totals.iloc[0]
    for column, label in zip(st.columns(3), ['Cases', 'Criminal', 'Civil']):
        column.metric(label + ' cases' if label != 'Cases' else 'Total cases', int(row[label]))
    for column, label in zip(st.columns(4), ['Participants', 'Participations', 'Evidence', 'Examinations']):
        column.metric(label, int(row[label]))
    st.caption('Participants counts distinct people assigned to cases; participations counts case and role assignments. Evidence and examinations count unique database records.')
    if row['Cases'] == 0:
        st.info('The schema is connected but no cases have been loaded yet.')
    left, right = st.columns(2)
    with left:
        chart(fetch('SELECT CaseStatus AS Status, COUNT(*) AS Cases FROM Cases GROUP BY CaseStatus'), 'Status', 'Cases', 'Case status')
        chart(fetch('SELECT ParticipantRole AS Role, COUNT(*) AS Assignments FROM CaseParticipants GROUP BY ParticipantRole'), 'Role', 'Assignments', 'Participant roles')
        chart(fetch('SELECT ExamType AS Examination, COUNT(*) AS Examinations FROM ForensicExaminations GROUP BY ExamType'), 'Examination', 'Examinations', 'Forensic examinations')
    with right:
        chart(fetch('SELECT ct.Jurisdiction, COUNT(*) AS Cases FROM Cases c JOIN Courts ct ON ct.CourtID=c.CourtID GROUP BY ct.Jurisdiction'), 'Jurisdiction', 'Cases', 'Cases by jurisdiction')
        chart(fetch('SELECT EvidenceType AS Type, COUNT(*) AS Items FROM Evidence GROUP BY EvidenceType'), 'Type', 'Items', 'Evidence inventory')
        chart(fetch("SELECT DATE_FORMAT(FilingDate, '%Y-%m') AS Month, COUNT(*) AS Cases FROM Cases GROUP BY Month ORDER BY Month"), 'Month', 'Cases', 'Monthly case filings')


def literal_like(value):
    # Use an explicit escape character so literal %, _, and ! are searchable.
    return '%' + value.replace('!', '!!').replace('%', '!%').replace('_', '!_') + '%'


def open_case(case_id):
    st.session_state.selected_case_id = case_id
    st.session_state.navigation = 'Case Details'


def case_explorer():
    st.header('Case Explorer')
    scope = st.radio('Case collection', ['All cases', 'Criminal cases', 'Civil cases'], horizontal=True)
    options = fetch('SELECT DISTINCT ct.Jurisdiction, c.CaseStatus, c.CaseType FROM Cases c JOIN Courts ct ON ct.CourtID=c.CourtID')
    if options is None:
        return
    with st.form('case_filters'):
        left, right = st.columns(2)
        number = left.text_input('Case number contains')
        person = right.text_input('Participant name contains')
        a, b, c = st.columns(3)
        jurisdiction = a.multiselect('Jurisdiction', sorted(options.Jurisdiction.dropna().unique()))
        status = b.multiselect('Case status', sorted(options.CaseStatus.dropna().unique()))
        types = c.multiselect('Case type', sorted(options.CaseType.dropna().unique()))
        a, b = st.columns(2)
        start = a.date_input('Filed on or after', value=None)
        end = b.date_input('Filed on or before', value=None)
        st.form_submit_button('Apply filters')
    if start and end and start > end:
        st.warning('The start date must be on or before the end date.')
        return
    clauses, params = [], []
    if scope != 'All cases':
        clauses.append('LOWER(c.CaseType) = %s')
        params.append(scope.split()[0].lower())
    if number.strip():
        clauses.append("c.CaseNumber LIKE %s ESCAPE '!'")
        params.append(literal_like(number.strip()))
    if person.strip():
        clauses.append("""EXISTS (SELECT 1 FROM CaseParticipants cp JOIN People p ON p.PersonID=cp.PersonID
            WHERE cp.CaseID=c.CaseID AND CONCAT(p.FirstName, ' ', p.LastName) LIKE %s ESCAPE '!')""")
        params.append(literal_like(person.strip()))
    for field, values in [('ct.Jurisdiction', jurisdiction), ('c.CaseStatus', status), ('c.CaseType', types)]:
        if values:
            clauses.append(field + ' IN (' + ','.join(['%s'] * len(values)) + ')')
            params.extend(values)
    for field, value in [('c.FilingDate >= %s', start), ('c.FilingDate <= %s', end)]:
        if value:
            clauses.append(field)
            params.append(value)
    sql = '''SELECT c.CaseID, c.CaseNumber, c.CaseType, ct.Jurisdiction,
             c.CaseStatus, c.FilingDate, c.FinalDisposition FROM Cases c
             JOIN Courts ct ON ct.CourtID=c.CourtID'''
    if clauses:
        sql += ' WHERE ' + ' AND '.join(clauses)
    results = fetch(sql + ' ORDER BY c.FilingDate DESC, c.CaseID', tuple(params))
    if results is None:
        return
    st.caption(f'{len(results):,} matching cases')
    if results.empty:
        st.info('No cases match these filters.')
        return
    st.dataframe(results, hide_index=True, use_container_width=True)
    labels = {int(r.CaseID): f'{r.CaseNumber} · {r.CaseType} · {r.CaseStatus}' for r in results.itertuples()}
    selected = st.selectbox('Select a case to explore', list(labels), format_func=labels.get)
    st.button('Open case details', type='primary', on_click=open_case, args=(int(selected),))


# Include incident evidence plus explicit usage, admissibility, motion, and
# testimony links. UNION avoids duplicating evidence shared through several paths.
CASE_EVIDENCE = '''SELECT e.EvidenceID FROM Evidence e JOIN CaseIncidents ci ON ci.IncidentID=e.IncidentID WHERE ci.CaseID=%s
UNION SELECT EvidenceID FROM EvidenceUsage WHERE CaseID=%s
UNION SELECT EvidenceID FROM EvidenceAdmissibility WHERE CaseID=%s
UNION SELECT me.EvidenceID FROM MotionEvidence me JOIN Motions m ON m.MotionID=me.MotionID WHERE m.CaseID=%s
UNION SELECT fe.EvidenceID FROM ExpertTestimony et JOIN ForensicExaminations fe ON fe.ExamID=et.ExamID WHERE et.CaseID=%s'''


def evidence_table(title, select_sql, case_id):
    show_table(title, select_sql + ' WHERE e.EvidenceID IN (' + CASE_EVIDENCE + ')', (case_id,) * 5)


def case_details():
    st.header('Case Details')
    cases = fetch('SELECT CaseID, CaseNumber FROM Cases ORDER BY CaseNumber, CaseID')
    if cases is None:
        return
    if cases.empty:
        st.info('No cases are available. Load the generated dataset to begin.')
        return
    labels = {int(r.CaseID): r.CaseNumber for r in cases.itertuples()}
    ids = list(labels)
    previous = st.session_state.get('selected_case_id')
    case_id = st.selectbox('Case', ids, index=ids.index(previous) if previous in ids else 0, format_func=labels.get)
    st.session_state.selected_case_id = int(case_id)
    params = (int(case_id),)
    general = fetch('SELECT c.*, ct.CourtName, ct.Jurisdiction, ct.CourtLevel FROM Cases c JOIN Courts ct ON ct.CourtID=c.CourtID WHERE c.CaseID=%s', params)
    if general is None or general.empty:
        st.info('The selected case is no longer available.')
        return
    record = general.iloc[0]
    st.subheader(str(record.CaseNumber))
    st.caption(f'{record.CaseType} · {record.CaseStatus} · {record.CourtName}')
    names = ['Overview', 'Participants & claims', 'Incidents', 'Evidence', 'Forensics & medical', 'Witnesses', 'Proceedings', 'Outcomes & appeals', 'Related cases', 'Visualizations']
    for name, container in zip(names, st.tabs(names)):
        with container:
            render_case_tab(name, int(case_id), general)


def render_case_tab(tab, case_id, general):
    params = (case_id,)
    if tab == 'Overview':
        st.dataframe(general.T.rename(columns={general.index[0]: 'Value'}).astype('string'), use_container_width=True)
    elif tab == 'Participants & claims':
        show_table('Participants and legal roles', '''SELECT cp.ParticipantID, p.PersonID, p.FirstName, p.LastName, cp.ParticipantRole, p.DateOfBirth, p.Sex
            FROM CaseParticipants cp JOIN People p ON p.PersonID=cp.PersonID WHERE cp.CaseID=%s''', params)
        show_table('Criminal charges', '''SELECT ch.*, CONCAT(p.FirstName,' ',p.LastName) AS Defendant FROM Charges ch
            JOIN CaseParticipants cp ON cp.ParticipantID=ch.DefendantID JOIN People p ON p.PersonID=cp.PersonID WHERE ch.CaseID=%s''', params)
        show_table('Civil claims', '''SELECT cl.*, CONCAT(p.FirstName,' ',p.LastName) AS Plaintiff, CONCAT(d.FirstName,' ',d.LastName) AS Defendant
            FROM CivilClaims cl JOIN CaseParticipants pc ON pc.ParticipantID=cl.PlaintiffID JOIN People p ON p.PersonID=pc.PersonID
            JOIN CaseParticipants dc ON dc.ParticipantID=cl.DefendantID JOIN People d ON d.PersonID=dc.PersonID WHERE cl.CaseID=%s''', params)
    elif tab == 'Incidents':
        show_table('Related incidents', 'SELECT i.* FROM Incidents i JOIN CaseIncidents ci ON ci.IncidentID=i.IncidentID WHERE ci.CaseID=%s', params)
        show_table('Scenes', 'SELECT cs.* FROM CrimeScenes cs JOIN CaseIncidents ci ON ci.IncidentID=cs.IncidentID WHERE ci.CaseID=%s', params)
        show_table('Events', 'SELECT ev.* FROM IncidentEvents ev JOIN CaseIncidents ci ON ci.IncidentID=ev.IncidentID WHERE ci.CaseID=%s ORDER BY ev.EstimatedTime', params)
        show_table('People at scenes', '''SELECT si.*, p.FirstName, p.LastName FROM SceneIndividuals si JOIN People p ON p.PersonID=si.PersonID
            JOIN CrimeScenes cs ON cs.SceneID=si.SceneID JOIN CaseIncidents ci ON ci.IncidentID=cs.IncidentID WHERE ci.CaseID=%s''', params)
    elif tab == 'Evidence':
        st.caption('Includes evidence from related incidents and explicit case links; inclusion does not imply admissibility.')
        evidence_table('Evidence inventory', 'SELECT e.*, CONCAT(p.FirstName,\' \',p.LastName) AS Collector FROM Evidence e LEFT JOIN People p ON p.PersonID=e.CollectedBy', case_id)
        show_table('Case-specific use', 'SELECT * FROM EvidenceUsage WHERE CaseID=%s', params)
        for title, table in [('Weapons', 'Weapons'), ('Biological samples', 'BiologicalEvidence'), ('Digital evidence', 'DigitalEvidence'), ('Communications', 'Communications'), ('Surveillance footage', 'SurveillanceFootage')]:
            with st.expander(title):
                evidence_table(title, f'SELECT d.* FROM {table} d JOIN Evidence e ON e.EvidenceID=d.EvidenceID', case_id)
        evidence_table('Chain of custody', '''SELECT cc.*, CONCAT(p.FirstName,' ',p.LastName) AS FromPerson, CONCAT(t.FirstName,' ',t.LastName) AS ToPerson
            FROM ChainOfCustody cc JOIN Evidence e ON e.EvidenceID=cc.EvidenceID LEFT JOIN People p ON p.PersonID=cc.FromPersonID JOIN People t ON t.PersonID=cc.ToPersonID''', case_id)
    elif tab == 'Forensics & medical':
        evidence_table('Forensic examinations', '''SELECT fe.*, l.LabName, CONCAT(p.FirstName,' ',p.LastName) AS Examiner FROM ForensicExaminations fe
            JOIN Evidence e ON e.EvidenceID=fe.EvidenceID JOIN Laboratories l ON l.LabID=fe.LabID JOIN People p ON p.PersonID=fe.ExaminerID''', case_id)
        evidence_table('Toxicological findings', '''SELECT tr.*, fe.EvidenceID, fe.Conclusion AS ExaminerConclusion FROM ToxicologyResults tr
            JOIN ForensicExaminations fe ON fe.ExamID=tr.ExamID JOIN Evidence e ON e.EvidenceID=fe.EvidenceID''', case_id)
        show_table('Medical findings', '''SELECT mf.*, CONCAT(p.FirstName,' ',p.LastName) AS Person, CONCAT(ex.FirstName,' ',ex.LastName) AS Examiner
            FROM MedicalFindings mf JOIN People p ON p.PersonID=mf.PersonID JOIN People ex ON ex.PersonID=mf.ExaminerID WHERE mf.CaseID=%s''', params)
    elif tab == 'Witnesses':
        show_table('Witness statements', '''SELECT ws.*, CONCAT(p.FirstName,' ',p.LastName) AS Witness, ev.EventDescription
            FROM WitnessStatements ws JOIN People p ON p.PersonID=ws.PersonID LEFT JOIN IncidentEvents ev ON ev.EventID=ws.EventID WHERE ws.CaseID=%s''', params)
        show_table('Statement conflicts', '''SELECT sc.* FROM StatementConflicts sc
            WHERE EXISTS (SELECT 1 FROM WitnessStatements ws WHERE ws.CaseID=%s AND ws.StatementID IN (sc.Statement1ID, sc.Statement2ID))''', params)
        show_table('Expert testimony', '''SELECT et.*, CONCAT(p.FirstName,' ',p.LastName) AS Expert FROM ExpertTestimony et
            JOIN People p ON p.PersonID=et.ExaminerID WHERE et.CaseID=%s''', params)
    elif tab == 'Proceedings':
        show_table('Hearings', 'SELECT h.*, ct.CourtName FROM Hearings h JOIN Courts ct ON ct.CourtID=h.CourtID WHERE h.CaseID=%s ORDER BY h.HearingDate', params)
        show_table('Motions', '''SELECT m.*, CONCAT(p.FirstName,' ',p.LastName) AS MovingParty, cp.ParticipantRole FROM Motions m
            JOIN CaseParticipants cp ON cp.ParticipantID=m.FiledBy JOIN People p ON p.PersonID=cp.PersonID WHERE m.CaseID=%s ORDER BY m.FilingDate''', params)
        show_table('Challenged evidence', 'SELECT me.* FROM MotionEvidence me JOIN Motions m ON m.MotionID=me.MotionID WHERE m.CaseID=%s', params)
        show_table('Evidence admissibility', 'SELECT ea.*, e.EvidenceType, e.Description FROM EvidenceAdmissibility ea JOIN Evidence e ON e.EvidenceID=ea.EvidenceID WHERE ea.CaseID=%s', params)
    elif tab == 'Outcomes & appeals':
        show_table('Verdicts', '''SELECT v.*, ch.OffenseName, CONCAT(p.FirstName,' ',p.LastName) AS Defendant FROM Verdicts v
            JOIN Charges ch ON ch.ChargeID=v.ChargeID JOIN CaseParticipants cp ON cp.ParticipantID=ch.DefendantID
            JOIN People p ON p.PersonID=cp.PersonID WHERE ch.CaseID=%s''', params)
        show_table('Sentences', '''SELECT s.*, CONCAT(p.FirstName,' ',p.LastName) AS Defendant FROM Sentences s
            JOIN CaseParticipants cp ON cp.ParticipantID=s.DefendantID JOIN People p ON p.PersonID=cp.PersonID WHERE s.CaseID=%s''', params)
        show_table('Civil damages', 'SELECT d.*, cl.ClaimType FROM Damages d JOIN CivilClaims cl ON cl.ClaimID=d.ClaimID WHERE cl.CaseID=%s', params)
        show_table('Appeals', 'SELECT a.*, ct.CourtName AS AppellateCourt FROM Appeals a JOIN Courts ct ON ct.CourtID=a.AppellateCourtID WHERE a.OriginalCaseID=%s ORDER BY a.FilingDate', params)
    elif tab == 'Related cases':
        show_table('Related cases', '''SELECT c.CaseID, c.CaseNumber, c.CaseType, c.CaseStatus, rc.RelationshipType FROM RelatedCases rc
            JOIN Cases c ON c.CaseID=CASE WHEN rc.CaseID1=%s THEN rc.CaseID2 ELSE rc.CaseID1 END
            WHERE rc.CaseID1=%s OR rc.CaseID2=%s''', params * 3)
    else:
        view = st.selectbox('Visualization', ['Evidence board', 'Trial posture', 'Case timeline'])
        renderer = {'Evidence board': 'render_evidence_board', 'Trial posture': 'render_trial_posture', 'Case timeline': 'render_case_timeline'}[view]
        integration('visualizations', renderer, int(case_id))


def load_queries():
    text = (ROOT / 'sql/Judicial_Proceedings_All_26_Queries.sql').read_text(encoding='utf-8-sig')
    parts = re.split(r'^--\s*Question\s+(\d+)\s*$', text, flags=re.MULTILINE)
    queries = {int(parts[i]): parts[i + 1].strip() for i in range(1, len(parts), 2)}
    if set(queries) != set(range(1, 27)) or any(not sql.upper().startswith('SELECT') for sql in queries.values()):
        raise ValueError('Expected 26 numbered SELECT queries.')
    return queries


def query_explorer():
    st.header('Query Explorer')
    try:
        queries = load_queries()
    except (OSError, ValueError):
        st.error('The original query file is missing or does not contain all 26 numbered queries.')
        return
    number = st.selectbox('Original English question', range(1, 27), format_func=lambda n: f'{n}. {QUESTIONS[n - 1]}')
    st.write(QUESTIONS[number - 1])
    if number == 2:
        st.warning('Original SQL limitation: Query 2 groups by the unique ClaimID and requires COUNT(*) > 1, so it returns no rows. The original query is preserved unchanged.')
    if number == 11:
        st.caption('The original query uses a fixed 24-hour custody-gap threshold.')
    if number == 3:
        st.caption('The original SQL measures final disposition using verdict dates.')
    with st.expander('Inspect SQL'):
        st.code(queries[number], language='sql')
    if st.button('Execute query', type='primary'):
        st.session_state.pop('query_result', None)
        with st.spinner('Running query…'):
            frame = fetch(queries[number])
        if frame is not None:
            st.session_state.query_result = (number, queries[number], frame)
    result = st.session_state.get('query_result')
    if result is not None and result[0] == number and result[1] == queries[number]:
        frame = result[2]
        st.caption(f'{len(frame):,} result rows')
        if frame.empty:
            st.info('The query completed successfully and returned no matching records.')
        st.dataframe(frame, hide_index=True, use_container_width=True)
        st.download_button('Export results as CSV', frame.to_csv(index=False).encode('utf-8-sig'),
                           file_name=f'judicial_query_{number:02d}.csv', mime='text/csv')


def main():
    st.set_page_config(page_title='Judicial Records | Synthetic Dataset', layout='wide')
    st.markdown('''<style>
        .stApp {background-color: #f7f8fa;}
        h1,h2,h3 {font-family: Georgia, serif; color: #21384a;}
        [data-testid="stSidebar"] {background-color: #edf0f3;}
        [data-testid="stMetric"] {background: white; padding: 1rem; border: 1px solid #dce1e6; border-radius: 4px;}
        .block-container {padding-top: 2rem;}
        </style>''', unsafe_allow_html=True)
    st.title('Judicial Records')
    st.caption('Judicial Proceedings and Forensic Evidence Management · SYNTHETIC DATASET')
    with st.sidebar:
        st.subheader('Records workspace')
        section = st.radio('Navigation', ['Dashboard', 'Case Explorer', 'Case Details', 'Query Explorer', 'Analytics'], key='navigation')
        st.divider()
        st.caption('Synthetic records for an academic database project.')
        if st.button('Refresh data'):
            st.session_state.pop('query_result', None)
            st.rerun()
        with st.expander('Connection setup'):
            st.write('Copy .env.example to .env and set DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, and DB_NAME. Load the existing DDL and generated data into MySQL.')
    if section == 'Analytics':
        st.header('Analytics')
        integration('analytics', 'render_analytics')
    else:
        {'Dashboard': dashboard, 'Case Explorer': case_explorer,
         'Case Details': case_details, 'Query Explorer': query_explorer}[section]()


if __name__ == '__main__':
    main()
