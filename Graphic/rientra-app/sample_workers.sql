-- ==============================================================================
-- Dataset SQL di Esempio per RIENTR@ (Importazione Lavoratori)
-- Include: 5 Lavoratori con Matricola a 6 cifre (ID Number) e profili bilanciati:
--   1. Elena Rinaldi (582914)  -> Specializzata Ufficio / Segreteria (3 Suitable, 2 Precautions, 2 Not Suitable)
--   2. Marco Bianchi (839201)  -> Specializzato Mansioni Manuali / Cantiere (5 Precautions, 2 Not Suitable)
--   3. Sofia Romano  (427189)  -> Specializzata Precisione Fine / Dattilografia (3 Suitable, 2 Precautions, 2 Not Suitable)
--   4. Luca Ferri    (715493)  -> Specializzato IT / Sviluppo Software / Grafica (5 Suitable, 2 Not Suitable)
--   5. Giulia De Luca (294817) -> Specializzata Public Relations / Customer Care (3 Suitable, 2 Precautions, 2 Not Suitable)
-- ==============================================================================

-- 1. Tabella PERSON (Anagrafica Lavoratori)
CREATE TABLE IF NOT EXISTS person (
    person_id TEXT PRIMARY KEY,
    first_name TEXT NOT NULL,
    surname TEXT NOT NULL,
    TIN TEXT,
    city TEXT,
    country TEXT,
    zip_code INT,
    birthday TEXT
);

-- 2. Tabella HC_DESCRIPTOR (Condizioni di Salute e Funzionamento ICF)
-- Qualificatori ammessi: 0 (Nessun problema), 1 (Lieve), 2 (Moderato), 3 (Grave), 4 (Completo)
CREATE TABLE IF NOT EXISTS hc_descriptor (
    person_id TEXT NOT NULL,
    icf_code TEXT NOT NULL,
    qualifier INT NOT NULL
);

-- 3. Tabella JOB_EVALUATION (Mansioni Assegnate / Valutate)
CREATE TABLE IF NOT EXISTS job_evaluation (
    person_id TEXT NOT NULL,
    job_id TEXT NOT NULL
);

-- ------------------------------------------------------------------------------
-- INSERIMENTO DATI: Lavoratori (Matricola a 6 cifre come ID Number)
-- ------------------------------------------------------------------------------

INSERT INTO person (person_id, first_name, surname, TIN, city, country, zip_code, birthday)
VALUES 
    ('582914', 'Elena',  'Rinaldi', 'RNLLNE89M52F205K', 'Bologna', 'Italy', 40121, '1989-08-12T00:00:00'),
    ('839201', 'Marco',  'Bianchi', 'BNCMRA85C14F205W', 'Milano',  'Italy', 20121, '1985-03-14T00:00:00'),
    ('427189', 'Sofia',  'Romano',  'RMNSFO92D51H501U', 'Roma',    'Italy', 00185, '1992-04-21T00:00:00'),
    ('715493', 'Luca',   'Ferri',   'FRRLCU90E15F205A', 'Torino',  'Italy', 10121, '1990-05-15T00:00:00'),
    ('294817', 'Giulia', 'De Luca', 'DLCGLI94R48H501Y', 'Napoli',  'Italy', 80121, '1994-10-08T00:00:00');

