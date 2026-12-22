"""Case exploration views. See documentation/VISUALIZATIONS.md for integration details."""
from html import escape
import json
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from database import query

SCHEMA = {'Courts': {'pk': ['CourtID'], 'fks': []}, 'Cases': {'pk': ['CaseID'], 'fks': [(['CourtID'], 'Courts', ['CourtID'])]}, 'People': {'pk': ['PersonID'], 'fks': []}, 'CaseParticipants': {'pk': ['ParticipantID'], 'fks': [(['CaseID'], 'Cases', ['CaseID']), (['PersonID'], 'People', ['PersonID'])]}, 'Incidents': {'pk': ['IncidentID'], 'fks': []}, 'CaseIncidents': {'pk': ['CaseID', 'IncidentID'], 'fks': [(['CaseID'], 'Cases', ['CaseID']), (['IncidentID'], 'Incidents', ['IncidentID'])]}, 'CrimeScenes': {'pk': ['SceneID'], 'fks': [(['IncidentID'], 'Incidents', ['IncidentID'])]}, 'SceneIndividuals': {'pk': ['SceneID', 'PersonID'], 'fks': [(['SceneID'], 'CrimeScenes', ['SceneID']), (['PersonID'], 'People', ['PersonID'])]}, 'IncidentEvents': {'pk': ['EventID'], 'fks': [(['IncidentID'], 'Incidents', ['IncidentID']), (['IncidentID', 'SceneID'], 'CrimeScenes', ['IncidentID', 'SceneID'])]}, 'Evidence': {'pk': ['EvidenceID'], 'fks': [(['IncidentID'], 'Incidents', ['IncidentID']), (['IncidentID', 'SceneID'], 'CrimeScenes', ['IncidentID', 'SceneID']), (['CollectedBy'], 'People', ['PersonID'])]}, 'Weapons': {'pk': ['EvidenceID'], 'fks': [(['EvidenceID'], 'Evidence', ['EvidenceID'])]}, 'BiologicalEvidence': {'pk': ['EvidenceID'], 'fks': [(['EvidenceID'], 'Evidence', ['EvidenceID'])]}, 'Laboratories': {'pk': ['LabID'], 'fks': []}, 'ForensicExaminations': {'pk': ['ExamID'], 'fks': [(['EvidenceID'], 'Evidence', ['EvidenceID']), (['ExaminerID'], 'People', ['PersonID']), (['LabID'], 'Laboratories', ['LabID'])]}, 'ToxicologyResults': {'pk': ['ResultID'], 'fks': [(['ExamID'], 'ForensicExaminations', ['ExamID'])]}, 'MedicalFindings': {'pk': ['FindingID'], 'fks': [(['CaseID'], 'Cases', ['CaseID']), (['PersonID'], 'People', ['PersonID']), (['ExaminerID'], 'People', ['PersonID'])]}, 'ChainOfCustody': {'pk': ['CustodyID'], 'fks': [(['EvidenceID'], 'Evidence', ['EvidenceID']), (['FromPersonID'], 'People', ['PersonID']), (['ToPersonID'], 'People', ['PersonID'])]}, 'WitnessStatements': {'pk': ['StatementID'], 'fks': [(['CaseID'], 'Cases', ['CaseID']), (['PersonID'], 'People', ['PersonID']), (['EventID'], 'IncidentEvents', ['EventID'])]}, 'StatementConflicts': {'pk': ['ConflictID'], 'fks': [(['Statement1ID'], 'WitnessStatements', ['StatementID']), (['Statement2ID'], 'WitnessStatements', ['StatementID'])]}, 'ExpertTestimony': {'pk': ['TestimonyID'], 'fks': [(['CaseID'], 'Cases', ['CaseID']), (['ExaminerID'], 'People', ['PersonID']), (['ExaminerID', 'ExamID'], 'ForensicExaminations', ['ExaminerID', 'ExamID'])]}, 'DigitalEvidence': {'pk': ['EvidenceID'], 'fks': [(['EvidenceID'], 'Evidence', ['EvidenceID'])]}, 'Communications': {'pk': ['CommunicationID'], 'fks': [(['EvidenceID'], 'DigitalEvidence', ['EvidenceID']), (['SenderID'], 'People', ['PersonID']), (['ReceiverID'], 'People', ['PersonID'])]}, 'SurveillanceFootage': {'pk': ['FootageID'], 'fks': [(['EvidenceID'], 'DigitalEvidence', ['EvidenceID'])]}, 'FootageIndividuals': {'pk': ['FootageID', 'PersonID', 'AppearanceTime'], 'fks': [(['FootageID'], 'SurveillanceFootage', ['FootageID']), (['PersonID'], 'People', ['PersonID'])]}, 'Hearings': {'pk': ['HearingID'], 'fks': [(['CaseID'], 'Cases', ['CaseID']), (['CourtID'], 'Courts', ['CourtID'])]}, 'Motions': {'pk': ['MotionID'], 'fks': [(['CaseID'], 'Cases', ['CaseID']), (['CaseID', 'FiledBy'], 'CaseParticipants', ['CaseID', 'ParticipantID'])]}, 'MotionEvidence': {'pk': ['MotionID', 'EvidenceID'], 'fks': [(['MotionID'], 'Motions', ['MotionID']), (['EvidenceID'], 'Evidence', ['EvidenceID'])]}, 'EvidenceAdmissibility': {'pk': ['AdmissibilityID'], 'fks': [(['EvidenceID'], 'Evidence', ['EvidenceID']), (['CaseID'], 'Cases', ['CaseID']), (['CaseID', 'MotionID'], 'Motions', ['CaseID', 'MotionID'])]}, 'Charges': {'pk': ['ChargeID'], 'fks': [(['CaseID'], 'Cases', ['CaseID']), (['CaseID', 'DefendantID'], 'CaseParticipants', ['CaseID', 'ParticipantID'])]}, 'EvidenceUsage': {'pk': ['EvidenceID', 'CaseID'], 'fks': [(['EvidenceID'], 'Evidence', ['EvidenceID']), (['CaseID'], 'Cases', ['CaseID']), (['CaseID', 'DefendantID'], 'CaseParticipants', ['CaseID', 'ParticipantID']), (['CaseID', 'ChargeID', 'DefendantID'], 'Charges', ['CaseID', 'ChargeID', 'DefendantID'])]}, 'Verdicts': {'pk': ['VerdictID'], 'fks': [(['ChargeID'], 'Charges', ['ChargeID'])]}, 'Sentences': {'pk': ['SentenceID'], 'fks': [(['CaseID', 'DefendantID'], 'CaseParticipants', ['CaseID', 'ParticipantID'])]}, 'CivilClaims': {'pk': ['ClaimID'], 'fks': [(['CaseID'], 'Cases', ['CaseID']), (['CaseID', 'PlaintiffID'], 'CaseParticipants', ['CaseID', 'ParticipantID']), (['CaseID', 'DefendantID'], 'CaseParticipants', ['CaseID', 'ParticipantID'])]}, 'Damages': {'pk': ['DamageID'], 'fks': [(['ClaimID'], 'CivilClaims', ['ClaimID'])]}, 'Appeals': {'pk': ['AppealID'], 'fks': [(['OriginalCaseID'], 'Cases', ['CaseID']), (['AppellateCourtID'], 'Courts', ['CourtID'])]}, 'RelatedCases': {'pk': ['CaseID1', 'CaseID2'], 'fks': [(['CaseID1'], 'Cases', ['CaseID']), (['CaseID2'], 'Cases', ['CaseID'])]}}

