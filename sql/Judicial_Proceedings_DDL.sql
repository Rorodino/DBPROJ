-- Sample record: CourtID=1; CourtName=Baltimore City Circuit Court; Jurisdiction=Baltimore City;
--   CourtLevel=Circuit; Location=100 North Calvert Street
CREATE TABLE Courts (
    CourtID INTEGER NOT NULL,
    CourtName VARCHAR(150) NOT NULL,
    Jurisdiction VARCHAR(150) NOT NULL,
    CourtLevel VARCHAR(50) NOT NULL,
    Location VARCHAR(150) NOT NULL,
    PRIMARY KEY (CourtID)
);

-- Sample record: CaseID=101; CaseNumber=CR-2026-00142; CaseType=Criminal; CourtID=1; FilingDate=2026-03-10;
--   CaseStatus=Open; FinalDisposition=Guilty; DispositionDate=2026-11-18
CREATE TABLE Cases (
    CaseID INTEGER NOT NULL,
    CaseNumber VARCHAR(50) NOT NULL,
    CaseType VARCHAR(50) NOT NULL,
    CourtID INTEGER NOT NULL,
    FilingDate DATE NOT NULL,
    CaseStatus VARCHAR(50) NOT NULL,
    FinalDisposition VARCHAR(100),
    DispositionDate DATE,
    PRIMARY KEY (CaseID),
    UNIQUE (CaseNumber),
    FOREIGN KEY (CourtID) REFERENCES Courts(CourtID)
);

-- Sample record: PersonID=501; FirstName=Jordan; LastName=Lee; DateOfBirth=1992-07-14; Sex=Female
CREATE TABLE People (
    PersonID INTEGER NOT NULL,
    FirstName VARCHAR(100) NOT NULL,
    LastName VARCHAR(100) NOT NULL,
    DateOfBirth DATE,
    Sex VARCHAR(20),
    PRIMARY KEY (PersonID)
);

-- Sample record: ParticipantID=7001; CaseID=101; PersonID=501; ParticipantRole=Defendant
CREATE TABLE CaseParticipants (
    ParticipantID INTEGER NOT NULL,
    CaseID INTEGER NOT NULL,
    PersonID INTEGER NOT NULL,
    ParticipantRole VARCHAR(50) NOT NULL,
    PRIMARY KEY (ParticipantID),
    UNIQUE (ParticipantID, CaseID),
    UNIQUE (CaseID, ParticipantID),
    UNIQUE (CaseID, PersonID, ParticipantRole),
    FOREIGN KEY (CaseID) REFERENCES Cases(CaseID),
    FOREIGN KEY (PersonID) REFERENCES People(PersonID)
);

-- Sample record: IncidentID=201; IncidentType=Homicide; IncidentDate=2026-02-20;
--   Description=Shooting outside a residence
CREATE TABLE Incidents (
    IncidentID INTEGER NOT NULL,
    IncidentType VARCHAR(100) NOT NULL,
    IncidentDate DATE NOT NULL,
    Description VARCHAR(1000),
    PRIMARY KEY (IncidentID)
);

-- Sample record: CaseID=101; IncidentID=201
CREATE TABLE CaseIncidents (
    CaseID INTEGER NOT NULL,
    IncidentID INTEGER NOT NULL,
    PRIMARY KEY (CaseID, IncidentID),
    FOREIGN KEY (CaseID) REFERENCES Cases(CaseID),
    FOREIGN KEY (IncidentID) REFERENCES Incidents(IncidentID)
);

-- Sample record: SceneID=301; IncidentID=201; Location=1200 East Pratt Street; SceneType=Outdoor;
--   DiscoveryDate=2026-02-20; Description=Sidewalk near the entrance
CREATE TABLE CrimeScenes (
    SceneID INTEGER NOT NULL,
    IncidentID INTEGER NOT NULL,
    Location VARCHAR(250) NOT NULL,
    SceneType VARCHAR(100),
    DiscoveryDate DATE,
    Description VARCHAR(1000),
    PRIMARY KEY (SceneID),
    UNIQUE (SceneID, IncidentID),
    UNIQUE (IncidentID, SceneID),
    FOREIGN KEY (IncidentID) REFERENCES Incidents(IncidentID)
);

