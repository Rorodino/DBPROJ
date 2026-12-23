"""Generate 400 fictional cases using saved aggregates; Python standard library only."""
from collections import Counter
from datetime import date, timedelta
import json
from pathlib import Path
import random
import re

ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = ROOT.parent / 'sql'
OUTPUTS = ROOT / 'outputs'
OUTPUTS.mkdir(exist_ok=True)
RNG = random.Random(4152026)
DIST = json.loads((ROOT / 'source_data/distributions.json').read_text())
DDL = (SQL_DIR / 'Judicial_Proceedings_DDL.sql').read_text()
COLUMNS = {}
for table, body in re.findall(r'CREATE TABLE (\w+) \((.*?)\n\);', DDL, re.S):
    COLUMNS[table] = re.findall(r'^    (\w+) (?:INTEGER|VARCHAR|DATE|TIMESTAMP|DECIMAL)\b', body, re.M)
ROWS = {t: [] for t in COLUMNS}
META = []


def add(table, *values):
    assert len(values) == len(COLUMNS[table]), (table, values)
    ROWS[table].append(dict(zip(COLUMNS[table], values)))
    return values[0]


def new(table, *values):
    return add(table, len(ROWS[table])+1, *values)


def pick(weights):
    return RNG.choices(list(weights), weights=list(weights.values()), k=1)[0]


def day(d, n=0):
    return (d + timedelta(days=n)).isoformat()


def stamp(d, h=12):
    return day(d) + f' {h:02}:00:00'


def person():
    n = len(ROWS['People'])+1
    return new('People', 'Fictional', f'Person{n:05}', day(date(1960,1,1),RNG.randrange(15000)), RNG.choice(['Female','Male',None]))


def participant(cid, role, pid=None):
    pid = person() if pid is None else pid
    return new('CaseParticipants',cid,pid,role), pid


def examination(eid, examiner, kind, d, conclusion='No individual identification established'):
    return new('ForensicExaminations',eid,examiner,1 if examiner==EXPERT else 2,kind,day(d),
               'Fictional examination: observations limited by sample quality',conclusion)


def evidence(cid, incident, scene, kind, d, location, defendant=None, charge=None, irregular=False):
    eid = new('Evidence',incident,scene,kind,f'Fictional {kind.lower()} exhibit for scenario {cid}',day(d),location,COLLECTOR)
    add('EvidenceUsage',eid,cid,charge,defendant,'Scenario exhibit','Submitted to evaluate the disputed event; not proof of guilt')
    new('ChainOfCustody',eid,COLLECTOR,CUSTODIAN,stamp(d,14),'Sealed intake','Signed')
    new('ChainOfCustody',eid,None if irregular else CUSTODIAN,EXPERT,
        stamp(d+timedelta(days=3 if irregular else 0),16),'Laboratory transfer','Missing signature' if irregular else 'Signed')
    return eid


def motion(cid, party, kind, basis, filed, ruled, ruling='Granted', scope='In whole'):
    return new('Motions',cid,party,kind,day(filed),basis,ruling,scope,day(ruled))


def appeal(cid, d):
    pending = cid % 2 == 1 and cid != 1
    return new('Appeals',cid,3,day(d,25),'Fictional challenge to evidentiary ruling',
               'Admissibility and effect on judgment',None if pending else RNG.choice(['Affirmed','Reversed','Remanded','Modified']),
               None if pending else day(d,180))


add('Courts',1,'Fictional Baltimore Circuit Trial Court','Baltimore City','Circuit','Fictional Justice Campus A')
add('Courts',2,'Fictional Baltimore District Trial Court','Baltimore City','District','Fictional Justice Campus B')
add('Courts',3,'Fictional Maryland Appellate Court','Maryland','Appellate','Fictional Justice Campus C')
add('Laboratories',1,'Fictional Public Forensic Laboratory','Fictional Baltimore Campus','Public laboratory')
add('Laboratories',2,'Fictional Independent Laboratory','Fictional Maryland Campus','Independent laboratory')
COLLECTOR, CUSTODIAN, EXPERT, DEFENSE_EXPERT, JUDGE, PROSECUTOR, ATTORNEY = [person() for _ in range(7)]
DEMO = {}


