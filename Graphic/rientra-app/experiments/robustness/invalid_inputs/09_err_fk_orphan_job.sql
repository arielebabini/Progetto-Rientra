-- ==============================================================================
-- Error Case 09: Referential Integrity Violation in 'job_evaluation'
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
VALUES ('WorkerReal09', 'Simone', 'Rinaldi');

INSERT INTO hc_descriptor (person_id, icf_code, qualifier)
VALUES ('WorkerReal09', 'b1143', 1);

-- 'UnknownWorkerZZ' does not exist in 'person' table
INSERT INTO job_evaluation (person_id, job_id)
VALUES ('UnknownWorkerZZ', 'JobAssemblatore');