-- Sample record: SceneID=301; PersonID=501; EstimatedArrival=2026-02-20 21:10:00;
--   EstimatedDeparture=2026-02-20 21:25:00; PresenceSource=Witness statement
CREATE TABLE SceneIndividuals (
    SceneID INTEGER NOT NULL,
    PersonID INTEGER NOT NULL,
    EstimatedArrival TIMESTAMP NULL,
    EstimatedDeparture TIMESTAMP NULL,
    PresenceSource VARCHAR(250),
    PRIMARY KEY (SceneID, PersonID),
    FOREIGN KEY (SceneID) REFERENCES CrimeScenes(SceneID),
    FOREIGN KEY (PersonID) REFERENCES People(PersonID)
);

-- Sample record: EventID=401; IncidentID=201; SceneID=301; EventDescription=Single gunshot heard;
--   EstimatedTime=2026-02-20 21:15:00
CREATE TABLE IncidentEvents (
    EventID INTEGER NOT NULL,
    IncidentID INTEGER NOT NULL,
    SceneID INTEGER NULL,
    EventDescription VARCHAR(1000) NOT NULL,
    EstimatedTime TIMESTAMP NULL,
    PRIMARY KEY (EventID),
    UNIQUE (EventID, IncidentID),
    FOREIGN KEY (IncidentID) REFERENCES Incidents(IncidentID),
    FOREIGN KEY (IncidentID, SceneID) REFERENCES CrimeScenes(IncidentID, SceneID)
);

-- Sample record: EvidenceID=801; IncidentID=201; SceneID=301; EvidenceType=Firearm;
--   Description=Semiautomatic pistol recovered; CollectionDate=2026-02-20;
--   CollectionLocation=1200 East Pratt Street; CollectedBy=502
CREATE TABLE Evidence (
    EvidenceID INTEGER NOT NULL,
    IncidentID INTEGER NULL,
    SceneID INTEGER NULL,
    EvidenceType VARCHAR(50) NOT NULL,
    Description VARCHAR(1000),
    CollectionDate DATE,
    CollectionLocation VARCHAR(250),
    CollectedBy INTEGER,
    PRIMARY KEY (EvidenceID),
    UNIQUE (EvidenceID, IncidentID),
    FOREIGN KEY (IncidentID) REFERENCES Incidents(IncidentID),
    FOREIGN KEY (IncidentID, SceneID) REFERENCES CrimeScenes(IncidentID, SceneID),
    FOREIGN KEY (CollectedBy) REFERENCES People(PersonID)
);

-- Sample record: EvidenceID=801; WeaponType=9mm handgun; Manufacturer=Glock; Model=G19; SerialNumber=ABC123456;
--   WeaponCondition=Operational
CREATE TABLE Weapons (
    EvidenceID INTEGER NOT NULL,
    WeaponType VARCHAR(100) NOT NULL,
    Manufacturer VARCHAR(150),
    Model VARCHAR(100),
    SerialNumber VARCHAR(100),
    WeaponCondition VARCHAR(100),
    PRIMARY KEY (EvidenceID),
    FOREIGN KEY (EvidenceID) REFERENCES Evidence(EvidenceID)
);

-- Sample record: EvidenceID=802; SampleType=Blood; CollectionSite=Right upper arm; PreservationMethod=Refrigerated
CREATE TABLE BiologicalEvidence (
    EvidenceID INTEGER NOT NULL,
    SampleType VARCHAR(100) NOT NULL,
    CollectionSite VARCHAR(250),
    PreservationMethod VARCHAR(150),
    PRIMARY KEY (EvidenceID),
    FOREIGN KEY (EvidenceID) REFERENCES Evidence(EvidenceID)
);