# Only schema-owned identifiers are interpolated; all case values are bound.
def _load(case_id):
    predicates = {t: ('CaseID = %s', (case_id,)) for t in SCHEMA
                  if t in {'Cases','CaseParticipants','CaseIncidents','MedicalFindings',
                           'WitnessStatements','ExpertTestimony','Hearings','Motions',
                           'EvidenceAdmissibility','Charges','EvidenceUsage','Sentences','CivilClaims'}}
    predicates['Appeals'] = ('OriginalCaseID = %s', (case_id,))
    predicates['RelatedCases'] = ('CaseID1 = %s OR CaseID2 = %s', (case_id,case_id))
    data = {t: query(f'SELECT * FROM {t} WHERE {p}', args) for t,(p,args) in predicates.items()}
    def fetch(table, column, values):
        values = list(dict.fromkeys(v for v in values if pd.notna(v)))
        if not values:
            return False
        old = data.get(table, pd.DataFrame())
        parts = [old]
        for start in range(0,len(values),400):
            batch = values[start:start+400]
            parts.append(query(f"SELECT * FROM {table} WHERE {column} IN ({','.join(['%s']*len(batch))})", tuple(batch)))
        data[table] = pd.concat(parts,ignore_index=True).drop_duplicates(SCHEMA[table]['pk'])
        return len(data[table]) != len(old)
    def values(table,col):
        return data.get(table,pd.DataFrame()).get(col,pd.Series(dtype=object)).tolist()
    # Follow parents and selected child relationships; never expand into unrelated cases.
    children = [('Incidents','CrimeScenes','IncidentID'),('Incidents','IncidentEvents','IncidentID'),
                ('Incidents','Evidence','IncidentID'),('CrimeScenes','SceneIndividuals','SceneID'),
                ('Evidence','DigitalEvidence','EvidenceID'),('Evidence','Weapons','EvidenceID'),
                ('Evidence','BiologicalEvidence','EvidenceID'),('Evidence','ForensicExaminations','EvidenceID'),
                ('Evidence','ChainOfCustody','EvidenceID'),('DigitalEvidence','Communications','EvidenceID'),
                ('DigitalEvidence','SurveillanceFootage','EvidenceID'),
                ('SurveillanceFootage','FootageIndividuals','FootageID'),
                ('ForensicExaminations','ToxicologyResults','ExamID'),('Motions','MotionEvidence','MotionID'),
                ('Charges','Verdicts','ChargeID'),('CivilClaims','Damages','ClaimID')]
    for _ in range(12):
        changed = False
        for table, frame in list(data.items()):
            for local,parent,remote in SCHEMA[table]['fks']:
                # Globally unique IDs resolve parents; composite equality is checked for graph edges.
                col = next((c for c in remote if c != 'CaseID'),remote[0])
                changed |= fetch(parent,col,frame[local[remote.index(col)]].tolist())
        for parent,child,col in children:
            changed |= fetch(child,col,values(parent,col))
        if not changed:
            break
    return data


