-- Question 1
SELECT DISTINCT c.CaseNumber, ct.Jurisdiction, i.IncidentDate AS AllegedOffenseDate,
       CONCAT(dp.FirstName, ' ', dp.LastName) AS DefendantName,
       CONCAT(vp.FirstName, ' ', vp.LastName) AS VictimName,
       ch.OffenseName, ch.Statute, c.CaseStatus
FROM Cases c
JOIN Courts ct ON c.CourtID = ct.CourtID
JOIN CaseIncidents ci ON c.CaseID = ci.CaseID
JOIN Incidents i ON ci.IncidentID = i.IncidentID
JOIN Charges ch ON c.CaseID = ch.CaseID
JOIN CaseParticipants d ON ch.DefendantID = d.ParticipantID
JOIN People dp ON d.PersonID = dp.PersonID
LEFT JOIN CaseParticipants v ON c.CaseID = v.CaseID AND v.ParticipantRole = 'Victim'
LEFT JOIN People vp ON v.PersonID = vp.PersonID
WHERE c.CaseType = 'Criminal'
  AND (LOWER(i.IncidentType) LIKE '%homicide%' OR LOWER(ch.OffenseName) LIKE '%homicide%' OR LOWER(ch.OffenseName) LIKE '%murder%');

-- Question 2
SELECT c.CaseNumber, cl.ClaimID, CONCAT(p.FirstName, ' ', p.LastName) AS Plaintiff,
       CONCAT(d.FirstName, ' ', d.LastName) AS Defendant, cl.ClaimType,
       cl.Description, dmg.DamageType, dmg.AmountRequested, cl.ClaimStatus
FROM Cases c
JOIN CivilClaims cl ON c.CaseID = cl.CaseID
JOIN CaseParticipants pc ON cl.PlaintiffID = pc.ParticipantID
JOIN People p ON pc.PersonID = p.PersonID
JOIN CaseParticipants dc ON cl.DefendantID = dc.ParticipantID
JOIN People d ON dc.PersonID = d.PersonID
LEFT JOIN Damages dmg ON cl.ClaimID = dmg.ClaimID
WHERE c.CaseType = 'Civil'
  AND (cl.CaseID, cl.PlaintiffID) IN (
      SELECT CaseID, PlaintiffID FROM CivilClaims
      GROUP BY CaseID, PlaintiffID HAVING COUNT(DISTINCT ClaimType) > 1
  )
ORDER BY c.CaseNumber, cl.ClaimID;

-- Question 3
SELECT ct.Jurisdiction, ch.OffenseCategory,
       COUNT(*) AS CaseCount, COUNT(c.DispositionDate) AS DisposedCaseCount,
       AVG(DATEDIFF(ch.ArrestDate, i.IncidentDate)) AS AvgDaysOffenseToArrest,
       AVG(DATEDIFF(ch.ChargeDate, ch.ArrestDate)) AS AvgDaysArrestToCharges,
       AVG(DATEDIFF(c.DispositionDate, ch.ChargeDate)) AS AvgDaysChargesToFinalDisposition,
       AVG(DATEDIFF(c.DispositionDate, i.IncidentDate)) AS AvgDaysOffenseToFinalDisposition
FROM Cases c
JOIN Courts ct ON c.CourtID = ct.CourtID
JOIN (
    SELECT ci.CaseID, MIN(i.IncidentDate) AS IncidentDate
    FROM CaseIncidents ci JOIN Incidents i ON ci.IncidentID = i.IncidentID
    GROUP BY ci.CaseID
) i ON i.CaseID = c.CaseID
JOIN (
    SELECT CaseID, OffenseCategory, MIN(ArrestDate) AS ArrestDate, MIN(ChargeDate) AS ChargeDate
    FROM Charges GROUP BY CaseID, OffenseCategory
) ch ON ch.CaseID = c.CaseID
WHERE c.CaseType = 'Criminal'
GROUP BY ct.Jurisdiction, ch.OffenseCategory;

-- Question 4
SELECT p.PersonID, CONCAT(p.FirstName, ' ', p.LastName) AS PersonName,
       c.CaseNumber, cp.ParticipantRole