def criminal(cid, demo=False, poison=False, control=False):
    sampled = RNG.choices(DIST['police_joint'],weights=[x['count'] for x in DIST['police_joint']],k=1)[0]
    offense = 'Homicide' if demo else 'Suspected poisoning' if poison else 'LARCENY' if control else sampled['offense']
    district = 'CENTRAL' if demo or poison or control else sampled['district']
    incident_day = date(2024,1,1)+timedelta(days=RNG.randrange(330))
    arrest = incident_day+timedelta(days=RNG.randint(1,20))
    filing = arrest+timedelta(days=1)
    timing = DIST['scps_2009_arrest_to_adjudication']
    bin_id = RNG.choices(range(6),weights=timing['weights'],k=1)[0]
    duration = 240 if demo else 160 if poison else 60 if control else (None if bin_id==5 else RNG.randint(*timing['day_bounds'][bin_id]))
    outcome = 'Mixed verdicts' if demo else 'Guilty' if poison else 'Dismissed' if control else ('Pending' if duration is None else pick(DIST['scps_2009_closed_outcome_weights']))
    if outcome=='Convicted':
        outcome = 'Guilty plea' if RNG.random()<0.96 else 'Guilty'
    finish = arrest+timedelta(days=duration) if duration else None
    court = 1 if demo or poison or offense not in ('COMMON ASSAULT','VANDALISM','LARCENY','LARCENY FROM AUTO','SHOPLIFTING') else RNG.choice([1,2])
    add('Cases',cid,f'SYN-2024-{cid:05}','Criminal',court,day(filing),'Open' if finish is None else 'Closed',None if finish is None else outcome,day(finish) if finish else None)
    defendant, dp = participant(cid,'Defendant')
    victim, vp = participant(cid,'Victim')
    participant(cid,'Judge',JUDGE);participant(cid,'Prosecutor',PROSECUTOR);participant(cid,'Defense counsel',ATTORNEY)
    for ex in [EXPERT,DEFENSE_EXPERT] if demo else [EXPERT]:
        participant(cid,'Expert',ex)
    incident = new('Incidents',offense,day(incident_day),
                   'Fictional suspected poisoning from a disputed drink' if poison else f'Fictional {offense.lower()} report; disputed allegation, not an actual incident')
    add('CaseIncidents',cid,incident)
    location = f'{district} district; fictional site {cid}'
    scene = new('CrimeScenes',incident,location,'Indoor' if poison else RNG.choice(['Indoor','Outdoor']),day(incident_day),'Fictional event site')
    add('SceneIndividuals',scene,dp,stamp(incident_day,10),stamp(incident_day,13),'Alleged presence; disputed by defense')
    event = new('IncidentEvents',incident,scene,'Disputed discharge of a firearm' if demo else f'Disputed {offense.lower()} event',stamp(incident_day))
    charge = new('Charges',cid,defendant,'Homicide' if demo else offense,offense,None,day(filing),day(arrest),'Pending' if finish is None else outcome)
    if finish and outcome in ['Guilty','Guilty plea','Not guilty']:
        new('Verdicts',charge,day(finish),outcome)
    if finish and outcome in ['Guilty','Guilty plea','Mixed verdicts']:
        new('Sentences',defendant,cid,'Incarceration' if demo else 'Probation','20 years' if demo else f'{RNG.randint(6,36)} months',day(finish,10))
    if demo:
        new('Verdicts',charge,day(finish),'Guilty')
        extra = new('Charges',cid,defendant,'Unlawful weapon possession','Weapons',None,day(filing),day(arrest),'Not guilty')
        new('Verdicts',extra,day(finish),'Not guilty')
        codef, codefp = participant(cid,'Defendant')
        new('Charges',cid,codef,'Homicide','Homicide',None,day(filing),day(arrest),'Dismissed')
        ROWS['Charges'][charge-1]['ChargeStatus']='Guilty'
        scene2 = new('CrimeScenes',incident,location+' annex','Outdoor',day(incident_day),'Fictional recovery site')
        new('IncidentEvents',incident,scene2,'Second weapon recovered after the event',stamp(incident_day,13))
        add('SceneIndividuals',scene2,COLLECTOR,stamp(incident_day,13),stamp(incident_day,14),'Recovery log')
    # The timeline is derived from a common incident and disposition, not independent dates.
    hearing = filing+timedelta(days=max(1,(duration or 100)//2))
    if demo or poison or control or RNG.random()<0.85:
        new('Hearings',cid,court,day(hearing),'Status conference' if finish is None else 'Case hearing',
            'Proceeding continued' if finish is None else 'Evidence and procedural positions recorded')
    if not (demo or poison or control) and (duration is None or duration>30) and RNG.random()<0.18:
        ruled=filing+timedelta(days=7)
        motion(cid,defendant,'Motion for continuance','Additional preparation time requested',filing+timedelta(days=2),ruled)
        new('Hearings',cid,court,day(ruled),'Scheduling hearing','Continuance granted')
    witnesses = []
    if demo or poison or (not control and RNG.random()<0.55):
        for idx in range(2 if demo else RNG.choice([1,1,2])):
            _, wp = participant(cid,'Witness')
            st = new('WitnessStatements',cid,wp,event,day(incident_day,1),
                     ('I saw the discharge beside the entrance.' if idx==0 else 'I saw the discharge in the alley, not beside the entrance.') if demo else
                     f'I observed part of the disputed {offense.lower()} event; I cannot identify the responsible person.', 'Eyewitness')
            witnesses.append(st)
        if demo:
            new('StatementConflicts',*witnesses,'Witnesses place the discharge at different locations')
    kinds = ['Weapon','Weapon','Biological','Digital','Surveillance'] if demo else ['Biological'] if poison else [] if control else RNG.choices(['Document','Digital','Surveillance'],k=RNG.choices([0,1,2,4],[30,40,23,7],k=1)[0])
    evidence_ids=[]
    for idx,kind in enumerate(kinds):
        escene = scene2 if demo and idx==1 else scene
        eloc = location+' annex' if demo and idx==1 else location
        eid = evidence(cid,incident,escene,kind,incident_day,eloc,defendant,charge,irregular=demo and idx==0)
        evidence_ids.append(eid)
        examkind = {'Weapon':'Ballistics','Biological':'Toxicology' if poison else 'Biology','Digital':'Digital authentication','Surveillance':'Video review','Document':'Document examination'}[kind]
        examday = incident_day+timedelta(days=4 if demo and idx==0 else 1)
        exid = examination(eid,EXPERT,examkind,examday,
            'Marks consistent with recovered cartridge; location cannot be inferred' if kind=='Weapon' else
            'Fictional assay detected the listed substance; administration is not established' if poison else 'Limited support for the reported event; no individual identification')
        if not (demo or poison or control) and (duration is None or duration>30) and RNG.random()<0.08:
            examination(eid,EXPERT,examkind+' review',examday+timedelta(days=2))
        if kind=='Weapon':
            add('Weapons',eid,'Pistol','Fictional manufacturer','Training model',f'SYN-W-{eid}','Operational in fictional test')
        if kind=='Biological':
            add('BiologicalEvidence',eid,'Blood' if poison else 'Swab','Clinical sample' if poison else 'Recovered item','Refrigerated')
            if poison:
                new('ToxicologyResults',exid,'Fictional toxicant T',12.5,'mg/L','Simulated assay; no clinical interpretation')
        if kind in ['Digital','Surveillance']:
            add('DigitalEvidence',eid,'Message export' if kind=='Digital' else 'Camera recording','Fictional device',stamp(incident_day,11),
                'TXT' if kind=='Digital' else 'MP4','Disputed' if demo and kind=='Digital' else 'Verified',
                'Metadata inconsistent' if demo and kind=='Digital' else None,'Export provenance incomplete' if demo and kind=='Digital' else None)
            if kind=='Digital':
                new('Communications',eid,dp,vp,'Text message',stamp(incident_day,11),f'Fictional message: meet at site {cid} to discuss the matter.')
            else:
                foot = new('SurveillanceFootage',eid,eloc,stamp(incident_day,10),stamp(incident_day,13),'Fictional recording of arrivals; identity disputed')
                add('FootageIndividuals',foot,dp,stamp(incident_day,11),'Figure attributed to fictional defendant; attribution disputed')
        if demo and idx==0:
            ex2 = examination(eid,DEFENSE_EXPERT,'Ballistics review',examday+timedelta(days=3),'Marks are insufficient to associate a specific weapon')
            for examiner,exam,side,conclusion in [(EXPERT,exid,'Prosecution','Marks support association with recovered cartridge'),(DEFENSE_EXPERT,ex2,'Defense','Marks are insufficient for association')]:
                new('ExpertTestimony',cid,examiner,exam,side,day(hearing),conclusion)
        elif poison or (finish and duration>30 and RNG.random()<0.15):
            new('ExpertTestimony',cid,EXPERT,exid,'Prosecution',day(hearing),ROWS['ForensicExaminations'][exid-1]['Conclusion'])
        if demo and kind=='Digital':
            mid=motion(cid,defendant,'Motion to suppress evidence','Authenticity and integrity of export provenance disputed',filing+timedelta(days=10),hearing,scope='In part')
            add('MotionEvidence',mid,eid)
            new('EvidenceAdmissibility',eid,cid,mid,'Excluded','Export provenance not established')
        else:
            new('EvidenceAdmissibility',eid,cid,None,'Pending' if finish is None else 'Admitted',None)
    if demo or poison:
        for injury,anatomy in ([('Gunshot wound','Chest'),('Abrasion','Forearm')] if demo else [('Suspected toxic exposure','Systemic')]):
            new('MedicalFindings',cid,vp,EXPERT,'Fictional medical examination',f'Simulated observation: {injury}',day(incident_day),injury,anatomy,
                'Fatal' if injury=='Gunshot wound' else 'Moderate','Disputed incident', 'Supported by examination; responsible person not determined')
    if demo or (finish and outcome in ['Guilty','Not guilty'] and RNG.random()<0.12):
        appeal(cid,finish)
    if demo:
        DEMO.update(incident=incident,evidence=evidence_ids,defendant_person=dp,finish=finish,incident_day=incident_day)
    META.append({'case_id':cid,'group':'demonstration' if demo or poison or control else 'background',
                 'type':'Criminal','offense':offense,'district':district,'outcome':outcome,
                 'arrest_to_disposition_days':duration})


def civil(cid, demo=False, control=False):
    filing = DEMO['finish']+timedelta(days=30) if demo else date(2024,1,1)+timedelta(days=RNG.randrange(365))
    status = 'Judgment' if demo or control else pick({'Settled':45,'Dismissed':15,'Open':20,'Judgment':20})
    finish = None if status=='Open' else filing+timedelta(days=RNG.randint(60,300))
    court = 1 if demo else RNG.choice([1,2])
    add('Cases',cid,f'SYN-2024-{cid:05}','Civil',court,day(filing),'Open' if finish is None else 'Closed',None if finish is None else status,day(finish) if finish else None)
    pl, pp = participant(cid,'Plaintiff', DEMO['defendant_person'] if demo else None)
    df, dp = participant(cid,'Defendant')
    participant(cid,'Judge',JUDGE);participant(cid,'Plaintiff counsel',ATTORNEY)
    family = pick(DIST['cjssc_2005_trial_claim_percent']) if status=='Judgment' else RNG.choice(['Tort','Contract','Real property'])
    family = 'Tort' if demo else family
    pairs=[(pl,df)]
    if demo:
        p2,_ = participant(cid,'Plaintiff');d2,_=participant(cid,'Defendant')
        pairs += [(pl,df),(p2,d2)]
    elif not control and RNG.random()<0.15:
        pairs += [(pl,df)]
    for idx,(plaintiff,defendant) in enumerate(pairs):
        kind = {'Tort':['Negligence','Intentional tort'],'Contract':['Breach of contract','Breach of warranty'],'Real property':['Trespass','Nuisance']}[family][idx%2]
        claim = new('CivilClaims',cid,plaintiff,defendant,kind,
                    'Fictional claim arising from related incident' if demo else f'Fictional {kind.lower()} dispute; claim {idx+1}',
                    'Pending' if finish is None else status)
        requested = RNG.randrange(5,101)*1000
        award = requested if control else round(requested*RNG.uniform(.2,.85),2) if status=='Judgment' else 0 if status=='Dismissed' else None
        new('Damages',claim,'Compensatory',requested,award)
    requested_total=sum(d['AmountRequested'] for d in ROWS['Damages']
        if d['ClaimID'] in {c['ClaimID'] for c in ROWS['CivilClaims'] if c['CaseID']==cid})
    court=1 if demo or requested_total>30000 else 2
    ROWS['Cases'][-1]['CourtID']=court
    hearing = filing+timedelta(days=20)
    if demo or control or RNG.random()<0.8:
        new('Hearings',cid,court,day(hearing),'Injunction hearing' if demo else 'Scheduling conference',
            'Limited preservation order entered' if demo else 'Schedule set; merits reserved')
    if demo:
        motion(cid,pl,'Preliminary injunction','Preserve disputed property and prevent ongoing interference',filing+timedelta(days=5),hearing,scope='In part')
        add('RelatedCases',1,cid,'Related criminal and civil proceedings')
        add('CaseIncidents',cid,DEMO['incident'])
        add('EvidenceUsage',DEMO['evidence'][0],cid,None,None,'Related civil exhibit','Reused to evaluate circumstances of related incident')
        new('EvidenceAdmissibility',DEMO['evidence'][0],cid,None,'Admitted',None)
        appeal(cid,finish)
    elif finish and status=='Judgment' and RNG.random()<0.1:
        appeal(cid,finish)
    META.append({'case_id':cid,'group':'demonstration' if demo or control else 'background','type':'Civil','claim_family':family,'outcome':status})


criminal(1,demo=True)
civil(2,demo=True)
criminal(3,poison=True)
criminal(4,control=True)
civil(5,control=True)
for cid in range(6,401):
    if cid <= 265:
        criminal(cid)
    else:
        civil(cid)

# Validate every declared PK/UNIQUE/FK, including MySQL's nullable composite-FK semantics.
for table,body in re.findall(r'CREATE TABLE (\w+) \((.*?)\n\);',DDL,re.S):
    for kind,cols in re.findall(r'(PRIMARY KEY|UNIQUE) \(([^)]+)\)',body):
        cols=cols.split(', ')
        keys=[tuple(row[c] for c in cols) for row in ROWS[table]]
        if kind=='PRIMARY KEY':
            assert all(None not in k for k in keys)
        keys=[k for k in keys if None not in k]
        assert len(keys)==len(set(keys)), (table,cols,'duplicate')
    for cols,parent,pcols in re.findall(r'FOREIGN KEY \(([^)]+)\) REFERENCES (\w+)\(([^)]+)\)',body):
        allowed={tuple(r[c] for c in pcols.split(', ')) for r in ROWS[parent]}
        for row in ROWS[table]:
            key=tuple(row[c] for c in cols.split(', '))
            assert None in key or key in allowed,(table,cols,key)
assert len(ROWS)==36 and all(ROWS.values())


def sql(v):
    if v is None:
        return 'NULL'
    if isinstance(v,(int,float)):
        return str(v)
    return "'"+v.replace("'","''")+"'"


with (SQL_DIR / 'Judicial_Proceedings_Data.sql').open('w') as f:
    f.write("-- Entirely fictional records. Generated by generate_data.py, seed 4152026.\nSET NAMES utf8mb4;\nSET time_zone = '+00:00';\nSET SESSION foreign_key_checks = 1;\nSET SESSION unique_checks = 1;\nSTART TRANSACTION;\n")
    for table,rows in ROWS.items():
        for start in range(0,len(rows),100):
            f.write(f"INSERT INTO {table} ({', '.join(COLUMNS[table])}) VALUES\n")
            f.write(',\n'.join('('+', '.join(sql(row[c]) for c in COLUMNS[table])+')' for row in rows[start:start+100])+';\n')
    f.write('COMMIT;\n')

manifest = {
    'seed':4152026,'demonstration_case_ids':[1,2,3,4,5],
    'background_case_ids':{'first':6,'last':400},
    'cases':[
        {'case_id':1,'name':'Homicide with disputed evidence and mixed outcomes','query_numbers':[1,3,4,5,7,8,10,11,12,13,14,15,16,17,18,20,21,23,24,25,26],
         'expected':'Positive results; two scenes, two weapons, two injuries, conflicting statements, disputed digital export excluded, mixed verdicts for first defendant, dismissal for co-defendant.',
         'evidence_ids':DEMO['evidence'],'person_id':DEMO['defendant_person']},
        {'case_id':2,'name':'Related civil action','query_numbers':[2,4,6,19,20,22,26],
         'expected':'Three claims, two plaintiffs and two defendants; same plaintiff has two causes. Q2 returns claims for the plaintiff with multiple distinct causes. Other listed queries positive.',
         'shared_evidence_id':DEMO['evidence'][0]},
        {'case_id':3,'name':'Suspected poisoning','query_numbers':[9,12],
         'expected':'Blood toxicology result; same public examiner also examined case 1 evidence.'},
        {'case_id':4,'name':'Ordinary dismissed criminal control','query_numbers':[1,5,7,8,9,10,11,13,14,15,16,17,18,20,21,23,25,26],
         'expected':'No matching records attributable to this case for listed queries; no forensic exhibits, conflicts, motions, appeal or verdict.'},
        {'case_id':5,'name':'Single-claim civil control','query_numbers':[2,6,19,20,22,26],
         'expected':'No matching results for listed queries; one plaintiff and defendant, one claim, requested equals awarded, no appeal or motion.'}
    ],
    'query_notes':{'2':'Qualifies plaintiffs within each case by multiple distinct ClaimType values.',
                   '3':'Aggregated by offense and jurisdiction, not case.',
                   '10':'Evidence-level output; use case 1 evidence IDs.',
                   '11':'Evidence-level output; only first weapon has intentional custody irregularity.',
                   '12':'Examiner-level aggregation, not case-level output.',
                   '24':'Lab/examiner aggregation, not case-level output; excluded export has an examination.'}}
(OUTPUTS / 'scenario_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
(OUTPUTS / 'generation_summary.json').write_text(json.dumps({'seed':4152026,'case_count':400,
    'table_counts':{t:len(r) for t,r in ROWS.items()},'cases':META},indent=2)+'\n')
print('Generated 400 cases:',sum(len(r) for r in ROWS.values()),'rows across',len(ROWS),'tables')

# Compare background records only; each source population remains explicitly labeled.
import csv
comparison=[]
background=[c for c in META if c['group']=='background']
criminal_background=[c for c in background if c['type']=='Criminal']

def compare(variable, observed, source, population):
    observed=Counter(observed)
    n=sum(observed.values()); denominator=sum(source.values())
    for category,count in sorted(source.items()):
        source_pct=100*count/denominator
        synthetic_pct=100*observed[category]/n if n else 0
        comparison.append({'variable':variable,'category':category,'source_population':population,
            'source_weight':count,'source_percent':round(source_pct,4),'background_count':observed[category],
            'background_denominator':n,'background_percent':round(synthetic_pct,4),
            'difference_percentage_points':round(synthetic_pct-source_pct,4)})

for key in ['offense','district']:
    marginal=Counter()
    for r in DIST['police_joint']:
        marginal[r[key]]+=r['count']
    compare(key,[c[key] for c in criminal_background],marginal,'BPD 2024 records (not unique incidents)')
compare('closed_criminal_outcome',[
    'Convicted' if c['outcome'] in ['Guilty','Guilty plea'] else c['outcome']
    for c in criminal_background if c['outcome']!='Pending'],
    DIST['scps_2009_closed_outcome_weights'],'SCPS 2009 adjudicated felony defendants; rounded weights normalized')
bin_labels=['3-7','8-30','31-90','91-180','181-365','Pending']
observed_bins=[]
for c in criminal_background:
    d=c['arrest_to_disposition_days']
    observed_bins.append('Pending' if d is None else bin_labels[next(i for i,upper in enumerate([7,30,90,180,365]) if d<=upper)])
compare('arrest_to_adjudication_days',observed_bins,dict(zip(bin_labels,DIST['scps_2009_arrest_to_adjudication']['weights'])),
        'SCPS 2009 felony defendants; pending is study follow-up censoring, adapted to scenario status')
compare('civil_judgment_family',[c['claim_family'] for c in background if c['type']=='Civil' and c['outcome']=='Judgment'],
        DIST['cjssc_2005_trial_claim_percent'],'CJSSC 2005 completed general civil trials only')
with (OUTPUTS / 'background_comparison.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(comparison[0]));writer.writeheader();writer.writerows(comparison)