-- Sample record: LabID=901; LabName=State DNA Laboratory; Location=Baltimore, Maryland;
--   AgencyType=State forensic laboratory
CREATE TABLE Laboratories (
    LabID INTEGER NOT NULL,
    LabName VARCHAR(150) NOT NULL,
    Location VARCHAR(150),
    AgencyType VARCHAR(100),
    PRIMARY KEY (LabID)
);

-- Sample record: ExamID=1001; EvidenceID=801; ExaminerID=503; LabID=901; ExamType=Ballistics; ExamDate=2026-03-02;
--   Findings=Firing pin matched cartridge case; Conclusion=Weapon fired the cartridge
CREATE TABLE ForensicExaminations (
    ExamID INTEGER NOT NULL,
    EvidenceID INTEGER NOT NULL,
    ExaminerID INTEGER NOT NULL,
    LabID INTEGER NOT NULL,
    ExamType VARCHAR(100) NOT NULL,
    ExamDate DATE,
    Findings VARCHAR(2000),
    Conclusion VARCHAR(2000),
    PRIMARY KEY (ExamID),
    UNIQUE (ExaminerID, ExamID),
    FOREIGN KEY (EvidenceID) REFERENCES Evidence(EvidenceID),
    FOREIGN KEY (ExaminerID) REFERENCES People(PersonID),
    FOREIGN KEY (LabID) REFERENCES Laboratories(LabID)
);

-- Sample record: ResultID=1101; ExamID=1002; Substance=Fentanyl; Concentration=12.5000; Unit=ng/mL;
--   Findings=Elevated concentration
CREATE TABLE ToxicologyResults (
    ResultID INTEGER NOT NULL,
    ExamID INTEGER NOT NULL,
    Substance VARCHAR(150) NOT NULL,
    Concentration DECIMAL(12,4),
    Unit VARCHAR(50),
    Findings VARCHAR(1000),
    PRIMARY KEY (ResultID),
    FOREIGN KEY (ExamID) REFERENCES ForensicExaminations(ExamID)
);

-- Sample record: FindingID=1201; CaseID=101; PersonID=501; ExaminerID=504; FindingType=Injury examination;
--   Findings=Two gunshot wounds observed; FindingDate=2026-02-20; InjuryType=Gunshot wound;
--   AnatomicalLocation=Left shoulder; InjurySeverity=Serious; SuspectedCause=Gunshot;
--   ForensicSupport=Supported by clothing defect and wound track
CREATE TABLE MedicalFindings (
    FindingID INTEGER NOT NULL,
    CaseID INTEGER NOT NULL,
    PersonID INTEGER NOT NULL,
    ExaminerID INTEGER NOT NULL,
    FindingType VARCHAR(100),
    Findings VARCHAR(2000),
    FindingDate DATE,
    InjuryType VARCHAR(100),
    AnatomicalLocation VARCHAR(150),
    InjurySeverity VARCHAR(50),
    SuspectedCause VARCHAR(250),
    ForensicSupport VARCHAR(100),
    PRIMARY KEY (FindingID),
    FOREIGN KEY (CaseID) REFERENCES Cases(CaseID),
    FOREIGN KEY (PersonID) REFERENCES People(PersonID),
    FOREIGN KEY (ExaminerID) REFERENCES People(PersonID)
);

-- Sample record: CustodyID=1301; EvidenceID=801; FromPersonID=502; ToPersonID=503;
--   TransferTime=2026-02-20 22:30:00; TransferReason=Laboratory examination; DocumentationStatus=Signed
CREATE TABLE ChainOfCustody (
    CustodyID INTEGER NOT NULL,
    EvidenceID INTEGER NOT NULL,
    FromPersonID INTEGER,
    ToPersonID INTEGER NOT NULL,
    TransferTime TIMESTAMP NOT NULL,
    TransferReason VARCHAR(500),
    DocumentationStatus VARCHAR(100),
    PRIMARY KEY (CustodyID),
    FOREIGN KEY (EvidenceID) REFERENCES Evidence(EvidenceID),
    FOREIGN KEY (FromPersonID) REFERENCES People(PersonID),
    FOREIGN KEY (ToPersonID) REFERENCES People(PersonID)
);