FROM People p
JOIN CaseParticipants cp ON p.PersonID = cp.PersonID
JOIN Cases c ON cp.CaseID = c.CaseID
WHERE p.PersonID IN (
    SELECT PersonID FROM CaseParticipants
    GROUP BY PersonID HAVING COUNT(DISTINCT ParticipantRole) > 1
)
ORDER BY p.PersonID, c.CaseNumber;

-- Question 5
SELECT c.CaseNumber, CONCAT(p.FirstName, ' ', p.LastName) AS VictimName,
       mf.InjuryType, mf.AnatomicalLocation, mf.InjurySeverity,
       mf.SuspectedCause, mf.ForensicSupport,
       mf.FindingType, mf.Findings, mf.FindingDate,
       CONCAT(ex.FirstName, ' ', ex.LastName) AS Examiner
FROM Cases c
JOIN CaseParticipants cp ON c.CaseID = cp.CaseID AND cp.ParticipantRole = 'Victim'
JOIN People p ON cp.PersonID = p.PersonID
JOIN MedicalFindings mf ON mf.CaseID = c.CaseID AND mf.PersonID = p.PersonID
JOIN People ex ON mf.ExaminerID = ex.PersonID
WHERE (mf.CaseID, mf.PersonID) IN (
    SELECT CaseID, PersonID FROM MedicalFindings
    GROUP BY CaseID, PersonID HAVING COUNT(*) > 1
)
ORDER BY c.CaseNumber, p.PersonID, mf.FindingID;

-- Question 6
SELECT c.CaseNumber, CONCAT(p.FirstName, ' ', p.LastName) AS Plaintiff,
       CONCAT(d.FirstName, ' ', d.LastName) AS Defendant,
       cl.ClaimType, cl.Description, cl.ClaimStatus, rc.RelationshipType AS CaseRelationship
FROM Cases c
JOIN CivilClaims cl ON c.CaseID = cl.CaseID
JOIN CaseParticipants pc ON cl.PlaintiffID = pc.ParticipantID
JOIN People p ON pc.PersonID = p.PersonID
JOIN CaseParticipants dc ON cl.DefendantID = dc.ParticipantID
JOIN People d ON dc.PersonID = d.PersonID
LEFT JOIN RelatedCases rc
  ON c.CaseID = rc.CaseID1 OR c.CaseID = rc.CaseID2
WHERE c.CaseType = 'Civil'
  AND (SELECT COUNT(DISTINCT PlaintiffID) FROM CivilClaims WHERE CaseID = c.CaseID) > 1
  AND (SELECT COUNT(DISTINCT DefendantID) FROM CivilClaims WHERE CaseID = c.CaseID) > 1;

-- Question 7
SELECT c.CaseNumber, cs.SceneID, cs.Location, ev.EventDescription,
       ev.EstimatedTime, e.EvidenceID, e.EvidenceType, e.Description AS EvidenceDescription,
       CONCAT(p.FirstName, ' ', p.LastName) AS PersonPresent, si.PresenceSource
FROM Cases c
JOIN CaseIncidents ci ON c.CaseID = ci.CaseID
JOIN Incidents i ON ci.IncidentID = i.IncidentID
JOIN CrimeScenes cs ON i.IncidentID = cs.IncidentID
LEFT JOIN IncidentEvents ev ON ev.SceneID = cs.SceneID
LEFT JOIN Evidence e ON e.SceneID = cs.SceneID
LEFT JOIN SceneIndividuals si ON si.SceneID = cs.SceneID
LEFT JOIN People p ON si.PersonID = p.PersonID
WHERE c.CaseType = 'Criminal' AND LOWER(i.IncidentType) LIKE '%homicide%'
  AND (SELECT COUNT(*) FROM CrimeScenes WHERE IncidentID = i.IncidentID) > 1
ORDER BY c.CaseNumber, cs.SceneID;

-- Question 8
SELECT c.CaseNumber, e.EvidenceID, w.WeaponType, e.CollectionLocation,
       fe.ExamType, fe.Findings, fe.Conclusion,
       eu.UsageType, eu.Description AS ConnectionToCase
