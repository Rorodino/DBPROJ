CREATE TABLE Courts (
    CourtID INTEGER NOT NULL,
    CourtName VARCHAR(150) NOT NULL,
    Jurisdiction VARCHAR(150) NOT NULL,
    CourtLevel VARCHAR(50) NOT NULL,
    Location VARCHAR(150) NOT NULL,
    PRIMARY KEY (CourtID)
);

CREATE TABLE Cases (
    CaseID INTEGER NOT NULL,
    CaseNumber VARCHAR(50) NOT NULL,
    CaseType VARCHAR(50) NOT NULL,
    CourtID INTEGER NOT NULL,
    FilingDate DATE NOT NULL,
    CaseStatus VARCHAR(50) NOT NULL,
    PRIMARY KEY (CaseID),
    FOREIGN KEY (CourtID) REFERENCES Courts(CourtID)
);

CREATE TABLE People (
    PersonID INTEGER NOT NULL,
    FirstName VARCHAR(100) NOT NULL,
    LastName VARCHAR(100) NOT NULL,
    DateOfBirth DATE,
    Sex VARCHAR(20),
    PRIMARY KEY (PersonID)
);

CREATE TABLE CaseParticipants (
    ParticipantID INTEGER NOT NULL,
    CaseID INTEGER NOT NULL,
    PersonID INTEGER NOT NULL,
    Role VARCHAR(50) NOT NULL,
    PRIMARY KEY (ParticipantID),
    FOREIGN KEY (CaseID) REFERENCES Cases(CaseID),
    FOREIGN KEY (PersonID) REFERENCES People(PersonID)
);

CREATE TABLE Incidents (
    IncidentID INTEGER NOT NULL,
    IncidentType VARCHAR(100) NOT NULL,
    IncidentDate DATE NOT NULL,
    Description VARCHAR(1000),
    PRIMARY KEY (IncidentID)
);

CREATE TABLE CaseIncidents (
    CaseID INTEGER NOT NULL,
    IncidentID INTEGER NOT NULL,
    PRIMARY KEY (CaseID, IncidentID),
    FOREIGN KEY (CaseID) REFERENCES Cases(CaseID),
    FOREIGN KEY (IncidentID) REFERENCES Incidents(IncidentID)
);

CREATE TABLE CrimeScenes (
    SceneID INTEGER NOT NULL,
    IncidentID INTEGER NOT NULL,
    Location VARCHAR(250) NOT NULL,
    SceneType VARCHAR(100),
    DiscoveryDate DATE,
    Description VARCHAR(1000),
    PRIMARY KEY (SceneID),
    FOREIGN KEY (IncidentID) REFERENCES Incidents(IncidentID)
);

CREATE TABLE SceneIndividuals (
    SceneID INTEGER NOT NULL,
    PersonID INTEGER NOT NULL,
    EstimatedArrival TIMESTAMP,
    EstimatedDeparture TIMESTAMP,
    PresenceSource VARCHAR(250),
    PRIMARY KEY (SceneID, PersonID),
    FOREIGN KEY (SceneID) REFERENCES CrimeScenes(SceneID),
    FOREIGN KEY (PersonID) REFERENCES People(PersonID)
);

CREATE TABLE IncidentEvents (
    EventID INTEGER NOT NULL,
    IncidentID INTEGER NOT NULL,
    SceneID INTEGER,
    EventDescription VARCHAR(1000) NOT NULL,
    EstimatedTime TIMESTAMP,
    PRIMARY KEY (EventID),
    FOREIGN KEY (IncidentID) REFERENCES Incidents(IncidentID),
    FOREIGN KEY (SceneID) REFERENCES CrimeScenes(SceneID)
);

CREATE TABLE Evidence (
    EvidenceID INTEGER NOT NULL,
    IncidentID INTEGER,
    SceneID INTEGER,
    EvidenceType VARCHAR(50) NOT NULL,
    Description VARCHAR(1000),
    CollectionDate DATE,
    CollectionLocation VARCHAR(250),
    CollectedBy INTEGER,
    PRIMARY KEY (EvidenceID),
    FOREIGN KEY (IncidentID) REFERENCES Incidents(IncidentID),
    FOREIGN KEY (SceneID) REFERENCES CrimeScenes(SceneID),
    FOREIGN KEY (CollectedBy) REFERENCES People(PersonID)
);