-- Sample record: StatementID=1401; CaseID=101; PersonID=505; EventID=401; StatementDate=2026-02-21;
--   StatementText=I heard a gunshot from the alley.; StatementType=Eyewitness
CREATE TABLE WitnessStatements (
    StatementID INTEGER NOT NULL,
    CaseID INTEGER NOT NULL,
    PersonID INTEGER NOT NULL,
    EventID INTEGER,
    StatementDate DATE,
    StatementText VARCHAR(4000) NOT NULL,
    StatementType VARCHAR(100),
    PRIMARY KEY (StatementID),
    FOREIGN KEY (CaseID) REFERENCES Cases(CaseID),
    FOREIGN KEY (PersonID) REFERENCES People(PersonID),
    FOREIGN KEY (EventID) REFERENCES IncidentEvents(EventID)
);

-- Sample record: ConflictID=1501; Statement1ID=1401; Statement2ID=1402;
--   ConflictDescription=Witnesses disagree on direction
CREATE TABLE StatementConflicts (
    ConflictID INTEGER NOT NULL,
    Statement1ID INTEGER NOT NULL,
    Statement2ID INTEGER NOT NULL,
    ConflictDescription VARCHAR(2000),
    PRIMARY KEY (ConflictID),
    UNIQUE (Statement1ID, Statement2ID),
    FOREIGN KEY (Statement1ID) REFERENCES WitnessStatements(StatementID),
    FOREIGN KEY (Statement2ID) REFERENCES WitnessStatements(StatementID)
);

-- Sample record: TestimonyID=1601; CaseID=101; ExaminerID=503; ExamID=1001; PresentedBy=Prosecution;
--   TestimonyDate=2026-10-15; Conclusion=Match established
CREATE TABLE ExpertTestimony (
    TestimonyID INTEGER NOT NULL,
    CaseID INTEGER NOT NULL,
    ExaminerID INTEGER NOT NULL,
    ExamID INTEGER,
    PresentedBy VARCHAR(100),
    TestimonyDate DATE,
    Conclusion VARCHAR(2000),
    PRIMARY KEY (TestimonyID),
    FOREIGN KEY (CaseID) REFERENCES Cases(CaseID),
    FOREIGN KEY (ExaminerID) REFERENCES People(PersonID),
    FOREIGN KEY (ExaminerID, ExamID) REFERENCES ForensicExaminations(ExaminerID, ExamID)
);

-- Sample record: EvidenceID=803; DigitalType=Text message export; SourceDevice=Apple iPhone;
--   EvidenceTimestamp=2026-02-20 20:45:00; FileFormat=PDF; AuthenticationStatus=Verified;
--   IntegrityConcern=Metadata inconsistent; ChallengeReason=Device copy may have been altered
CREATE TABLE DigitalEvidence (
    EvidenceID INTEGER NOT NULL,
    DigitalType VARCHAR(100) NOT NULL,
    SourceDevice VARCHAR(250),
    EvidenceTimestamp TIMESTAMP NULL,
    FileFormat VARCHAR(50),
    AuthenticationStatus VARCHAR(100),
    IntegrityConcern VARCHAR(100),
    ChallengeReason VARCHAR(1000),
    PRIMARY KEY (EvidenceID),
    FOREIGN KEY (EvidenceID) REFERENCES Evidence(EvidenceID)
);

