-- ==============================================================================
-- Error Case 04: Non-existent Job ID in Ontology
-- ==============================================================================

CREATE TABLE IF NOT EXISTS person (
    person_id TEXT PRIMARY KEY,
    first_name TEXT NOT NULL,
    surname TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS hc_descriptor (
    person_id TEXT NOT NULL,
    icf_code TEXT NOT NULL,
    qualifier INT NOT NULL
);

CREATE TABLE IF NOT EXISTS job_evaluation (
    person_id TEXT NOT NULL,
    job_id TEXT NOT NULL
);

INSERT INTO person (person_id, first_name, surname)
VALUES ('WorkerErr04', 'Anna', 'Neri');

INSERT INTO hc_descriptor (person_id, icf_code, qualifier)
VALUES ('WorkerErr04', 'b1143', 1);

-- 'JobAstronauta' does not exist in Rientr@ ontology JobList
INSERT INTO job_evaluation (person_id, job_id)
VALUES ('WorkerErr04', 'JobAstronauta');