CREATE TABLE Weapons (
    EvidenceID INTEGER NOT NULL,
    WeaponType VARCHAR(100) NOT NULL,
    Manufacturer VARCHAR(150),
    Model VARCHAR(100),
    SerialNumber VARCHAR(100),
    Condition VARCHAR(100),
    PRIMARY KEY (EvidenceID),
    FOREIGN KEY (EvidenceID) REFERENCES Evidence(EvidenceID)
);

CREATE TABLE BiologicalEvidence (
    EvidenceID INTEGER NOT NULL,
    SampleType VARCHAR(100) NOT NULL,
    CollectionSite VARCHAR(250),
    PreservationMethod VARCHAR(150),
    PRIMARY KEY (EvidenceID),
    FOREIGN KEY (EvidenceID) REFERENCES Evidence(EvidenceID)
);

CREATE TABLE Laboratories (
    LabID INTEGER NOT NULL,
    LabName VARCHAR(150) NOT NULL,
    Location VARCHAR(150),
    AgencyType VARCHAR(100),
    PRIMARY KEY (LabID)
);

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
    FOREIGN KEY (EvidenceID) REFERENCES Evidence(EvidenceID),
    FOREIGN KEY (ExaminerID) REFERENCES People(PersonID),
    FOREIGN KEY (LabID) REFERENCES Laboratories(LabID)
);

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

CREATE TABLE MedicalFindings (
    FindingID INTEGER NOT NULL,
    CaseID INTEGER NOT NULL,
    PersonID INTEGER NOT NULL,
    ExaminerID INTEGER NOT NULL,
    FindingType VARCHAR(100),
    Findings VARCHAR(2000),
    FindingDate DATE,
    PRIMARY KEY (FindingID),
    FOREIGN KEY (CaseID) REFERENCES Cases(CaseID),
    FOREIGN KEY (PersonID) REFERENCES People(PersonID),
    FOREIGN KEY (ExaminerID) REFERENCES People(PersonID)
);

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

CREATE TABLE StatementConflicts (
    ConflictID INTEGER NOT NULL,
    Statement1ID INTEGER NOT NULL,
    Statement2ID INTEGER NOT NULL,
    ConflictDescription VARCHAR(2000),
    PRIMARY KEY (ConflictID),
    FOREIGN KEY (Statement1ID) REFERENCES WitnessStatements(StatementID),
    FOREIGN KEY (Statement2ID) REFERENCES WitnessStatements(StatementID)
);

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
    FOREIGN KEY (ExamID) REFERENCES ForensicExaminations(ExamID)
);

CREATE TABLE DigitalEvidence (
    EvidenceID INTEGER NOT NULL,
    DigitalType VARCHAR(100) NOT NULL,
    SourceDevice VARCHAR(250),
    Timestamp TIMESTAMP,
    FileFormat VARCHAR(50),
    AuthenticationStatus VARCHAR(100),
    PRIMARY KEY (EvidenceID),
    FOREIGN KEY (EvidenceID) REFERENCES Evidence(EvidenceID)
);

CREATE TABLE Communications (
    CommunicationID INTEGER NOT NULL,
    EvidenceID INTEGER NOT NULL,
    SenderID INTEGER,
    ReceiverID INTEGER,
    CommunicationType VARCHAR(100),
    CommunicationTime TIMESTAMP,
    Content VARCHAR(4000),
    PRIMARY KEY (CommunicationID),
    FOREIGN KEY (EvidenceID) REFERENCES DigitalEvidence(EvidenceID),
    FOREIGN KEY (SenderID) REFERENCES People(PersonID),
    FOREIGN KEY (ReceiverID) REFERENCES People(PersonID)
);

CREATE TABLE SurveillanceFootage (
    FootageID INTEGER NOT NULL,
    EvidenceID INTEGER NOT NULL,
    CameraLocation VARCHAR(250),
    RecordingStart TIMESTAMP,
    RecordingEnd TIMESTAMP,
    Description VARCHAR(1000),
    PRIMARY KEY (FootageID),
    FOREIGN KEY (EvidenceID) REFERENCES DigitalEvidence(EvidenceID)
);

CREATE TABLE FootageIndividuals (
    FootageID INTEGER NOT NULL,
    PersonID INTEGER NOT NULL,
    AppearanceTime TIMESTAMP NOT NULL,
    Description VARCHAR(1000),
    PRIMARY KEY (FootageID, PersonID, AppearanceTime),
    FOREIGN KEY (FootageID) REFERENCES SurveillanceFootage(FootageID),
    FOREIGN KEY (PersonID) REFERENCES People(PersonID)
);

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

