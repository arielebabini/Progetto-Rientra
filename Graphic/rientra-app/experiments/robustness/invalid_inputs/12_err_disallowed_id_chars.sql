-- ==============================================================================
-- Error Case 12: Worker ID with Disallowed Special Characters and Spaces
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

-- Identifier contains invalid characters and spaces incompatible with URI specs
INSERT INTO person (person_id, first_name, surname)
VALUES ('Worker ID With Spaces!', 'Giovanni', 'Storti');

INSERT INTO hc_descriptor (person_id, icf_code, qualifier)
VALUES ('Worker ID With Spaces!', 'b1143', 1);
