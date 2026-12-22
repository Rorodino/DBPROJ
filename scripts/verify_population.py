"""Check population integrity using the mysql CLI, without changing stored records.
Usage: python3 scripts/verify_population.py --login-path=judicial_project --database=judicial_proceedings
Additional arguments go to mysql. Uses database judicial_proceedings unless --database is supplied.
Use a mysql login path or protected option file for authenticated servers.
"""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ARGS = sys.argv[1:]
if not any(a.startswith('--database') for a in ARGS):
    ARGS += ['--database=judicial_proceedings']
COMMAND = ['mysql','--batch','--raw','--skip-column-names'] + ARGS


def query(sql):
    p = subprocess.run(COMMAND, input=sql, text=True, capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr)
    return [line.split('\t') for line in p.stdout.splitlines()]


def check():
    expected = json.loads((ROOT/'data/generation_summary.json').read_text())['table_counts']
    actual = {t:int(query(f'SELECT COUNT(*) FROM `{t}`;')[0][0]) for t in expected}
    assert actual == expected and len(actual)==36 and min(actual.values())>0
    engines = query('SELECT DISTINCT ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE();')
    assert engines == [['InnoDB']], engines
    enabled = query('SELECT @@foreign_key_checks, @@unique_checks;')[0]
    assert enabled == ['1','1'], enabled
    triggers = query('SELECT TRIGGER_NAME FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=DATABASE();')
    assert len(triggers)==2
    # Verify actual stored FK tuples; skip any tuple with a NULL component, matching MySQL.
    fk_rows = query('''SELECT TABLE_NAME, CONSTRAINT_NAME, COLUMN_NAME, REFERENCED_TABLE_NAME,
        REFERENCED_COLUMN_NAME FROM information_schema.KEY_COLUMN_USAGE
        WHERE CONSTRAINT_SCHEMA=DATABASE() AND REFERENCED_TABLE_NAME IS NOT NULL
        ORDER BY TABLE_NAME,CONSTRAINT_NAME,ORDINAL_POSITION;''')
    fks = {}
    for table,name,col,parent,pcol in fk_rows:
        fks.setdefault((table,name,parent),[]).append((col,pcol))
    for (table,name,parent),cols in fks.items():
        join=' AND '.join(f'a.`{c}`=b.`{p}`' for c,p in cols)
        nonnull=' AND '.join(f'a.`{c}` IS NOT NULL' for c,p in cols)
        count=int(query(f'SELECT COUNT(*) FROM `{table}` a LEFT JOIN `{parent}` b ON {join} WHERE {nonnull} AND b.`{cols[0][1]}` IS NULL;')[0][0])
        assert count==0,(table,name,count)
    checks = {
      'case_disposition_dates': "SELECT COUNT(*) FROM Cases WHERE DispositionDate<FilingDate OR (CaseStatus='Open' AND (DispositionDate IS NOT NULL OR FinalDisposition IS NOT NULL)) OR (CaseStatus='Closed' AND DispositionDate IS NULL)",
      'charge_roles': "SELECT COUNT(*) FROM Charges ch JOIN CaseParticipants p ON ch.DefendantID=p.ParticipantID WHERE p.ParticipantRole<>'Defendant' OR p.CaseID<>ch.CaseID",
      'claim_roles': "SELECT COUNT(*) FROM CivilClaims c JOIN CaseParticipants p ON c.PlaintiffID=p.ParticipantID JOIN CaseParticipants d ON c.DefendantID=d.ParticipantID WHERE p.ParticipantRole<>'Plaintiff' OR d.ParticipantRole<>'Defendant' OR p.CaseID<>c.CaseID OR d.CaseID<>c.CaseID",
      'charge_chronology': "SELECT COUNT(*) FROM Charges ch JOIN CaseIncidents ci ON ci.CaseID=ch.CaseID JOIN Incidents i ON i.IncidentID=ci.IncidentID JOIN Cases c ON c.CaseID=ch.CaseID WHERE ch.ArrestDate<i.IncidentDate OR ch.ChargeDate<ch.ArrestDate OR ch.ChargeDate<c.FilingDate",
      'verdict_chronology': "SELECT COUNT(*) FROM Verdicts v JOIN Charges ch ON ch.ChargeID=v.ChargeID JOIN Cases c ON c.CaseID=ch.CaseID WHERE v.VerdictDate<ch.ChargeDate OR v.VerdictDate<>c.DispositionDate OR ch.ChargeStatus<>v.VerdictType",
      'sentences_follow_conviction': "SELECT COUNT(*) FROM Sentences s WHERE NOT EXISTS (SELECT 1 FROM Charges ch JOIN Verdicts v ON v.ChargeID=ch.ChargeID WHERE ch.CaseID=s.CaseID AND ch.DefendantID=s.DefendantID AND v.VerdictType IN ('Guilty','Guilty plea') AND v.VerdictDate<=s.SentencingDate)",
      'evidence_scene_consistency': "SELECT COUNT(*) FROM Evidence e JOIN CrimeScenes s ON s.SceneID=e.SceneID JOIN Incidents i ON i.IncidentID=e.IncidentID WHERE s.IncidentID<>e.IncidentID OR e.CollectionDate<i.IncidentDate",
      'evidence_case_incident': "SELECT COUNT(*) FROM EvidenceUsage u JOIN Evidence e ON e.EvidenceID=u.EvidenceID WHERE e.IncidentID IS NOT NULL AND NOT EXISTS (SELECT 1 FROM CaseIncidents ci WHERE ci.CaseID=u.CaseID AND ci.IncidentID=e.IncidentID)",
      'examination_dates': "SELECT COUNT(*) FROM ForensicExaminations f JOIN Evidence e ON e.EvidenceID=f.EvidenceID WHERE f.ExamDate<e.CollectionDate",
      'expert_dates_and_case': "SELECT COUNT(*) FROM ExpertTestimony t JOIN ForensicExaminations f ON f.ExamID=t.ExamID JOIN Cases c ON c.CaseID=t.CaseID WHERE t.TestimonyDate<f.ExamDate OR t.TestimonyDate<c.FilingDate OR (c.DispositionDate IS NOT NULL AND t.TestimonyDate>c.DispositionDate) OR NOT EXISTS (SELECT 1 FROM EvidenceUsage u WHERE u.EvidenceID=f.EvidenceID AND u.CaseID=t.CaseID)",
      'statement_event_case': "SELECT COUNT(*) FROM WitnessStatements s JOIN IncidentEvents e ON e.EventID=s.EventID WHERE NOT EXISTS (SELECT 1 FROM CaseIncidents ci WHERE ci.CaseID=s.CaseID AND ci.IncidentID=e.IncidentID) OR s.StatementDate<DATE(e.EstimatedTime)",
      'conflict_same_event': "SELECT COUNT(*) FROM StatementConflicts c JOIN WitnessStatements a ON a.StatementID=c.Statement1ID JOIN WitnessStatements b ON b.StatementID=c.Statement2ID WHERE a.CaseID<>b.CaseID OR a.EventID<>b.EventID OR a.PersonID=b.PersonID OR c.Statement1ID=c.Statement2ID",
      'hearing_court_dates': "SELECT COUNT(*) FROM Hearings h JOIN Cases c ON c.CaseID=h.CaseID WHERE h.CourtID<>c.CourtID OR h.HearingDate<c.FilingDate OR (c.DispositionDate IS NOT NULL AND h.HearingDate>c.DispositionDate)",
      'motion_dates': "SELECT COUNT(*) FROM Motions m JOIN Cases c ON c.CaseID=m.CaseID WHERE m.FilingDate<c.FilingDate OR m.RulingDate<m.FilingDate OR (c.DispositionDate IS NOT NULL AND m.RulingDate>c.DispositionDate)",
      'motion_evidence_case': "SELECT COUNT(*) FROM MotionEvidence me JOIN Motions m ON m.MotionID=me.MotionID WHERE NOT EXISTS (SELECT 1 FROM EvidenceUsage u WHERE u.CaseID=m.CaseID AND u.EvidenceID=me.EvidenceID)",
      'appeal_dates': "SELECT COUNT(*) FROM Appeals a JOIN Cases c ON c.CaseID=a.OriginalCaseID WHERE c.DispositionDate IS NULL OR a.FilingDate<c.DispositionDate OR a.DecisionDate<a.FilingDate OR a.AppellateCourtID=c.CourtID",
      'damages_outcomes': "SELECT COUNT(*) FROM Damages d JOIN CivilClaims c ON c.ClaimID=d.ClaimID WHERE d.AmountRequested<0 OR d.AmountAwarded<0 OR (c.ClaimStatus IN ('Pending','Settled') AND d.AmountAwarded IS NOT NULL) OR (c.ClaimStatus='Dismissed' AND d.AmountAwarded<>0) OR (c.ClaimStatus='Judgment' AND d.AmountAwarded IS NULL)",
      'presence_intervals': "SELECT COUNT(*) FROM SceneIndividuals WHERE EstimatedDeparture<EstimatedArrival",
      'footage_intervals': "SELECT COUNT(*) FROM FootageIndividuals f JOIN SurveillanceFootage s ON s.FootageID=f.FootageID WHERE f.AppearanceTime<s.RecordingStart OR f.AppearanceTime>s.RecordingEnd OR s.RecordingEnd<s.RecordingStart",
      'custody_collection_dates': "SELECT COUNT(*) FROM ChainOfCustody c JOIN Evidence e ON e.EvidenceID=c.EvidenceID WHERE DATE(c.TransferTime)<e.CollectionDate",
      'case_type_children': "SELECT (SELECT COUNT(*) FROM Charges ch JOIN Cases c ON c.CaseID=ch.CaseID WHERE c.CaseType<>'Criminal')+(SELECT COUNT(*) FROM CivilClaims cl JOIN Cases c ON c.CaseID=cl.CaseID WHERE c.CaseType<>'Civil')",
      'no_self_relation': 'SELECT COUNT(*) FROM RelatedCases WHERE CaseID1=CaseID2',
    }
    results = {name:int(query(sql+';')[0][0]) for name,sql in checks.items()}
    assert not any(results.values()), results
    # Negative checks run in a transaction that is rolled back even if the guard fails.
    rejected = {}
    for name,sql in {
      'foreign_key':'INSERT INTO CaseIncidents VALUES (999999,999999)',
      'unique_participant':'INSERT INTO CaseParticipants SELECT 999999,CaseID,PersonID,ParticipantRole FROM CaseParticipants LIMIT 1',
      'self_relation_insert':'INSERT INTO RelatedCases VALUES (1,1,\'Invalid test\')',
      'self_relation_update':'UPDATE RelatedCases SET CaseID2=CaseID1 WHERE CaseID1=1 AND CaseID2=2'
    }.items():
        p=subprocess.run(COMMAND+['--force'],input='START TRANSACTION;\n'+sql+';\nROLLBACK;',text=True,capture_output=True)
        rejected[name]=bool('ERROR' in p.stderr)
        assert rejected[name],(name,p.stderr)
    report={'mysql_version':query('SELECT VERSION();')[0][0],'database':query('SELECT DATABASE();')[0][0],
            'table_counts':actual,'total_rows':sum(actual.values()),'foreign_key_constraints_checked':len(fks),
            'engine':'InnoDB','foreign_key_checks':1,'unique_checks':1,'triggers':len(triggers),
            'semantic_violation_counts':results,'negative_checks_rejected':rejected}
    (ROOT/'results/validation').mkdir(parents=True, exist_ok=True)
    (ROOT/'results/validation/population_verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(f'Passed: {len(actual)} populated tables, {len(fks)} foreign keys, {len(checks)} semantic checks and four constraint rejection checks.')


if __name__=='__main__':
    check()
