-- ==============================================================================
-- Error Case 03: Qualifier Overflow (Above Allowed Range [0, 4])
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
VALUES ('WorkerErr03', 'Paola', 'Bianchi');

-- Qualifier 5 is invalid (valid range is 0 to 4)
INSERT INTO hc_descriptor (person_id, icf_code, qualifier)
VALUES ('WorkerErr03', 'b1143', 5);