-- ------------------------------------------------------------------------------
-- 1. ELENA RINALDI (ID: 582914)
-- Profilo: Limitazioni fisiche e motorie (arti inferiori, deambulazione, postura),
--          piena funzionalità per abilità cognitive, comunicative e d'ufficio.
-- ------------------------------------------------------------------------------
INSERT INTO hc_descriptor (person_id, icf_code, qualifier)
VALUES 
    ('582914', 'b1143', 0), ('582914', 'b1144', 0), ('582914', 'b122', 0), ('582914', 'b1261', 0),
    ('582914', 'b130', 1), ('582914', 'b1400', 0), ('582914', 'b1401', 2), ('582914', 'b1408-AuditoryAttention', 2),
    ('582914', 'b1440', 2), ('582914', 'b1441', 2), ('582914', 'b1442', 1), ('582914', 'b1478-ReactionTime', 1),
    ('582914', 'b1560', 0), ('582914', 'b1565', 0), ('582914', 'b1568-FlexibilityOfClosure', 1), ('582914', 'b1568-PerceptualSpeed', 1),
    ('582914', 'b1600', 1), ('582914', 'b1601', 0), ('582914', 'b1640', 0), ('582914', 'b1641', 0),
    ('582914', 'b1642', 0), ('582914', 'b1643', 0), ('582914', 'b1645', 0), ('582914', 'b1646', 0),
    ('582914', 'b1648-FluencyOfIdeas', 0), ('582914', 'b1648-Monitoring', 0), ('582914', 'b1648-Originality', 0), ('582914', 'b1648-ProblemSensitivity', 0),
    ('582914', 'b16700', 0), ('582914', 'b1720', 0), ('582914', 'b1721', 0), ('582914', 'b176', 0),
    ('582914', 'b189-DeductiveReasoning', 0), ('582914', 'b189-InductiveReasoning', 0), ('582914', 'b21000', 0), ('582914', 'b21001', 0),
    ('582914', 'b21002', 0), ('582914', 'b21003', 0), ('582914', 'b2101', 0), ('582914', 'b21021', 0),
    ('582914', 'b21022', 0), ('582914', 'b21028-GlareSensitivity', 0), ('582914', 'b21028-NightVision', 0), ('582914', 'b2301', 0),
    ('582914', 'b2302', 0), ('582914', 'b2303', 0), ('582914', 'b2304', 0), ('582914', 'b2351', 0),
    ('582914', 'b265', 1), ('582914', 'b28010', 1), ('582914', 'b28014', 1), ('582914', 'b320', 0),
    ('582914', 'b330', 0), ('582914', 'b4550', 2), ('582914', 'b710', 2), ('582914', 'b730', 2),
    ('582914', 'b7305', 1), ('582914', 'b7306', 0), ('582914', 'b7308-ExplosiveStrength', 2), ('582914', 'b735', 1),
    ('582914', 'b740', 1), ('582914', 'b7401', 1), ('582914', 'b755', 0), ('582914', 'b760', 1),
    ('582914', 'b7602', 1), ('582914', 'b7603', 2), ('582914', 'b7608-RateControl', 0), ('582914', 'b7608-ResponseOrientation', 1),
    ('582914', 'b7608-SpeedOfLimbMovement', 2), ('582914', 'b770', 4), ('582914', 'b789-DynamicFlexibility', 2), ('582914', 'd160', 1),
    ('582914', 'd166', 1), ('582914', 'd170', 1), ('582914', 'd172', 1), ('582914', 'd1751', 1),
    ('582914', 'd177', 1), ('582914', 'd198-ActiveLearning', 1), ('582914', 'd198-LearningStrategies', 1), ('582914', 'd2400', 0),
    ('582914', 'd310', 0), ('582914', 'd325', 0), ('582914', 'd329-ActiveListening', 1), ('582914', 'd330', 0),
    ('582914', 'd3300', 0), ('582914', 'd3301', 0), ('582914', 'd3302', 0), ('582914', 'd345', 0),
    ('582914', 'd3558-Negotiation', 0), ('582914', 'd3558-Persuasion', 0), ('582914', 'd398-Instructing', 0), ('582914', 'd4100', 3),
    ('582914', 'd4102', 4), ('582914', 'd4104', 4), ('582914', 'd4105', 4), ('582914', 'd4106', 3),
    ('582914', 'd4402', 0), ('582914', 'd4408-WristFingerSpeed', 0), ('582914', 'd445', 0), ('582914', 'd4500', 4),
    ('582914', 'd4501', 4), ('582914', 'd4502', 4), ('582914', 'd4503', 4), ('582914', 'd455', 4),
    ('582914', 'd720', 0), ('582914', 'd859-ManagementOfMaterialResources', 0), ('582914', 'd859-ManagementOfPersonnelResources', 0), ('582914', 'd865', 0);

