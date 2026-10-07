-- ==============================================================================
-- Error Case 07: Missing Required Column 'surname' in 'person' Table
-- ==============================================================================

-- Column 'surname' is missing from 'person' table definition
CREATE TABLE IF NOT EXISTS person (
    person_id TEXT PRIMARY KEY,
    first_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS hc_descriptor (
    person_id TEXT NOT NULL,
    icf_code TEXT NOT NULL,
    qualifier INT NOT NULL
);

INSERT INTO person (person_id, first_name)
VALUES ('WorkerMissingCol', 'Franco');

INSERT INTO hc_descriptor (person_id, icf_code, qualifier)
VALUES ('WorkerMissingCol', 'b1143', 0);
