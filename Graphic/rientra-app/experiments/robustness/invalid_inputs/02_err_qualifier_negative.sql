-- ==============================================================================
-- Error Case 02: Negative Qualifier Value (Below Allowed Range [0, 4])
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
VALUES ('WorkerErr02', 'Luigi', 'Verdi');

-- Qualifier -1 is invalid (valid range is 0 to 4)
INSERT INTO hc_descriptor (person_id, icf_code, qualifier)
VALUES ('WorkerErr02', 'b1143', -1);