-- ------------------------------------------------------------------------------
-- 2. MARCO BIANCHI (ID: 839201)
-- Profilo: Forza fisica, deambulazione e destrezza manuale integre;
--          rilevanti limitazioni su relazioni con pubblico, centralino, trattative e report.
-- ------------------------------------------------------------------------------
INSERT INTO hc_descriptor (person_id, icf_code, qualifier)
VALUES 
    ('839201', 'b1143', 0), ('839201', 'b1144', 0), ('839201', 'b122', 0), ('839201', 'b1261', 0),
    ('839201', 'b130', 0), ('839201', 'b1400', 0), ('839201', 'b1401', 0), ('839201', 'b1408-AuditoryAttention', 4),
    ('839201', 'b1440', 1), ('839201', 'b1441', 1), ('839201', 'b1442', 1), ('839201', 'b1478-ReactionTime', 0),
    ('839201', 'b1560', 0), ('839201', 'b1565', 0), ('839201', 'b1568-FlexibilityOfClosure', 0), ('839201', 'b1568-PerceptualSpeed', 3),
    ('839201', 'b1600', 3), ('839201', 'b1601', 0), ('839201', 'b1640', 0), ('839201', 'b1641', 0),
    ('839201', 'b1642', 0), ('839201', 'b1643', 0), ('839201', 'b1645', 0), ('839201', 'b1646', 0),
    ('839201', 'b1648-FluencyOfIdeas', 1), ('839201', 'b1648-Monitoring', 0), ('839201', 'b1648-Originality', 1), ('839201', 'b1648-ProblemSensitivity', 0),
    ('839201', 'b16700', 4), ('839201', 'b1720', 0), ('839201', 'b1721', 0), ('839201', 'b176', 0),
    ('839201', 'b189-DeductiveReasoning', 0), ('839201', 'b189-InductiveReasoning', 0), ('839201', 'b21000', 0), ('839201', 'b21001', 0),
    ('839201', 'b21002', 0), ('839201', 'b21003', 0), ('839201', 'b2101', 0), ('839201', 'b21021', 0),
    ('839201', 'b21022', 0), ('839201', 'b21028-GlareSensitivity', 0), ('839201', 'b21028-NightVision', 0), ('839201', 'b2301', 0),
    ('839201', 'b2302', 0), ('839201', 'b2303', 0), ('839201', 'b2304', 0), ('839201', 'b2351', 0),
    ('839201', 'b265', 0), ('839201', 'b28010', 0), ('839201', 'b28014', 0), ('839201', 'b320', 4),
    ('839201', 'b330', 4), ('839201', 'b4550', 0), ('839201', 'b710', 0), ('839201', 'b730', 0),
    ('839201', 'b7305', 0), ('839201', 'b7306', 0), ('839201', 'b7308-ExplosiveStrength', 0), ('839201', 'b735', 0),
    ('839201', 'b740', 0), ('839201', 'b7401', 0), ('839201', 'b755', 0), ('839201', 'b760', 0),
    ('839201', 'b7602', 0), ('839201', 'b7603', 0), ('839201', 'b7608-RateControl', 0), ('839201', 'b7608-ResponseOrientation', 0),
    ('839201', 'b7608-SpeedOfLimbMovement', 0), ('839201', 'b770', 0), ('839201', 'b789-DynamicFlexibility', 0), ('839201', 'd160', 0),
    ('839201', 'd166', 2), ('839201', 'd170', 2), ('839201', 'd172', 2), ('839201', 'd1751', 0),
    ('839201', 'd177', 0), ('839201', 'd198-ActiveLearning', 0), ('839201', 'd198-LearningStrategies', 0), ('839201', 'd2400', 0),
    ('839201', 'd310', 2), ('839201', 'd325', 4), ('839201', 'd329-ActiveListening', 2), ('839201', 'd330', 0),
    ('839201', 'd3300', 0), ('839201', 'd3301', 0), ('839201', 'd3302', 0), ('839201', 'd345', 2),
    ('839201', 'd3558-Negotiation', 4), ('839201', 'd3558-Persuasion', 4), ('839201', 'd398-Instructing', 3), ('839201', 'd4100', 0),
    ('839201', 'd4102', 0), ('839201', 'd4104', 0), ('839201', 'd4105', 0), ('839201', 'd4106', 0),
    ('839201', 'd4402', 0), ('839201', 'd4408-WristFingerSpeed', 4), ('839201', 'd445', 0), ('839201', 'd4500', 0),
    ('839201', 'd4501', 0), ('839201', 'd4502', 0), ('839201', 'd4503', 0), ('839201', 'd455', 0),
    ('839201', 'd720', 4), ('839201', 'd859-ManagementOfMaterialResources', 2), ('839201', 'd859-ManagementOfPersonnelResources', 4), ('839201', 'd865', 2);