-- Sample record: CommunicationID=1701; EvidenceID=803; SenderID=501; ReceiverID=505;
--   CommunicationType=Text message; CommunicationTime=2026-02-20 19:30:00; Content=Meet me near the store
CREATE TABLE Communications (
    CommunicationID INTEGER NOT NULL,
    EvidenceID INTEGER NOT NULL,
    SenderID INTEGER,
    ReceiverID INTEGER,
    CommunicationType VARCHAR(100),
    CommunicationTime TIMESTAMP NULL,
    Content VARCHAR(4000),
    PRIMARY KEY (CommunicationID),
    FOREIGN KEY (EvidenceID) REFERENCES DigitalEvidence(EvidenceID),
    FOREIGN KEY (SenderID) REFERENCES People(PersonID),
    FOREIGN KEY (ReceiverID) REFERENCES People(PersonID)
);

-- Sample record: FootageID=1801; EvidenceID=804; CameraLocation=Store entrance; RecordingStart=2026-02-20 20:50:00;
--   RecordingEnd=2026-02-20 21:20:00; Description=Exterior camera footage
CREATE TABLE SurveillanceFootage (
    FootageID INTEGER NOT NULL,
    EvidenceID INTEGER NOT NULL,
    CameraLocation VARCHAR(250),
    RecordingStart TIMESTAMP NULL,
    RecordingEnd TIMESTAMP NULL,
    Description VARCHAR(1000),
    PRIMARY KEY (FootageID),
    FOREIGN KEY (EvidenceID) REFERENCES DigitalEvidence(EvidenceID)
);

-- Sample record: FootageID=1801; PersonID=501; AppearanceTime=2026-02-20 21:10:00;
--   Description=Wearing a dark jacket
CREATE TABLE FootageIndividuals (
    FootageID INTEGER NOT NULL,
    PersonID INTEGER NOT NULL,
    AppearanceTime TIMESTAMP NOT NULL,
    Description VARCHAR(1000),
    PRIMARY KEY (FootageID, PersonID, AppearanceTime),
    FOREIGN KEY (FootageID) REFERENCES SurveillanceFootage(FootageID),
    FOREIGN KEY (PersonID) REFERENCES People(PersonID)
);

-- Sample record: HearingID=1901; CaseID=101; CourtID=1; HearingDate=2026-09-08; HearingType=Motion hearing;
--   Outcome=Motion granted
CREATE TABLE Hearings (
    HearingID INTEGER NOT NULL,
    CaseID INTEGER NOT NULL,
    CourtID INTEGER NOT NULL,
    HearingDate DATE NOT NULL,
    HearingType VARCHAR(100),
    Outcome VARCHAR(1000),
    PRIMARY KEY (HearingID),
    FOREIGN KEY (CaseID) REFERENCES Cases(CaseID),
    FOREIGN KEY (CourtID) REFERENCES Courts(CourtID)
);

-- Sample record: MotionID=2001; CaseID=101; FiledBy=7001; MotionType=Motion to suppress evidence;
--   FilingDate=2026-07-12; LegalBasis=Illegal search; Ruling=Granted; RulingScope=Granted in part;
--   RulingDate=2026-08-02
CREATE TABLE Motions (
    MotionID INTEGER NOT NULL,
    CaseID INTEGER NOT NULL,
    FiledBy INTEGER NOT NULL,
    MotionType VARCHAR(150) NOT NULL,
    FilingDate DATE NOT NULL,
    LegalBasis VARCHAR(2000),
    Ruling VARCHAR(100),
    RulingScope VARCHAR(100),
    RulingDate DATE,
    PRIMARY KEY (MotionID),
    UNIQUE (CaseID, MotionID),
    FOREIGN KEY (CaseID) REFERENCES Cases(CaseID),
    FOREIGN KEY (CaseID, FiledBy) REFERENCES CaseParticipants(CaseID, ParticipantID)
);

-- Sample record: MotionID=2001; EvidenceID=801
CREATE TABLE MotionEvidence (
    MotionID INTEGER NOT NULL,
    EvidenceID INTEGER NOT NULL,
    PRIMARY KEY (MotionID, EvidenceID),
    FOREIGN KEY (MotionID) REFERENCES Motions(MotionID),
    FOREIGN KEY (EvidenceID) REFERENCES Evidence(EvidenceID)
);

