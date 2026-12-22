-- MySQL 5.7. Each query runs independently. Filters are optional dashboard markers.
-- A01 | Filing-to-disposition duration by criminal offense category and jurisdiction.
SELECT ct.Jurisdiction, oc.OffenseCategory, COUNT(*) AS CaseCount,
       COUNT(CASE WHEN c.DispositionDate >= c.FilingDate THEN 1 END) AS ValidDurationCount,
       SUM(c.DispositionDate IS NULL) AS MissingDispositionDateCount,
       SUM(c.DispositionDate < c.FilingDate) AS InvalidDateCount,
       AVG(CASE WHEN c.DispositionDate >= c.FilingDate THEN DATEDIFF(c.DispositionDate,c.FilingDate) END) AS AvgDays,
       STDDEV_SAMP(CASE WHEN c.DispositionDate >= c.FilingDate THEN DATEDIFF(c.DispositionDate,c.FilingDate) END) AS StdDevDays
FROM Cases c JOIN Courts ct ON ct.CourtID=c.CourtID
JOIN (SELECT DISTINCT CaseID, OffenseCategory FROM Charges) oc ON oc.CaseID=c.CaseID
WHERE c.CaseType='Criminal' AND /* CASE_FILTER */ 1=1
GROUP BY ct.Jurisdiction, oc.OffenseCategory;

-- A02 | Criminal case dispositions, including missing outcomes; one row per case.
SELECT ct.Jurisdiction, COALESCE(NULLIF(TRIM(c.FinalDisposition),''),'Not recorded') AS Disposition,
       COUNT(*) AS CaseCount
FROM Cases c JOIN Courts ct ON ct.CourtID=c.CourtID
WHERE c.CaseType='Criminal' AND /* CASE_FILTER */ 1=1
GROUP BY ct.Jurisdiction, COALESCE(NULLIF(TRIM(c.FinalDisposition),''),'Not recorded');

-- A03 | Ever-excluded evidence-case pairs by laboratory and examination type.
SELECT l.LabID, l.LabName, f.ExamType, COUNT(*) AS EvidenceCaseCount,
       SUM(a.EverExcluded) AS EverExcludedCount,
       SUM(a.EverExcluded=1 AND a.EverAdmitted=1) AS MixedStatusCount,
       100.0*SUM(a.EverExcluded)/COUNT(*) AS ExcludedPercent
FROM (SELECT EvidenceID, CaseID,
             MAX(LOWER(TRIM(Status))='excluded') AS EverExcluded,
             MAX(LOWER(TRIM(Status))='admitted') AS EverAdmitted
      FROM EvidenceAdmissibility GROUP BY EvidenceID, CaseID) a
JOIN (SELECT DISTINCT EvidenceID, LabID, ExamType FROM ForensicExaminations) f ON f.EvidenceID=a.EvidenceID
JOIN Laboratories l ON l.LabID=f.LabID
JOIN Cases c ON c.CaseID=a.CaseID
WHERE /* CASE_FILTER */ 1=1
GROUP BY l.LabID, l.LabName, f.ExamType;

-- A04 | Documentation-screen flags and ever-excluded evidence-case pairs.
SELECT CASE WHEN cc.EvidenceID IS NULL THEN 'No custody records'
            WHEN cc.Flagged=1 THEN 'Documentation flag'
            ELSE 'No documentation flag' END AS CustodyGroup,
       COUNT(*) AS EvidenceCaseCount, SUM(a.EverExcluded) AS EverExcludedCount,
       100.0*SUM(a.EverExcluded)/COUNT(*) AS ExcludedPercent
FROM (SELECT EvidenceID, CaseID, MAX(LOWER(TRIM(Status))='excluded') AS EverExcluded
      FROM EvidenceAdmissibility GROUP BY EvidenceID, CaseID) a
JOIN Cases c ON c.CaseID=a.CaseID
LEFT JOIN (SELECT EvidenceID,
           MAX(FromPersonID IS NULL OR NULLIF(TRIM(TransferReason),'') IS NULL
               OR COALESCE(LOWER(TRIM(DocumentationStatus)),'') NOT IN ('signed','complete','verified')) AS Flagged
           FROM ChainOfCustody GROUP BY EvidenceID) cc ON cc.EvidenceID=a.EvidenceID
WHERE /* CASE_FILTER */ 1=1
GROUP BY CASE WHEN cc.EvidenceID IS NULL THEN 'No custody records'
              WHEN cc.Flagged=1 THEN 'Documentation flag' ELSE 'No documentation flag' END;

