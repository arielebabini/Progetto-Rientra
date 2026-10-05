--
-- Second Case Study Database: Occupational Diseases & Impairments
-- Derived from clinical research data provided by INAIL / Academic research
--
DROP TABLE IF EXISTS disease_impairment;
DROP TABLE IF EXISTS diagnosis;
DROP TABLE IF EXISTS occupational_disease;
DROP TABLE IF EXISTS worker;

CREATE TABLE worker (
    worker_id VARCHAR(50) PRIMARY KEY,
    first_name VARCHAR(100) NOT NULL,
    surname VARCHAR(100) NOT NULL,
    birthday DATE
);

CREATE TABLE occupational_disease (
    disease_id VARCHAR(50) PRIMARY KEY,
    icd10_code VARCHAR(20) NOT NULL,
    disease_name VARCHAR(255) NOT NULL,
    affected_system VARCHAR(100)
);

CREATE TABLE diagnosis (
    diagnosis_id VARCHAR(50) PRIMARY KEY,
    worker_id VARCHAR(50) REFERENCES worker(worker_id),
    disease_id VARCHAR(50) REFERENCES occupational_disease(disease_id),
    severity_level VARCHAR(50)
);

CREATE TABLE disease_impairment (
    impairment_id VARCHAR(50) PRIMARY KEY,
    diagnosis_id VARCHAR(50) REFERENCES diagnosis(diagnosis_id),
    worker_id VARCHAR(50) REFERENCES worker(worker_id),
    icf_code VARCHAR(20) NOT NULL,
    qualifier INT NOT NULL
);

INSERT INTO occupational_disease VALUES ('DIS_COPD', 'J68.4', 'Broncopneumopatia cronica ostruttiva', 'Respiratory');
INSERT INTO occupational_disease VALUES ('DIS_HERNIA', 'M51.2', 'Ernia discale del tratto lombare', 'Musculoskeletal');
INSERT INTO occupational_disease VALUES ('DIS_HEARING', 'H83.3', 'Ipoacusia da rumore', 'Auditory');
INSERT INTO occupational_disease VALUES ('DIS_OSTEO', 'M90.3', 'Osteoartropatie dei cassoni/palombari', 'Musculoskeletal');
INSERT INTO occupational_disease VALUES ('DIS_BURSITIS', 'M70.4', 'Borsite cronica', 'Musculoskeletal');
INSERT INTO occupational_disease VALUES ('DIS_TENDINOPATHY', 'M76.8', 'Tendinopatia degenerativa quadricipite', 'Musculoskeletal');