FROM Cases c
JOIN CaseIncidents ci ON c.CaseID = ci.CaseID
JOIN Evidence e ON e.IncidentID = ci.IncidentID
JOIN Weapons w ON e.EvidenceID = w.EvidenceID
LEFT JOIN ForensicExaminations fe ON e.EvidenceID = fe.EvidenceID
LEFT JOIN EvidenceUsage eu ON eu.EvidenceID = e.EvidenceID AND eu.CaseID = c.CaseID
WHERE c.CaseType = 'Criminal'
  AND (SELECT COUNT(*) FROM Evidence e2 JOIN Weapons w2 ON e2.EvidenceID = w2.EvidenceID
       JOIN CaseIncidents ci2 ON ci2.IncidentID = e2.IncidentID
       WHERE ci2.CaseID = c.CaseID) > 1
ORDER BY c.CaseNumber, e.EvidenceID;

-- Question 9
SELECT DISTINCT c.CaseNumber, i.IncidentType, e.EvidenceID, b.SampleType,
       tr.Substance, tr.Concentration, tr.Unit, tr.Findings AS ToxicologyFindings,
       fe.Findings AS ExaminationFindings, fe.Conclusion AS ExaminerConclusion
FROM Cases c
JOIN CaseIncidents ci ON c.CaseID = ci.CaseID
JOIN Incidents i ON ci.IncidentID = i.IncidentID
JOIN Evidence e ON e.IncidentID = i.IncidentID
JOIN BiologicalEvidence b ON e.EvidenceID = b.EvidenceID
JOIN ForensicExaminations fe ON e.EvidenceID = fe.EvidenceID
JOIN ToxicologyResults tr ON fe.ExamID = tr.ExamID
WHERE LOWER(i.IncidentType) LIKE '%poison%'
   OR LOWER(i.Description) LIKE '%poison%'
   OR LOWER(i.Description) LIKE '%toxic%';

-- Question 10
SELECT e.EvidenceID, e.EvidenceType, fe.ExamType, l.LabName,
       CONCAT(p.FirstName, ' ', p.LastName) AS Examiner,
       fe.ExamDate, fe.Findings, fe.Conclusion
FROM Evidence e
JOIN ForensicExaminations fe ON e.EvidenceID = fe.EvidenceID
JOIN Laboratories l ON fe.LabID = l.LabID
JOIN People p ON fe.ExaminerID = p.PersonID
WHERE NOT EXISTS (SELECT 1 FROM DigitalEvidence de WHERE de.EvidenceID = e.EvidenceID)
  AND e.EvidenceID IN (
      SELECT EvidenceID FROM ForensicExaminations GROUP BY EvidenceID HAVING COUNT(*) > 1
  )
ORDER BY e.EvidenceID, fe.ExamDate;

-- Question 11
SELECT e.EvidenceID, cc.CustodyID, cc.FromPersonID, cc.ToPersonID,
       cc.TransferTime, cc.TransferReason, cc.DocumentationStatus,
       TIMESTAMPDIFF(SECOND, prev.TransferTime, cc.TransferTime) / 3600.0 AS HoursSincePreviousTransfer
FROM Evidence e
LEFT JOIN ChainOfCustody cc ON cc.EvidenceID = e.EvidenceID
LEFT JOIN ChainOfCustody prev ON prev.CustodyID = (
    SELECT p.CustodyID FROM ChainOfCustody p
    WHERE p.EvidenceID = cc.EvidenceID
      AND (p.TransferTime < cc.TransferTime
           OR (p.TransferTime = cc.TransferTime AND p.CustodyID < cc.CustodyID))
    ORDER BY p.TransferTime DESC, p.CustodyID DESC LIMIT 1
)
WHERE cc.FromPersonID IS NULL OR NULLIF(TRIM(cc.TransferReason), '') IS NULL
   OR COALESCE(LOWER(TRIM(cc.DocumentationStatus)), '') NOT IN ('signed', 'complete', 'verified')
   OR prev.ToPersonID <> cc.FromPersonID
   OR TIMESTAMPDIFF(SECOND, prev.TransferTime, cc.TransferTime) > 24 * 3600;

