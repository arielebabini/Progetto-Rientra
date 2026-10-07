-- ==============================================================================
-- Error Case 10: Invalid ICF Code Prefix (Must start with 'b', 'd', or 's')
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
VALUES ('WorkerErr10', 'Fabio', 'Conti');

-- 'z1234' has an invalid prefix ('z' is not a valid ICF component)
INSERT INTO hc_descriptor (person_id, icf_code, qualifier)
VALUES ('WorkerErr10', 'z1234', 2);