INSERT INTO worker VALUES ('W_Magalli', 'Gianfranco', 'Magalli', '1978-09-29');
INSERT INTO diagnosis VALUES ('DIAG_01', 'W_Magalli', 'DIS_COPD', 'Severe');
INSERT INTO disease_impairment VALUES ('IMP_001', 'DIAG_01', 'W_Magalli', 'b440', 3);
INSERT INTO disease_impairment VALUES ('IMP_002', 'DIAG_01', 'W_Magalli', 'b445', 2);
INSERT INTO disease_impairment VALUES ('IMP_003', 'DIAG_01', 'W_Magalli', 'b455', 3);
INSERT INTO disease_impairment VALUES ('IMP_004', 'DIAG_01', 'W_Magalli', 'b4550', 3);
INSERT INTO diagnosis VALUES ('DIAG_02', 'W_Magalli', 'DIS_HERNIA', 'Moderate');
INSERT INTO disease_impairment VALUES ('IMP_005', 'DIAG_02', 'W_Magalli', 'b28013', 2);
INSERT INTO disease_impairment VALUES ('IMP_006', 'DIAG_02', 'W_Magalli', 'b710', 2);
INSERT INTO disease_impairment VALUES ('IMP_007', 'DIAG_02', 'W_Magalli', 'b715', 2);
INSERT INTO disease_impairment VALUES ('IMP_008', 'DIAG_02', 'W_Magalli', 'b730', 2);
INSERT INTO disease_impairment VALUES ('IMP_009', 'DIAG_02', 'W_Magalli', 'b780', 2);
INSERT INTO diagnosis VALUES ('DIAG_03', 'W_Magalli', 'DIS_HEARING', 'Severe');
INSERT INTO disease_impairment VALUES ('IMP_010', 'DIAG_03', 'W_Magalli', 'b230', 3);
INSERT INTO disease_impairment VALUES ('IMP_011', 'DIAG_03', 'W_Magalli', 'b240', 3);
INSERT INTO disease_impairment VALUES ('IMP_012', 'DIAG_02', 'W_Magalli', 'd410', 2);
INSERT INTO disease_impairment VALUES ('IMP_013', 'DIAG_02', 'W_Magalli', 'd4105', 2);
INSERT INTO disease_impairment VALUES ('IMP_014', 'DIAG_02', 'W_Magalli', 'd430', 3);
INSERT INTO disease_impairment VALUES ('IMP_015', 'DIAG_02', 'W_Magalli', 'd450', 2);
INSERT INTO disease_impairment VALUES ('IMP_016', 'DIAG_03', 'W_Magalli', 'd310', 3);
INSERT INTO disease_impairment VALUES ('IMP_017', 'DIAG_03', 'W_Magalli', 'd350', 3);
INSERT INTO diagnosis VALUES ('DIAG_04', 'W_Magalli', 'DIS_BURSITIS', 'Severe');
INSERT INTO disease_impairment VALUES ('IMP_018', 'DIAG_04', 'W_Magalli', 's43010', 3);
INSERT INTO disease_impairment VALUES ('IMP_019', 'DIAG_04', 'W_Magalli', 's43011', 3);
INSERT INTO worker VALUES ('W_Ionio', 'Felice', 'Ionio', '1991-05-14');
INSERT INTO diagnosis VALUES ('DIAG_05', 'W_Ionio', 'DIS_OSTEO', 'Severe');
INSERT INTO disease_impairment VALUES ('IMP_020', 'DIAG_05', 'W_Ionio', 'b710', 3);
INSERT INTO disease_impairment VALUES ('IMP_021', 'DIAG_05', 'W_Ionio', 'b715', 2);
INSERT INTO disease_impairment VALUES ('IMP_022', 'DIAG_05', 'W_Ionio', 'b28016', 2);
INSERT INTO disease_impairment VALUES ('IMP_023', 'DIAG_05', 'W_Ionio', 'b28015', 2);
INSERT INTO disease_impairment VALUES ('IMP_024', 'DIAG_05', 'W_Ionio', 'b730', 3);
INSERT INTO disease_impairment VALUES ('IMP_025', 'DIAG_05', 'W_Ionio', 'b740', 3);
INSERT INTO disease_impairment VALUES ('IMP_026', 'DIAG_05', 'W_Ionio', 'b780', 3);
INSERT INTO diagnosis VALUES ('DIAG_06', 'W_Ionio', 'DIS_BURSITIS', 'Severe');
INSERT INTO disease_impairment VALUES ('IMP_027', 'DIAG_06', 'W_Ionio', 'b7802', 3);
INSERT INTO disease_impairment VALUES ('IMP_028', 'DIAG_05', 'W_Ionio', 'd410', 2);
INSERT INTO disease_impairment VALUES ('IMP_029', 'DIAG_05', 'W_Ionio', 'd430', 3);
INSERT INTO disease_impairment VALUES ('IMP_030', 'DIAG_05', 'W_Ionio', 'd450', 2);
INSERT INTO worker VALUES ('W_Fantozzi', 'Pina', 'Fantozzi', '1985-03-15');
INSERT INTO diagnosis VALUES ('DIAG_07', 'W_Fantozzi', 'DIS_BURSITIS', 'Severe');
INSERT INTO disease_impairment VALUES ('IMP_031', 'DIAG_07', 'W_Fantozzi', 'b28015', 3);
INSERT INTO disease_impairment VALUES ('IMP_032', 'DIAG_07', 'W_Fantozzi', 'b28016', 2);
INSERT INTO disease_impairment VALUES ('IMP_033', 'DIAG_07', 'W_Fantozzi', 'b710', 3);
INSERT INTO disease_impairment VALUES ('IMP_034', 'DIAG_07', 'W_Fantozzi', 'b715', 3);
INSERT INTO diagnosis VALUES ('DIAG_08', 'W_Fantozzi', 'DIS_TENDINOPATHY', 'Severe');
INSERT INTO disease_impairment VALUES ('IMP_035', 'DIAG_08', 'W_Fantozzi', 'b730', 3);
INSERT INTO disease_impairment VALUES ('IMP_036', 'DIAG_08', 'W_Fantozzi', 'b740', 2);
INSERT INTO disease_impairment VALUES ('IMP_037', 'DIAG_08', 'W_Fantozzi', 'b780', 2);
INSERT INTO disease_impairment VALUES ('IMP_038', 'DIAG_07', 'W_Fantozzi', 'd410', 3);
INSERT INTO disease_impairment VALUES ('IMP_039', 'DIAG_07', 'W_Fantozzi', 'd4102', 2);
INSERT INTO disease_impairment VALUES ('IMP_040', 'DIAG_07', 'W_Fantozzi', 'd4105', 3);
INSERT INTO disease_impairment VALUES ('IMP_041', 'DIAG_07', 'W_Fantozzi', 'd430', 3);
INSERT INTO disease_impairment VALUES ('IMP_042', 'DIAG_07', 'W_Fantozzi', 'd446', 3);