-- A05 | Paired, fully recorded nonnegative claim totals; missing awards are not zero.
SELECT cl.ClaimType, COUNT(*) AS ClaimCount,
       SUM(CASE WHEN d.Eligible=1 THEN 1 ELSE 0 END) AS PairedClaimCount,
       AVG(CASE WHEN d.Eligible=1 THEN d.Requested END) AS AvgRequested,
       AVG(CASE WHEN d.Eligible=1 THEN d.Awarded END) AS AvgAwarded,
       100.0*SUM(CASE WHEN d.Eligible=1 THEN d.Awarded END)
         /NULLIF(SUM(CASE WHEN d.Eligible=1 THEN d.Requested END),0) AS AwardToRequestPercent
FROM CivilClaims cl JOIN Cases c ON c.CaseID=cl.CaseID
LEFT JOIN (SELECT ClaimID, SUM(AmountRequested) AS Requested, SUM(AmountAwarded) AS Awarded,
           MIN(CASE WHEN AmountRequested>=0 AND AmountAwarded>=0 THEN 1 ELSE 0 END) AS Eligible
           FROM Damages GROUP BY ClaimID) d ON d.ClaimID=cl.ClaimID
WHERE c.CaseType='Civil' AND /* CASE_FILTER */ 1=1
GROUP BY cl.ClaimType;

-- A06 | Case-level complexity proxies and duration; preaggregate independent children.
SELECT c.CaseID, c.CaseType,
       COALESCE(p.PersonCount,0) AS PersonCount, COALESCE(e.EvidenceCount,0) AS EvidenceCount,
       COALESCE(m.MotionCount,0) AS MotionCount, COALESCE(h.HearingCount,0) AS HearingCount,
       CASE WHEN c.DispositionDate>=c.FilingDate THEN DATEDIFF(c.DispositionDate,c.FilingDate) END AS DurationDays
FROM Cases c
LEFT JOIN (SELECT CaseID, COUNT(DISTINCT PersonID) AS PersonCount FROM CaseParticipants GROUP BY CaseID) p ON p.CaseID=c.CaseID
LEFT JOIN (SELECT CaseID, COUNT(*) AS EvidenceCount FROM EvidenceUsage GROUP BY CaseID) e ON e.CaseID=c.CaseID
LEFT JOIN (SELECT CaseID, COUNT(*) AS MotionCount FROM Motions GROUP BY CaseID) m ON m.CaseID=c.CaseID
LEFT JOIN (SELECT CaseID, COUNT(*) AS HearingCount FROM Hearings GROUP BY CaseID) h ON h.CaseID=c.CaseID
WHERE /* CASE_FILTER */ 1=1;

-- A07 | Recorded same-event witness conflicts among cases with comparable witnesses.
SELECT ct.Jurisdiction, COUNT(*) AS EligibleCaseCount,
       SUM(CASE WHEN conflicts.CaseID IS NOT NULL THEN 1 ELSE 0 END) AS ConflictCaseCount,
       SUM(COALESCE(conflicts.PairCount,0)) AS ConflictPairCount,
       100.0*SUM(CASE WHEN conflicts.CaseID IS NOT NULL THEN 1 ELSE 0 END)/COUNT(*) AS ConflictCasePercent
FROM Cases c JOIN Courts ct ON ct.CourtID=c.CourtID
JOIN (SELECT DISTINCT CaseID FROM WitnessStatements WHERE EventID IS NOT NULL
      GROUP BY CaseID, EventID HAVING COUNT(DISTINCT PersonID)>1) eligible ON eligible.CaseID=c.CaseID
LEFT JOIN (
    SELECT pairs.CaseID, COUNT(*) AS PairCount FROM (
        SELECT DISTINCT s1.CaseID, LEAST(s1.StatementID,s2.StatementID) AS FirstID,
                        GREATEST(s1.StatementID,s2.StatementID) AS SecondID
        FROM StatementConflicts sc
        JOIN WitnessStatements s1 ON s1.StatementID=sc.Statement1ID
        JOIN WitnessStatements s2 ON s2.StatementID=sc.Statement2ID
        WHERE s1.CaseID=s2.CaseID AND s1.EventID=s2.EventID AND s1.PersonID<>s2.PersonID
    ) pairs GROUP BY pairs.CaseID
) conflicts ON conflicts.CaseID=c.CaseID
WHERE c.CaseType='Criminal' AND /* CASE_FILTER */ 1=1
GROUP BY ct.Jurisdiction;

-- A08 | Shared evidence within explicitly related unordered case pairs.
SELECT c.CaseID AS FirstCaseID, c2.CaseID AS SecondCaseID,
       c.CaseType AS FirstCaseType, c2.CaseType AS SecondCaseType,
       COUNT(shared.EvidenceID) AS SharedEvidenceCount
