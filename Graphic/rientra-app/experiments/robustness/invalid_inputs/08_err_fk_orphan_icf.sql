-- ==============================================================================
-- Error Case 08: Referential Integrity Violation in 'hc_descriptor'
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
VALUES ('WorkerReal', 'Elena', 'Fontana');

-- 'GhostWorker99' does not exist in 'person' table
INSERT INTO hc_descriptor (person_id, icf_code, qualifier)
VALUES ('GhostWorker99', 'b1143', 2);