def _records(data):
    records = {}
    for table,frame in data.items():
        for row in frame.to_dict('records'):
            key = table+':'+':'.join(str(row[k]) for k in SCHEMA[table]['pk'])
            records[key] = (table,row)
    return records


def _label(table,row):
    fields = ['CaseNumber','FirstName','LastName','ParticipantRole','OffenseName','ClaimType',
              'EvidenceType','DigitalType','ExamType','MotionType','HearingType','VerdictType',
              'DamageType','IncidentType','Location','StatementType','Decision','Status']
    text = ' · '.join(str(row[k]) for k in fields if k in row and pd.notna(row[k]))
    return table+' '+ '/'.join(str(row[k]) for k in SCHEMA[table]['pk'])+'\n'+text[:150]


def _graph(data,case_id,view):
    import networkx as nx
    from pyvis.network import Network
    records = _records(data)
    graph = nx.MultiDiGraph()
    for key,(table,row) in records.items():
        graph.add_node(key,table=table,row=row)
    indexes = {}
    for table,spec in SCHEMA.items():
        for local,parent,remote in spec['fks']:
            idx = indexes.setdefault((parent,tuple(remote)),{})
            if not idx:
                for key,(t,row) in records.items():
                    if t == parent:
                        idx[tuple(row[c] for c in remote)] = key
            for key,(t,row) in records.items():
                if t != table or any(pd.isna(row[c]) for c in local):
                    continue
                target = idx.get(tuple(row[c] for c in local))
                if target:
                    graph.add_edge(key,target,label=table+'.'+ '/'.join(local))
    prefix = f'viz_{view}_{case_id}'
    types = sorted({t for t,_ in records.values()})
    selected = st.multiselect('Entity categories',types,default=types,key=prefix+'_types')
    focus = st.selectbox('Inspect or focus on a record',[None]+list(records),
                         format_func=lambda k:'All records' if k is None else _label(*records[k]),key=prefix+'_focus')
    nodes = {k for k,(t,_) in records.items() if t in selected}
    if focus:
        st.dataframe(pd.DataFrame([records[focus][1]]),hide_index=True)
        depth = st.slider('Relationship distance',1,4,1,key=prefix+'_depth')
        nodes &= set(nx.single_source_shortest_path_length(graph.to_undirected(),focus,cutoff=depth))
    if not nodes:
        st.info('No records match these filters.')
        return
    palette = ['#2563eb','#059669','#d97706','#9333ea','#dc2626','#0891b2','#475569']
    net = Network(height='650px',width='100%',directed=True,cdn_resources='in_line')
    for key in nodes:
        table,row = records[key]
        details = '<br>'.join(escape(str(k))+': '+escape(str(v)) for k,v in row.items() if pd.notna(v))
        net.add_node(key,label=_label(table,row),title=details,
                     color=palette[types.index(table)%len(palette)],
                     shape=['dot','box','diamond','ellipse','triangle'][types.index(table)%5])
    for a,b,attrs in graph.edges(data=True):
        if a in nodes and b in nodes:
            net.add_edge(a,b,label=attrs['label'],arrows='to')
    net.set_options(json.dumps({'interaction':{'navigationButtons':True,'hover':True},
                               'physics':{'stabilization':{'iterations':150}},
                               'edges':{'font':{'size':10}},'nodes':{'font':{'size':13}}}))
    components.html(net.generate_html(),height=675,scrolling=False)
    st.caption('Drag nodes or background; scroll to zoom. Hover for details. Arrows follow stored foreign keys. Category names appear on every node.')