-- ------------------------------------------------------------------------------
-- 3. SOFIA ROMANO (ID: 427189)
-- Profilo: Elevata precisione fine occhio-mano, ottime doti comunicative e visive;
--          limitazioni severe su sforzi pesanti, deambulazione ed equilibrio.
-- ------------------------------------------------------------------------------
INSERT INTO hc_descriptor (person_id, icf_code, qualifier)
VALUES 
    ('427189', 'b1143', 0), ('427189', 'b1144', 0), ('427189', 'b122', 0), ('427189', 'b1261', 0),
    ('427189', 'b130', 1), ('427189', 'b1400', 0), ('427189', 'b1401', 2), ('427189', 'b1408-AuditoryAttention', 2),
    ('427189', 'b1440', 2), ('427189', 'b1441', 2), ('427189', 'b1442', 1), ('427189', 'b1478-ReactionTime', 2),
    ('427189', 'b1560', 0), ('427189', 'b1565', 0), ('427189', 'b1568-FlexibilityOfClosure', 1), ('427189', 'b1568-PerceptualSpeed', 1),
    ('427189', 'b1600', 1), ('427189', 'b1601', 0), ('427189', 'b1640', 0), ('427189', 'b1641', 0),
    ('427189', 'b1642', 0), ('427189', 'b1643', 0), ('427189', 'b1645', 0), ('427189', 'b1646', 0),
    ('427189', 'b1648-FluencyOfIdeas', 0), ('427189', 'b1648-Monitoring', 0), ('427189', 'b1648-Originality', 0), ('427189', 'b1648-ProblemSensitivity', 0),
    ('427189', 'b16700', 0), ('427189', 'b1720', 0), ('427189', 'b1721', 0), ('427189', 'b176', 0),
    ('427189', 'b189-DeductiveReasoning', 0), ('427189', 'b189-InductiveReasoning', 0), ('427189', 'b21000', 0), ('427189', 'b21001', 0),
    ('427189', 'b21002', 0), ('427189', 'b21003', 0), ('427189', 'b2101', 0), ('427189', 'b21021', 0),
    ('427189', 'b21022', 0), ('427189', 'b21028-GlareSensitivity', 0), ('427189', 'b21028-NightVision', 0), ('427189', 'b2301', 0),
    ('427189', 'b2302', 0), ('427189', 'b2303', 0), ('427189', 'b2304', 0), ('427189', 'b2351', 0),
    ('427189', 'b265', 1), ('427189', 'b28010', 2), ('427189', 'b28014', 2), ('427189', 'b320', 0),
    ('427189', 'b330', 0), ('427189', 'b4550', 3), ('427189', 'b710', 3), ('427189', 'b730', 3),
    ('427189', 'b7305', 2), ('427189', 'b7306', 0), ('427189', 'b7308-ExplosiveStrength', 3), ('427189', 'b735', 2),
    ('427189', 'b740', 2), ('427189', 'b7401', 2), ('427189', 'b755', 1), ('427189', 'b760', 2),
    ('427189', 'b7602', 2), ('427189', 'b7603', 3), ('427189', 'b7608-RateControl', 1), ('427189', 'b7608-ResponseOrientation', 2),
    ('427189', 'b7608-SpeedOfLimbMovement', 3), ('427189', 'b770', 4), ('427189', 'b789-DynamicFlexibility', 3), ('427189', 'd160', 1),
    ('427189', 'd166', 1), ('427189', 'd170', 1), ('427189', 'd172', 1), ('427189', 'd1751', 1),
    ('427189', 'd177', 1), ('427189', 'd198-ActiveLearning', 1), ('427189', 'd198-LearningStrategies', 1), ('427189', 'd2400', 0),
    ('427189', 'd310', 0), ('427189', 'd325', 0), ('427189', 'd329-ActiveListening', 1), ('427189', 'd330', 0),
    ('427189', 'd3300', 0), ('427189', 'd3301', 0), ('427189', 'd3302', 0), ('427189', 'd345', 0),
    ('427189', 'd3558-Negotiation', 0), ('427189', 'd3558-Persuasion', 0), ('427189', 'd398-Instructing', 0), ('427189', 'd4100', 3),
    ('427189', 'd4102', 4), ('427189', 'd4104', 4), ('427189', 'd4105', 4), ('427189', 'd4106', 3),
    ('427189', 'd4402', 0), ('427189', 'd4408-WristFingerSpeed', 0), ('427189', 'd445', 0), ('427189', 'd4500', 4),
    ('427189', 'd4501', 4), ('427189', 'd4502', 4), ('427189', 'd4503', 4), ('427189', 'd455', 4),
    ('427189', 'd720', 0), ('427189', 'd859-ManagementOfMaterialResources', 0), ('427189', 'd859-ManagementOfPersonnelResources', 0), ('427189', 'd865', 0);