-- Question 12
SELECT p.PersonID, CONCAT(p.FirstName, ' ', p.LastName) AS Examiner,
       COUNT(DISTINCT fe.ExamID) AS ExaminationCount,
       COUNT(DISTINCT e.IncidentID) AS InvestigationCount,
       GROUP_CONCAT(DISTINCT fe.ExamType ORDER BY fe.ExamType SEPARATOR ', ') AS ExaminationTypes,
       GROUP_CONCAT(DISTINCT ct.CourtName ORDER BY ct.CourtName SEPARATOR ', ') AS TestimonyCourts
FROM People p
JOIN ForensicExaminations fe ON p.PersonID = fe.ExaminerID
JOIN Evidence e ON fe.EvidenceID = e.EvidenceID
LEFT JOIN ExpertTestimony et ON et.ExamID = fe.ExamID AND et.ExaminerID = p.PersonID
LEFT JOIN Cases c ON et.CaseID = c.CaseID
LEFT JOIN Courts ct ON c.CourtID = ct.CourtID
GROUP BY p.PersonID, p.FirstName, p.LastName
HAVING COUNT(DISTINCT e.IncidentID) > 1;

-- Question 13
SELECT c.CaseNumber, sc.ConflictID, ie.EventDescription,
       CONCAT(p1.FirstName, ' ', p1.LastName) AS Witness1, s1.StatementText AS Statement1,
       s1.StatementDate AS Date1,
       CONCAT(p2.FirstName, ' ', p2.LastName) AS Witness2, s2.StatementText AS Statement2,
       s2.StatementDate AS Date2, sc.ConflictDescription
FROM StatementConflicts sc
JOIN WitnessStatements s1 ON sc.Statement1ID = s1.StatementID
JOIN WitnessStatements s2 ON sc.Statement2ID = s2.StatementID
JOIN Cases c ON s1.CaseID = c.CaseID AND s2.CaseID = c.CaseID
JOIN People p1 ON s1.PersonID = p1.PersonID
JOIN People p2 ON s2.PersonID = p2.PersonID
JOIN IncidentEvents ie ON s1.EventID = ie.EventID
JOIN CaseIncidents ci ON ci.CaseID = c.CaseID AND ci.IncidentID = ie.IncidentID
WHERE c.CaseType = 'Criminal' AND s1.EventID = s2.EventID
  AND s1.PersonID <> s2.PersonID;

-- Question 14
SELECT c.CaseNumber, e.EvidenceID,
       CONCAT(p1.FirstName, ' ', p1.LastName) AS ProsecutionExpert,
       t1.Conclusion AS ProsecutionConclusion,
       CONCAT(p2.FirstName, ' ', p2.LastName) AS DefenseExpert,
       t2.Conclusion AS DefenseConclusion
FROM ExpertTestimony t1
JOIN ExpertTestimony t2 ON t1.CaseID = t2.CaseID AND t1.ExaminerID <> t2.ExaminerID
JOIN Cases c ON t1.CaseID = c.CaseID
JOIN ForensicExaminations f1 ON t1.ExamID = f1.ExamID
JOIN ForensicExaminations f2 ON t2.ExamID = f2.ExamID AND f1.EvidenceID = f2.EvidenceID
JOIN Evidence e ON f1.EvidenceID = e.EvidenceID
JOIN People p1 ON t1.ExaminerID = p1.PersonID
JOIN People p2 ON t2.ExaminerID = p2.PersonID
WHERE c.CaseType = 'Criminal'
  AND LOWER(t1.PresentedBy) = 'prosecution'
  AND LOWER(t2.PresentedBy) = 'defense'
  AND NULLIF(TRIM(t1.Conclusion), '') IS NOT NULL
  AND NULLIF(TRIM(t2.Conclusion), '') IS NOT NULL
  AND BINARY TRIM(t1.Conclusion) <> BINARY TRIM(t2.Conclusion);

-- Question 15
SELECT DISTINCT c.CaseNumber, sf.FootageID, sf.CameraLocation,
       sf.RecordingStart, sf.RecordingEnd,
       CONCAT(p.FirstName, ' ', p.LastName) AS IdentifiedPerson,
       fi.AppearanceTime, fi.Description AS AppearanceDescription,
       sf.Description AS RecordingDescription