def _safe_load(case_id):
    try:
        data = _load(case_id)
    except Exception:
        st.error('Unable to load visualization records. Check the database connection and schema.')
        return None
    cases = data['Cases']
    if cases.empty or not (cases.CaseID == case_id).any():
        st.info('No case found for the selected CaseID.')
        return None
    return data


def render_evidence_board(case_id):
    """Render a filterable foreign-key evidence graph for the selected case."""
    st.subheader('Evidence board')
    data = _safe_load(case_id)
    if data is not None:
        _graph(data,case_id,'evidence')


def render_trial_posture(case_id):
    """Render parties, charges or claims, and recorded procedural outcomes."""
    st.subheader('Trial posture')
    data = _safe_load(case_id)
    if data is None:
        return
    case = data['Cases'].loc[data['Cases'].CaseID == case_id].iloc[0]
    st.write(f"{case['CaseType']} · {case['CaseStatus']}")
    st.write('Final disposition:',case['FinalDisposition'] if pd.notna(case['FinalDisposition']) else 'Not recorded')
    tables = {'Cases','CaseParticipants','People','Courts','Hearings','Motions','MotionEvidence',
              'Evidence','EvidenceUsage','EvidenceAdmissibility','WitnessStatements','ExpertTestimony',
              'Charges','Verdicts','Sentences','CivilClaims','Damages','Appeals','RelatedCases'}
    _graph({t:f for t,f in data.items() if t in tables},case_id,'posture')
    for table,outcome in [('Motions','Ruling'),('Hearings','Outcome'),('Appeals','Decision'),
                          ('Charges','ChargeStatus'),('CivilClaims','ClaimStatus')]:
        frame = data.get(table,pd.DataFrame()).copy()
        if not frame.empty:
            frame['Recorded outcome / status'] = frame[outcome].fillna('Pending / outcome not recorded')
            st.write(table)
            st.dataframe(frame,hide_index=True,use_container_width=True)
    if not data.get('Damages',pd.DataFrame()).empty:
        st.write('Requested and awarded damages (blank amounts are unknown)')
        st.dataframe(data['Damages'],hide_index=True,use_container_width=True)
    st.caption('Statuses and outcomes are displayed as stored. A missing outcome does not establish whether a proceeding has occurred. Counsel-to-client and witness-to-side relationships are not modeled.')