CREATE TABLE Motions (
    MotionID INTEGER NOT NULL,
    CaseID INTEGER NOT NULL,
    FiledBy INTEGER NOT NULL,
    MotionType VARCHAR(150) NOT NULL,
    FilingDate DATE NOT NULL,
    LegalBasis VARCHAR(2000),
    Ruling VARCHAR(100),
    RulingDate DATE,
    PRIMARY KEY (MotionID),
    FOREIGN KEY (CaseID) REFERENCES Cases(CaseID),
    FOREIGN KEY (FiledBy) REFERENCES CaseParticipants(ParticipantID)
);

CREATE TABLE MotionEvidence (
    MotionID INTEGER NOT NULL,
    EvidenceID INTEGER NOT NULL,
    PRIMARY KEY (MotionID, EvidenceID),
    FOREIGN KEY (MotionID) REFERENCES Motions(MotionID),
    FOREIGN KEY (EvidenceID) REFERENCES Evidence(EvidenceID)
);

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
    FOREIGN KEY (MotionID) REFERENCES Motions(MotionID)
);

CREATE TABLE EvidenceUsage (
    EvidenceID INTEGER NOT NULL,
    CaseID INTEGER NOT NULL,
    UsageType VARCHAR(150),
    Description VARCHAR(1000),
    PRIMARY KEY (EvidenceID, CaseID),
    FOREIGN KEY (EvidenceID) REFERENCES Evidence(EvidenceID),
    FOREIGN KEY (CaseID) REFERENCES Cases(CaseID)
);

CREATE TABLE Charges (
    ChargeID INTEGER NOT NULL,
    CaseID INTEGER NOT NULL,
    DefendantID INTEGER NOT NULL,
    OffenseName VARCHAR(150) NOT NULL,
    Statute VARCHAR(100),
    ChargeDate DATE,
    ChargeStatus VARCHAR(100),
    PRIMARY KEY (ChargeID),
    FOREIGN KEY (CaseID) REFERENCES Cases(CaseID),
    FOREIGN KEY (DefendantID) REFERENCES CaseParticipants(ParticipantID)
);

CREATE TABLE Verdicts (
    VerdictID INTEGER NOT NULL,
    ChargeID INTEGER NOT NULL,
    VerdictDate DATE,
    VerdictType VARCHAR(100) NOT NULL,
    PRIMARY KEY (VerdictID),
    FOREIGN KEY (ChargeID) REFERENCES Charges(ChargeID)
);

CREATE TABLE Sentences (
    SentenceID INTEGER NOT NULL,
    DefendantID INTEGER NOT NULL,
    CaseID INTEGER NOT NULL,
    SentenceType VARCHAR(100) NOT NULL,
    SentenceLength VARCHAR(100),
    SentencingDate DATE,
    PRIMARY KEY (SentenceID),
    FOREIGN KEY (DefendantID) REFERENCES CaseParticipants(ParticipantID),
    FOREIGN KEY (CaseID) REFERENCES Cases(CaseID)
);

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
    FOREIGN KEY (PlaintiffID) REFERENCES CaseParticipants(ParticipantID),
    FOREIGN KEY (DefendantID) REFERENCES CaseParticipants(ParticipantID)
);

CREATE TABLE Damages (
    DamageID INTEGER NOT NULL,
    ClaimID INTEGER NOT NULL,
    DamageType VARCHAR(100) NOT NULL,
    AmountRequested DECIMAL(14,2),
    AmountAwarded DECIMAL(14,2),
    PRIMARY KEY (DamageID),
    FOREIGN KEY (ClaimID) REFERENCES CivilClaims(ClaimID)
);

CREATE TABLE Appeals (
    AppealID INTEGER NOT NULL,
    OriginalCaseID INTEGER NOT NULL,
    AppellateCourtID INTEGER NOT NULL,
    FilingDate DATE NOT NULL,
    Grounds VARCHAR(2000),
    Decision VARCHAR(100),
    DecisionDate DATE,
    PRIMARY KEY (AppealID),
    FOREIGN KEY (OriginalCaseID) REFERENCES Cases(CaseID),
    FOREIGN KEY (AppellateCourtID) REFERENCES Courts(CourtID)
);

CREATE TABLE RelatedCases (
    CaseID1 INTEGER NOT NULL,
    CaseID2 INTEGER NOT NULL,
    RelationshipType VARCHAR(150) NOT NULL,
    PRIMARY KEY (CaseID1, CaseID2),
    FOREIGN KEY (CaseID1) REFERENCES Cases(CaseID),
    FOREIGN KEY (CaseID2) REFERENCES Cases(CaseID)
);