FROM Cases c
JOIN EvidenceUsage eu ON c.CaseID = eu.CaseID
JOIN SurveillanceFootage sf ON eu.EvidenceID = sf.EvidenceID
LEFT JOIN FootageIndividuals fi ON sf.FootageID = fi.FootageID
LEFT JOIN People p ON fi.PersonID = p.PersonID
WHERE c.CaseType = 'Criminal'
ORDER BY c.CaseNumber, sf.FootageID, fi.AppearanceTime;

-- Question 16
SELECT c.CaseNumber, cm.CommunicationType, cm.CommunicationTime,
       CONCAT(s.FirstName, ' ', s.LastName) AS Sender,
       CONCAT(r.FirstName, ' ', r.LastName) AS Receiver,
       cm.Content, eu.Description AS RelevantAllegations,
       ea.Status AS AdmissibilityStatus, ea.ExclusionReason
FROM Communications cm
JOIN EvidenceUsage eu ON cm.EvidenceID = eu.EvidenceID
JOIN Cases c ON eu.CaseID = c.CaseID
LEFT JOIN People s ON cm.SenderID = s.PersonID
LEFT JOIN People r ON cm.ReceiverID = r.PersonID
LEFT JOIN EvidenceAdmissibility ea ON ea.EvidenceID = cm.EvidenceID AND ea.CaseID = c.CaseID
ORDER BY c.CaseNumber, cm.CommunicationTime;

-- Question 17
SELECT c.CaseNumber, e.EvidenceID, de.DigitalType,
       de.AuthenticationStatus, de.IntegrityConcern, de.ChallengeReason,
       m.MotionType, m.LegalBasis AS AllegedDefect,
       fe.ExamType, fe.Findings, fe.Conclusion,
       m.Ruling, m.RulingScope, ea.Status AS AdmissibilityStatus
FROM Cases c
JOIN Motions m ON c.CaseID = m.CaseID
JOIN MotionEvidence me ON m.MotionID = me.MotionID
JOIN Evidence e ON me.EvidenceID = e.EvidenceID
JOIN DigitalEvidence de ON e.EvidenceID = de.EvidenceID
LEFT JOIN ForensicExaminations fe ON e.EvidenceID = fe.EvidenceID
LEFT JOIN EvidenceAdmissibility ea ON ea.MotionID = m.MotionID AND ea.EvidenceID = e.EvidenceID
WHERE LOWER(m.LegalBasis) LIKE '%authentic%'
   OR LOWER(m.LegalBasis) LIKE '%integrity%'
   OR LOWER(m.MotionType) LIKE '%authentic%';

-- Question 18
SELECT c.CaseNumber, m.MotionID,
       CONCAT(p.FirstName, ' ', p.LastName) AS MovingParty, cp.ParticipantRole AS MovingPartyRole,
       e.EvidenceID, e.Description AS ChallengedEvidence,
       m.LegalBasis, m.FilingDate, m.Ruling, m.RulingScope, m.RulingDate
FROM Motions m
JOIN Cases c ON m.CaseID = c.CaseID
JOIN CaseParticipants cp ON m.FiledBy = cp.ParticipantID
JOIN People p ON cp.PersonID = p.PersonID
LEFT JOIN MotionEvidence me ON m.MotionID = me.MotionID
LEFT JOIN Evidence e ON me.EvidenceID = e.EvidenceID
WHERE c.CaseType = 'Criminal' AND LOWER(m.MotionType) LIKE '%suppress%';

-- Question 19
SELECT c.CaseNumber, m.MotionType, m.LegalBasis AS SupportingAllegations,
       m.FilingDate, h.HearingDate, h.Outcome AS HearingOutcome,
       m.Ruling AS FinalDecision, m.RulingScope, m.RulingDate
FROM Cases c
JOIN Motions m ON c.CaseID = m.CaseID
LEFT JOIN Hearings h ON h.CaseID = c.CaseID
WHERE c.CaseType = 'Civil'
  AND (LOWER(m.MotionType) LIKE '%restraining%'
       OR LOWER(m.MotionType) LIKE '%injunction%');

-- Question 20
SELECT c.CaseNumber, ct.CourtName AS OriginalCourt,
       c.FinalDisposition AS OriginalJudgment, c.DispositionDate AS OriginalDispositionDate,
       a.FilingDate AS AppealFilingDate, a.Grounds, a.IssuesReviewed,
       act.CourtName AS AppellateCourt, a.Decision, a.DecisionDate,
       c.CaseStatus AS OriginalCaseStatus