def render_case_timeline(case_id):
    """Render dated events without imputing missing dates or event durations."""
    import plotly.express as px
    st.subheader('Case timeline')
    data = _safe_load(case_id)
    if data is None:
        return
    dates = {'Cases':['FilingDate','DispositionDate'],'Incidents':['IncidentDate'],
             'CrimeScenes':['DiscoveryDate'],'IncidentEvents':['EstimatedTime'],
             'Charges':['ArrestDate','ChargeDate'],'Evidence':['CollectionDate'],
             'ForensicExaminations':['ExamDate'],'MedicalFindings':['FindingDate'],
             'WitnessStatements':['StatementDate'],'ExpertTestimony':['TestimonyDate'],
             'Hearings':['HearingDate'],'Motions':['FilingDate','RulingDate'],
             'Verdicts':['VerdictDate'],'Sentences':['SentencingDate'],
             'Appeals':['FilingDate','DecisionDate'],'ChainOfCustody':['TransferTime']}
    events,missing = [],[]
    for table,cols in dates.items():
        for row in data.get(table,pd.DataFrame()).to_dict('records'):
            if table == 'Cases' and row['CaseID'] != case_id:
                continue
            category = 'Forensic' if table in {'ForensicExaminations','MedicalFindings'} else 'Investigative' if table in {'Incidents','CrimeScenes','IncidentEvents','Evidence','WitnessStatements','ChainOfCustody'} else 'Judicial'
            for col in cols:
                event = {'Event':_label(table,row).replace('\n',' · ')+' · '+col,
                         'Category':category,'Details':' | '.join(f'{k}: {v}' for k,v in row.items() if pd.notna(v))}
                date = pd.to_datetime(row.get(col),errors='coerce',utc=True)
                if pd.isna(date):
                    missing.append(event)
                else:
                    events.append(dict(event,Date=date))
    categories = st.multiselect('Event categories',['Investigative','Forensic','Judicial'],
                               default=['Investigative','Forensic','Judicial'],key=f'viz_timeline_{case_id}_categories')
    if events:
        frame = pd.DataFrame(events).sort_values('Date')
        frame = frame[frame.Category.isin(categories)]
        if not frame.empty:
            fig = px.scatter(frame,x='Date',y='Category',color='Category',hover_name='Event',hover_data=['Details'])
            fig.update_traces(marker={'size':12,'opacity':0.8})
            fig.update_xaxes(rangeslider_visible=True)
            fig.update_layout(height=430,dragmode='pan')
            st.plotly_chart(fig,use_container_width=True,key=f'viz_timeline_{case_id}_plot')
            st.dataframe(frame,hide_index=True,use_container_width=True)
        else:
            st.info('No dated events match these categories.')
    else:
        st.info('No dated events are recorded.')
    if missing:
        with st.expander(f'{len(missing)} date fields not recorded or invalid'):
            st.caption('Some dates apply only after a future outcome; these are not inferred events.')
            st.dataframe(pd.DataFrame(missing),hide_index=True)