-- Sample record: AdmissibilityID=2101; EvidenceID=801; CaseID=101; MotionID=2001; Status=Admitted;
--   ExclusionReason=Obtained without warrant
CREATE TABLE EvidenceAdmissibility (
    AdmissibilityID INTEGER NOT NULL,
    EvidenceID INTEGER NOT NULL,
    CaseID INTEGER NOT NULL,
    MotionID INTEGER,
    Status VARCHAR(100) NOT NULL,
    ExclusionReason VARCHAR(1000),
    PRIMARY KEY (AdmissibilityID),
    FOREIGN KEY (EvidenceID) REFERENCES Evidence(EvidenceID),
    FOREIGN KEY (CaseID) REFERENCES Cases(CaseID),
    FOREIGN KEY (CaseID, MotionID) REFERENCES Motions(CaseID, MotionID)
);

-- Sample record: ChargeID=2201; CaseID=101; DefendantID=7001; OffenseName=First-degree murder;
--   OffenseCategory=Homicide; Statute=MD Criminal Law 2-201; ChargeDate=2026-03-15; ArrestDate=2026-02-21;
--   ChargeStatus=Pending
CREATE TABLE Charges (
    ChargeID INTEGER NOT NULL,
    CaseID INTEGER NOT NULL,
    DefendantID INTEGER NOT NULL,
    OffenseName VARCHAR(150) NOT NULL,
    OffenseCategory VARCHAR(100) NOT NULL,
    Statute VARCHAR(100),
    ChargeDate DATE,
    ArrestDate DATE,
    ChargeStatus VARCHAR(100),
    PRIMARY KEY (ChargeID),
    UNIQUE (ChargeID, CaseID),
    UNIQUE (CaseID, ChargeID, DefendantID),
    FOREIGN KEY (CaseID) REFERENCES Cases(CaseID),
    FOREIGN KEY (CaseID, DefendantID) REFERENCES CaseParticipants(CaseID, ParticipantID)
);

-- Sample record: EvidenceID=801; CaseID=101; ChargeID=2201; DefendantID=7001; UsageType=Forensic exhibit;
--   Description=Links defendant to weapon
CREATE TABLE EvidenceUsage (
    EvidenceID INTEGER NOT NULL,
    CaseID INTEGER NOT NULL,
    ChargeID INTEGER,
    DefendantID INTEGER,
    UsageType VARCHAR(150),
    Description VARCHAR(1000),
    PRIMARY KEY (EvidenceID, CaseID),
    FOREIGN KEY (EvidenceID) REFERENCES Evidence(EvidenceID),
    FOREIGN KEY (CaseID) REFERENCES Cases(CaseID),
    FOREIGN KEY (CaseID, DefendantID) REFERENCES CaseParticipants(CaseID, ParticipantID),
    FOREIGN KEY (ChargeID, CaseID) REFERENCES Charges(ChargeID, CaseID),
    FOREIGN KEY (CaseID, ChargeID, DefendantID) REFERENCES Charges(CaseID, ChargeID, DefendantID)
);

-- Sample record: VerdictID=2301; ChargeID=2201; VerdictDate=2026-10-30; VerdictType=Guilty
CREATE TABLE Verdicts (
    VerdictID INTEGER NOT NULL,
    ChargeID INTEGER NOT NULL,
    VerdictDate DATE,
    VerdictType VARCHAR(100) NOT NULL,
    PRIMARY KEY (VerdictID),
    FOREIGN KEY (ChargeID) REFERENCES Charges(ChargeID)
);

-- Sample record: SentenceID=2401; DefendantID=7001; CaseID=101; SentenceType=Incarceration;
--   SentenceLength=25 years; SentencingDate=2026-11-18
CREATE TABLE Sentences (
    SentenceID INTEGER NOT NULL,
    DefendantID INTEGER NOT NULL,
    CaseID INTEGER NOT NULL,
    SentenceType VARCHAR(100) NOT NULL,
    SentenceLength VARCHAR(100),
    SentencingDate DATE,
    PRIMARY KEY (SentenceID),
    UNIQUE (CaseID, DefendantID),
    FOREIGN KEY (CaseID, DefendantID) REFERENCES CaseParticipants(CaseID, ParticipantID)
);

