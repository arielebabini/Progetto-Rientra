-- ==============================================================================
-- Error Case 11: Worker Without Any Health Condition Descriptors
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

INSERT INTO person (person_id, first_name, surname)
VALUES 
    ('WorkerHealthy', 'Marta', 'Moretti'),
    ('WorkerWithoutHC', 'Claudio', 'Villa');

-- Only WorkerHealthy has descriptors; WorkerWithoutHC has none!
INSERT INTO hc_descriptor (person_id, icf_code, qualifier)
VALUES ('WorkerHealthy', 'b1143', 0);