-- ------------------------------------------------------------------------------
-- 4. LUCA FERRI (ID: 715493)
-- Profilo: Sviluppatore / Grafico / Database Architect.
--          Cognizione e funzioni analitiche 100% integre; limitazioni a schiena,
--          equilibrio e deambulazione pesante all'aperto.
-- Idoneità:
--   - Programmers: SUITABLE
--   - Graphic_Designers: SUITABLE
--   - Database_architects: SUITABLE
--   - Computer_Systems_Analysts: SUITABLE
--   - Data_Entry_Keyers: SUITABLE
--   - Landscaping_and_Groundskeeping_Workers: NOT SUITABLE
--   - Helpers_Extraction_Workers: NOT SUITABLE
-- ------------------------------------------------------------------------------
INSERT INTO hc_descriptor (person_id, icf_code, qualifier)
VALUES 
    ('715493', 'b1143', 0), ('715493', 'b1144', 0), ('715493', 'b122', 0), ('715493', 'b1261', 0),
    ('715493', 'b130', 1), ('715493', 'b1400', 0), ('715493', 'b1401', 2), ('715493', 'b1408-AuditoryAttention', 2),
    ('715493', 'b1440', 1), ('715493', 'b1441', 1), ('715493', 'b1442', 0), ('715493', 'b1478-ReactionTime', 2),
    ('715493', 'b1560', 0), ('715493', 'b1565', 0), ('715493', 'b1568-FlexibilityOfClosure', 1), ('715493', 'b1568-PerceptualSpeed', 1),
    ('715493', 'b1600', 1), ('715493', 'b1601', 0), ('715493', 'b1640', 0), ('715493', 'b1641', 0),
    ('715493', 'b1642', 0), ('715493', 'b1643', 0), ('715493', 'b1645', 0), ('715493', 'b1646', 0),
    ('715493', 'b1648-FluencyOfIdeas', 0), ('715493', 'b1648-Monitoring', 0), ('715493', 'b1648-Originality', 0), ('715493', 'b1648-ProblemSensitivity', 0),
    ('715493', 'b16700', 0), ('715493', 'b1720', 0), ('715493', 'b1721', 0), ('715493', 'b176', 0),
    ('715493', 'b189-DeductiveReasoning', 0), ('715493', 'b189-InductiveReasoning', 0), ('715493', 'b21000', 0), ('715493', 'b21001', 0),
    ('715493', 'b21002', 0), ('715493', 'b21003', 0), ('715493', 'b2101', 0), ('715493', 'b21021', 0),
    ('715493', 'b21022', 0), ('715493', 'b21028-GlareSensitivity', 0), ('715493', 'b21028-NightVision', 0), ('715493', 'b2301', 0),
    ('715493', 'b2302', 0), ('715493', 'b2303', 0), ('715493', 'b2304', 0), ('715493', 'b2351', 0),
    ('715493', 'b265', 1), ('715493', 'b28010', 2), ('715493', 'b28014', 2), ('715493', 'b320', 0),
    ('715493', 'b330', 0), ('715493', 'b4550', 3), ('715493', 'b710', 3), ('715493', 'b730', 3),
    ('715493', 'b7305', 2), ('715493', 'b7306', 0), ('715493', 'b7308-ExplosiveStrength', 3), ('715493', 'b735', 2),
    ('715493', 'b740', 2), ('715493', 'b7401', 2), ('715493', 'b755', 0), ('715493', 'b760', 2),
    ('715493', 'b7602', 2), ('715493', 'b7603', 3), ('715493', 'b7608-RateControl', 0), ('715493', 'b7608-ResponseOrientation', 2),
    ('715493', 'b7608-SpeedOfLimbMovement', 3), ('715493', 'b770', 4), ('715493', 'b789-DynamicFlexibility', 3), ('715493', 'd160', 1),
    ('715493', 'd166', 1), ('715493', 'd170', 1), ('715493', 'd172', 1), ('715493', 'd1751', 1),
    ('715493', 'd177', 1), ('715493', 'd198-ActiveLearning', 1), ('715493', 'd198-LearningStrategies', 1), ('715493', 'd2400', 0),
    ('715493', 'd310', 0), ('715493', 'd325', 0), ('715493', 'd329-ActiveListening', 1), ('715493', 'd330', 0),
    ('715493', 'd3300', 0), ('715493', 'd3301', 0), ('715493', 'd3302', 0), ('715493', 'd345', 0),
    ('715493', 'd3558-Negotiation', 0), ('715493', 'd3558-Persuasion', 0), ('715493', 'd398-Instructing', 0), ('715493', 'd4100', 3),
    ('715493', 'd4102', 4), ('715493', 'd4104', 4), ('715493', 'd4105', 4), ('715493', 'd4106', 3),
    ('715493', 'd4402', 0), ('715493', 'd4408-WristFingerSpeed', 0), ('715493', 'd445', 0), ('715493', 'd4500', 4),
    ('715493', 'd4501', 4), ('715493', 'd4502', 4), ('715493', 'd4503', 4), ('715493', 'd455', 4),
    ('715493', 'd720', 0), ('715493', 'd859-ManagementOfMaterialResources', 0), ('715493', 'd859-ManagementOfPersonnelResources', 0), ('715493', 'd865', 0);