FROM (SELECT DISTINCT LEAST(CaseID1,CaseID2) AS FirstID, GREATEST(CaseID1,CaseID2) AS SecondID
      FROM RelatedCases WHERE CaseID1<>CaseID2) r
JOIN Cases c ON c.CaseID=r.FirstID JOIN Cases c2 ON c2.CaseID=r.SecondID
LEFT JOIN (SELECT u1.CaseID AS FirstID, u2.CaseID AS SecondID, u1.EvidenceID
           FROM EvidenceUsage u1 JOIN EvidenceUsage u2 ON u1.EvidenceID=u2.EvidenceID AND u1.CaseID<u2.CaseID) shared
 ON shared.FirstID=r.FirstID AND shared.SecondID=r.SecondID
WHERE /* CASE_FILTER */ 1=1 AND /* SECOND_CASE_FILTER */ 1=1
GROUP BY c.CaseID, c2.CaseID, c.CaseType, c2.CaseType;

-- A09 | Suppression motion rulings and scope; retain motions without linked evidence.
SELECT COALESCE(NULLIF(TRIM(m.Ruling),''),'Not recorded') AS Ruling,
       COALESCE(NULLIF(TRIM(m.RulingScope),''),'Not recorded') AS RulingScope,
       COUNT(*) AS MotionCount, SUM(COALESCE(me.EvidenceCount,0)) AS EvidenceLinkCount,
       COUNT(CASE WHEN m.RulingDate>=m.FilingDate THEN 1 END) AS ValidDurationCount,
       AVG(CASE WHEN m.RulingDate>=m.FilingDate THEN DATEDIFF(m.RulingDate,m.FilingDate) END) AS AvgRulingDays
FROM Motions m JOIN Cases c ON c.CaseID=m.CaseID
LEFT JOIN (SELECT MotionID, COUNT(*) AS EvidenceCount FROM MotionEvidence GROUP BY MotionID) me ON me.MotionID=m.MotionID
WHERE c.CaseType='Criminal' AND LOCATE('suppress',LOWER(m.MotionType))>0 AND /* CASE_FILTER */ 1=1
GROUP BY COALESCE(NULLIF(TRIM(m.Ruling),''),'Not recorded'), COALESCE(NULLIF(TRIM(m.RulingScope),''),'Not recorded');

-- A10 | Appeal outcomes by original case type; one observation per appeal.
SELECT c.CaseType AS OriginalCaseType, COALESCE(NULLIF(TRIM(a.Decision),''),'Not recorded') AS Decision,
       COUNT(*) AS AppealCount, COUNT(DISTINCT c.CaseID) AS OriginalCaseCount,
       COUNT(CASE WHEN a.DecisionDate>=a.FilingDate THEN 1 END) AS ValidDurationCount,
       AVG(CASE WHEN a.DecisionDate>=a.FilingDate THEN DATEDIFF(a.DecisionDate,a.FilingDate) END) AS AvgDecisionDays
FROM Appeals a JOIN Cases c ON c.CaseID=a.OriginalCaseID
WHERE /* CASE_FILTER */ 1=1
GROUP BY c.CaseType, COALESCE(NULLIF(TRIM(a.Decision),''),'Not recorded');

-- A11 | Different expert conclusion text, not adjudicated scientific contradictions.
SELECT ct.Jurisdiction, COUNT(*) AS ComparableEvidenceCaseCount,
       SUM(x.DifferentText) AS DifferentTextCount,
       100.0*SUM(x.DifferentText)/COUNT(*) AS DifferentTextPercent
FROM (
 SELECT t1.CaseID, f1.EvidenceID,
        MAX(BINARY TRIM(t1.Conclusion) <> BINARY TRIM(t2.Conclusion)) AS DifferentText
 FROM ExpertTestimony t1 JOIN ExpertTestimony t2 ON t1.CaseID=t2.CaseID AND t1.ExaminerID<>t2.ExaminerID
 JOIN ForensicExaminations f1 ON f1.ExamID=t1.ExamID
 JOIN ForensicExaminations f2 ON f2.ExamID=t2.ExamID AND f2.EvidenceID=f1.EvidenceID
 WHERE LOWER(TRIM(t1.PresentedBy))='prosecution' AND LOWER(TRIM(t2.PresentedBy))='defense'
   AND NULLIF(TRIM(t1.Conclusion),'') IS NOT NULL AND NULLIF(TRIM(t2.Conclusion),'') IS NOT NULL
 GROUP BY t1.CaseID, f1.EvidenceID
) x JOIN Cases c ON c.CaseID=x.CaseID JOIN Courts ct ON ct.CourtID=c.CourtID
WHERE c.CaseType='Criminal' AND /* CASE_FILTER */ 1=1
GROUP BY ct.Jurisdiction;