FROM Appeals a
JOIN Cases c ON a.OriginalCaseID = c.CaseID
JOIN Courts ct ON c.CourtID = ct.CourtID
JOIN Courts act ON a.AppellateCourtID = act.CourtID
ORDER BY a.FilingDate;

-- Question 21
SELECT c.CaseNumber, CONCAT(p.FirstName, ' ', p.LastName) AS Defendant,
       ch.OffenseName, v.VerdictType, v.VerdictDate,
       s.SentenceType, s.SentenceLength, s.SentencingDate
FROM Charges ch
JOIN Cases c ON ch.CaseID = c.CaseID
JOIN CaseParticipants cp ON ch.DefendantID = cp.ParticipantID
JOIN People p ON cp.PersonID = p.PersonID
JOIN Verdicts v ON ch.ChargeID = v.ChargeID
LEFT JOIN Sentences s ON s.DefendantID = cp.ParticipantID AND s.CaseID = c.CaseID
   AND LOWER(v.VerdictType) IN ('guilty', 'guilty plea')
WHERE c.CaseType = 'Criminal'
  AND EXISTS (
      SELECT 1 FROM Charges cg JOIN Verdicts vg ON cg.ChargeID = vg.ChargeID
      WHERE cg.CaseID = ch.CaseID AND cg.DefendantID = ch.DefendantID
        AND LOWER(vg.VerdictType) IN ('guilty', 'guilty plea')
  )
  AND EXISTS (
      SELECT 1 FROM Charges ca JOIN Verdicts va ON ca.ChargeID = va.ChargeID
      WHERE ca.CaseID = ch.CaseID AND ca.DefendantID = ch.DefendantID
        AND LOWER(va.VerdictType) IN ('not guilty', 'acquitted')
  )
ORDER BY c.CaseNumber, cp.ParticipantID, ch.ChargeID;

-- Question 22
SELECT c.CaseNumber,
       GROUP_CONCAT(DISTINCT cl.ClaimType ORDER BY cl.ClaimType SEPARATOR ', ') AS ClaimTypes,
       GROUP_CONCAT(DISTINCT d.DamageType ORDER BY d.DamageType SEPARATOR ', ') AS DamageTypes,
       SUM(d.AmountRequested) AS AmountRequested, SUM(d.AmountAwarded) AS AmountAwarded,
       ROUND(100.0 * (SUM(d.AmountAwarded) - SUM(d.AmountRequested))
             / NULLIF(SUM(d.AmountRequested), 0), 2) AS PercentageDifference
FROM Cases c
JOIN CivilClaims cl ON c.CaseID = cl.CaseID
LEFT JOIN Damages d ON cl.ClaimID = d.ClaimID
WHERE c.CaseType = 'Civil' AND c.DispositionDate IS NOT NULL
GROUP BY c.CaseID, c.CaseNumber
HAVING COUNT(*) = COUNT(d.AmountRequested) AND COUNT(*) = COUNT(d.AmountAwarded)
   AND SUM(d.AmountRequested) <> SUM(d.AmountAwarded)
ORDER BY c.CaseNumber;

-- Question 23
SELECT c.CaseNumber, i.IncidentID, CONCAT(p.FirstName, ' ', p.LastName) AS Defendant,
       ch.OffenseName, ch.ChargeStatus, v.VerdictType,
       e.EvidenceID, eu.UsageType, eu.Description AS EvidenceUsage
FROM Cases c
JOIN CaseIncidents ci ON c.CaseID = ci.CaseID
JOIN Incidents i ON ci.IncidentID = i.IncidentID
JOIN Charges ch ON ch.CaseID = c.CaseID
JOIN CaseParticipants cp ON ch.DefendantID = cp.ParticipantID
JOIN People p ON cp.PersonID = p.PersonID
LEFT JOIN Verdicts v ON ch.ChargeID = v.ChargeID
LEFT JOIN EvidenceUsage eu ON eu.CaseID = c.CaseID
   AND (eu.DefendantID = ch.DefendantID OR eu.ChargeID = ch.ChargeID)
   AND (eu.ChargeID IS NULL OR eu.ChargeID = ch.ChargeID)