-- ------------------------------------------------------------------------------
-- 5. GIULIA DE LUCA (ID: 294817)
-- Profilo: Public Relations / Customer Care / Segreteria Medica.
--          Comunicazione e interazione umana eccellenti; limitazioni per carichi pesanti,
--          cantieri e sollevamento meccanico.
-- Idoneità:
--   - Customer_Service_representatives: SUITABLE
--   - Public_Relations_Specialists: SUITABLE
--   - Medical_Secretaries_and_Administrative_Assistants: SUITABLE
--   - Travel_guide: SUITABLE WITH PRECAUTIONS
--   - GemWorker: SUITABLE WITH PRECAUTIONS
--   - Carpenter: NOT SUITABLE
--   - Helpers_Extraction_Workers: NOT SUITABLE
-- ------------------------------------------------------------------------------
INSERT INTO hc_descriptor (person_id, icf_code, qualifier)
VALUES 
    ('294817', 'b1143', 0), ('294817', 'b1144', 0), ('294817', 'b122', 0), ('294817', 'b1261', 0),
    ('294817', 'b130', 1), ('294817', 'b1400', 0), ('294817', 'b1401', 2), ('294817', 'b1408-AuditoryAttention', 2),
    ('294817', 'b1440', 1), ('294817', 'b1441', 1), ('294817', 'b1442', 0), ('294817', 'b1478-ReactionTime', 2),
    ('294817', 'b1560', 0), ('294817', 'b1565', 0), ('294817', 'b1568-FlexibilityOfClosure', 1), ('294817', 'b1568-PerceptualSpeed', 1),
    ('294817', 'b1600', 1), ('294817', 'b1601', 0), ('294817', 'b1640', 0), ('294817', 'b1641', 0),
    ('294817', 'b1642', 0), ('294817', 'b1643', 0), ('294817', 'b1645', 0), ('294817', 'b1646', 0),
    ('294817', 'b1648-FluencyOfIdeas', 0), ('294817', 'b1648-Monitoring', 0), ('294817', 'b1648-Originality', 0), ('294817', 'b1648-ProblemSensitivity', 0),
    ('294817', 'b16700', 0), ('294817', 'b1720', 0), ('294817', 'b1721', 0), ('294817', 'b176', 0),
    ('294817', 'b189-DeductiveReasoning', 0), ('294817', 'b189-InductiveReasoning', 0), ('294817', 'b21000', 0), ('294817', 'b21001', 0),
    ('294817', 'b21002', 0), ('294817', 'b21003', 0), ('294817', 'b2101', 0), ('294817', 'b21021', 0),
    ('294817', 'b21022', 0), ('294817', 'b21028-GlareSensitivity', 0), ('294817', 'b21028-NightVision', 0), ('294817', 'b2301', 0),
    ('294817', 'b2302', 0), ('294817', 'b2303', 0), ('294817', 'b2304', 0), ('294817', 'b2351', 0),
    ('294817', 'b265', 1), ('294817', 'b28010', 2), ('294817', 'b28014', 2), ('294817', 'b320', 0),
    ('294817', 'b330', 0), ('294817', 'b4550', 3), ('294817', 'b710', 3), ('294817', 'b730', 3),
    ('294817', 'b7305', 2), ('294817', 'b7306', 0), ('294817', 'b7308-ExplosiveStrength', 3), ('294817', 'b735', 2),
    ('294817', 'b740', 2), ('294817', 'b7401', 2), ('294817', 'b755', 0), ('294817', 'b760', 2),
    ('294817', 'b7602', 2), ('294817', 'b7603', 3), ('294817', 'b7608-RateControl', 0), ('294817', 'b7608-ResponseOrientation', 2),
    ('294817', 'b7608-SpeedOfLimbMovement', 3), ('294817', 'b770', 4), ('294817', 'b789-DynamicFlexibility', 3), ('294817', 'd160', 1),
    ('294817', 'd166', 1), ('294817', 'd170', 1), ('294817', 'd172', 1), ('294817', 'd1751', 1),
    ('294817', 'd177', 1), ('294817', 'd198-ActiveLearning', 1), ('294817', 'd198-LearningStrategies', 1), ('294817', 'd2400', 0),
    ('294817', 'd310', 0), ('294817', 'd325', 0), ('294817', 'd329-ActiveListening', 1), ('294817', 'd330', 0),
    ('294817', 'd3300', 0), ('294817', 'd3301', 0), ('294817', 'd3302', 0), ('294817', 'd345', 0),
    ('294817', 'd3558-Negotiation', 0), ('294817', 'd3558-Persuasion', 0), ('294817', 'd398-Instructing', 0), ('294817', 'd4100', 3),
    ('294817', 'd4102', 4), ('294817', 'd4104', 4), ('294817', 'd4105', 4), ('294817', 'd4106', 3),
    ('294817', 'd4402', 0), ('294817', 'd4408-WristFingerSpeed', 0), ('294817', 'd445', 0), ('294817', 'd4500', 4),
    ('294817', 'd4501', 4), ('294817', 'd4502', 4), ('294817', 'd4503', 4), ('294817', 'd455', 4),
    ('294817', 'd720', 0), ('294817', 'd859-ManagementOfMaterialResources', 0), ('294817', 'd859-ManagementOfPersonnelResources', 0), ('294817', 'd865', 0);