-- Sample record: ClaimID=2501; CaseID=102; PlaintiffID=7002; DefendantID=7003; ClaimType=Negligence;
--   Description=Failure to maintain property; ClaimStatus=Settled
CREATE TABLE CivilClaims (
    ClaimID INTEGER NOT NULL,
    CaseID INTEGER NOT NULL,
    PlaintiffID INTEGER NOT NULL,
    DefendantID INTEGER NOT NULL,
    ClaimType VARCHAR(150) NOT NULL,
    Description VARCHAR(2000),
    ClaimStatus VARCHAR(100),
    PRIMARY KEY (ClaimID),
    FOREIGN KEY (CaseID) REFERENCES Cases(CaseID),
    FOREIGN KEY (CaseID, PlaintiffID) REFERENCES CaseParticipants(CaseID, ParticipantID),
    FOREIGN KEY (CaseID, DefendantID) REFERENCES CaseParticipants(CaseID, ParticipantID)
);

-- Sample record: DamageID=2601; ClaimID=2501; DamageType=Medical expenses; AmountRequested=100000.00;
--   AmountAwarded=75000.00
CREATE TABLE Damages (
    DamageID INTEGER NOT NULL,
    ClaimID INTEGER NOT NULL,
    DamageType VARCHAR(100) NOT NULL,
    AmountRequested DECIMAL(14,2),
    AmountAwarded DECIMAL(14,2),
    PRIMARY KEY (DamageID),
    FOREIGN KEY (ClaimID) REFERENCES CivilClaims(ClaimID)
);

-- Sample record: AppealID=2701; OriginalCaseID=101; AppellateCourtID=2; FilingDate=2026-12-01;
--   Grounds=Admission of improperly obtained evidence; IssuesReviewed=Fourth Amendment search and admissibility;
--   Decision=Reversed; DecisionDate=2027-03-15
CREATE TABLE Appeals (
    AppealID INTEGER NOT NULL,
    OriginalCaseID INTEGER NOT NULL,
    AppellateCourtID INTEGER NOT NULL,
    FilingDate DATE NOT NULL,
    Grounds VARCHAR(2000),
    IssuesReviewed VARCHAR(2000),
    Decision VARCHAR(100),
    DecisionDate DATE,
    PRIMARY KEY (AppealID),
    FOREIGN KEY (OriginalCaseID) REFERENCES Cases(CaseID),
    FOREIGN KEY (AppellateCourtID) REFERENCES Courts(CourtID)
);

-- Sample record: CaseID1=101; CaseID2=102; RelationshipType=Same incident
CREATE TABLE RelatedCases (
    CaseID1 INTEGER NOT NULL,
    CaseID2 INTEGER NOT NULL,
    RelationshipType VARCHAR(150) NOT NULL,
    PRIMARY KEY (CaseID1, CaseID2),
    FOREIGN KEY (CaseID1) REFERENCES Cases(CaseID),
    FOREIGN KEY (CaseID2) REFERENCES Cases(CaseID)
);

DELIMITER //

-- Preserve case-level integrity by rejecting a case related to itself.
CREATE TRIGGER RelatedCasesNoSelfBeforeInsert
BEFORE INSERT ON RelatedCases
FOR EACH ROW
BEGIN
    IF NEW.CaseID1 = NEW.CaseID2 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A case cannot be related to itself';
    END IF;
END //

CREATE TRIGGER RelatedCasesNoSelfBeforeUpdate
BEFORE UPDATE ON RelatedCases
FOR EACH ROW
BEGIN
    IF NEW.CaseID1 = NEW.CaseID2 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A case cannot be related to itself';
    END IF;
END //

DELIMITER ;
