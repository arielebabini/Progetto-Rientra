-- ==============================================================================
-- Error Case 05: Duplicate Person ID in Batch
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

-- Two rows with duplicate person_id 'WorkerDuplicate'
INSERT INTO person (person_id, first_name, surname)
VALUES 
    ('WorkerDuplicate', 'Marco', 'Galli'),
    ('WorkerDuplicate', 'Marco', 'Galli_Alias');

INSERT INTO hc_descriptor (person_id, icf_code, qualifier)
VALUES ('WorkerDuplicate', 'b1143', 2);