-- ------------------------------------------------------------------------------
-- 4. Valutazioni Mansioni (Job Evaluation)
-- Assegnazione mirata delle mansioni per evidenziare le diverse vocazioni:
-- ------------------------------------------------------------------------------
INSERT INTO job_evaluation (person_id, job_id)
VALUES 
    -- 1. Elena Rinaldi (582914)
    ('582914', 'Carpenter'),
    ('582914', 'Construction_laborer'),
    ('582914', 'FileClerk'),
    ('582914', 'GemWorker'),
    ('582914', 'Receptionist'),
    ('582914', 'Travel_guide'),
    ('582914', 'WordProcessors'),

    -- 2. Marco Bianchi (839201)
    ('839201', 'Carpenter'),
    ('839201', 'Construction_laborer'),
    ('839201', 'FileClerk'),
    ('839201', 'GemWorker'),
    ('839201', 'Receptionist'),
    ('839201', 'Travel_guide'),
    ('839201', 'WordProcessors'),

    -- 3. Sofia Romano (427189)
    ('427189', 'Carpenter'),
    ('427189', 'Construction_laborer'),
    ('427189', 'FileClerk'),
    ('427189', 'GemWorker'),
    ('427189', 'Receptionist'),
    ('427189', 'Travel_guide'),
    ('427189', 'WordProcessors'),

    -- 4. Luca Ferri (715493) - Settore IT / Tecnologico
    ('715493', 'Programmers'),
    ('715493', 'Graphic_Designers'),
    ('715493', 'Database_architects'),
    ('715493', 'Computer_Systems_Analysts'),
    ('715493', 'Data_Entry_Keyers'),
    ('715493', 'Landscaping_and_Groundskeeping_Workers'),
    ('715493', 'Helpers_Extraction_Workers'),

    -- 5. Giulia De Luca (294817) - Settore Relazioni / Assistenza
    ('294817', 'Customer_Service_representatives'),
    ('294817', 'Public_Relations_Specialists'),
    ('294817', 'Medical_Secretaries_and_Administrative_Assistants'),
    ('294817', 'Travel_guide'),
    ('294817', 'GemWorker'),
    ('294817', 'Carpenter'),
    ('294817', 'Helpers_Extraction_Workers');