LEFT JOIN Evidence e ON eu.EvidenceID = e.EvidenceID AND e.IncidentID = i.IncidentID
WHERE c.CaseType = 'Criminal'
  AND c.DispositionDate IS NOT NULL
  AND (SELECT COUNT(*) FROM CaseIncidents WHERE CaseID = c.CaseID) = 1
  AND LOWER(COALESCE(v.VerdictType, ch.ChargeStatus, 'pending')) <> 'pending'
  AND EXISTS (
      SELECT 1 FROM Charges ch2
      LEFT JOIN Verdicts v2 ON ch2.ChargeID = v2.ChargeID
      WHERE ch2.CaseID = c.CaseID AND ch2.DefendantID <> ch.DefendantID
        AND LOWER(COALESCE(v2.VerdictType, ch2.ChargeStatus, 'pending')) <> 'pending'
        AND COALESCE(v2.VerdictType, ch2.ChargeStatus) <> COALESCE(v.VerdictType, ch.ChargeStatus)
  )
ORDER BY c.CaseNumber, ch.DefendantID, ch.ChargeID;

-- Question 24
SELECT l.LabName, CONCAT(p.FirstName, ' ', p.LastName) AS Examiner,
       ea.ExclusionReason, COUNT(DISTINCT ea.AdmissibilityID) AS ExclusionCount
FROM EvidenceAdmissibility ea
JOIN ForensicExaminations fe ON ea.EvidenceID = fe.EvidenceID
JOIN Laboratories l ON fe.LabID = l.LabID
JOIN People p ON fe.ExaminerID = p.PersonID
WHERE LOWER(ea.Status) = 'excluded'
GROUP BY l.LabID, l.LabName, p.PersonID, p.FirstName, p.LastName, ea.ExclusionReason
ORDER BY ExclusionCount DESC;

-- Question 25
SELECT DISTINCT c.CaseNumber, e.EvidenceID, w.WeaponType,
       fe.Findings AS BallisticFindings, fe.Conclusion AS BallisticConclusion,
       CONCAT(p.FirstName, ' ', p.LastName) AS Witness,
       ws.StatementText, ws.StatementDate
FROM Cases c
JOIN CaseIncidents ci ON c.CaseID = ci.CaseID
JOIN Incidents i ON ci.IncidentID = i.IncidentID
JOIN Evidence e ON e.IncidentID = i.IncidentID
JOIN Weapons w ON e.EvidenceID = w.EvidenceID
JOIN ForensicExaminations fe ON fe.EvidenceID = e.EvidenceID
JOIN WitnessStatements ws ON ws.CaseID = c.CaseID AND LOWER(ws.StatementType) = 'eyewitness'
JOIN IncidentEvents ev ON ev.EventID = ws.EventID AND ev.IncidentID = i.IncidentID
JOIN People p ON ws.PersonID = p.PersonID
WHERE c.CaseType = 'Criminal'
  AND LOWER(i.IncidentType) LIKE '%homicide%'
  AND (LOWER(w.WeaponType) LIKE '%gun%' OR LOWER(w.WeaponType) LIKE '%firearm%'
       OR LOWER(w.WeaponType) LIKE '%pistol%' OR LOWER(w.WeaponType) LIKE '%rifle%')
  AND LOWER(fe.ExamType) LIKE '%ballistic%';

-- Question 26
SELECT e.EvidenceID, e.IncidentID, c.CaseNumber, c.CaseType,
       eu.UsageType, eu.Description AS EvidenceUse,
       a.AppealID, a.Grounds AS AppealGrounds, a.Decision AS AppealDecision
FROM Evidence e
JOIN EvidenceUsage eu ON e.EvidenceID = eu.EvidenceID
JOIN Cases c ON eu.CaseID = c.CaseID
LEFT JOIN Appeals a ON c.CaseID = a.OriginalCaseID
WHERE e.EvidenceID IN (
    SELECT EvidenceID FROM EvidenceUsage
    GROUP BY EvidenceID HAVING COUNT(DISTINCT CaseID) > 1
)
ORDER BY e.EvidenceID, c.CaseNumber, a.AppealID;
