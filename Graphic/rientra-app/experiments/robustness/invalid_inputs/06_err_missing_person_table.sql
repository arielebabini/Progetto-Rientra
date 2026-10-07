-- ==============================================================================
-- Error Case 06: Missing Required 'person' Table (Schema Violation)
-- ==============================================================================

-- Table 'person' is deliberately omitted!
CREATE TABLE IF NOT EXISTS hc_descriptor (
    person_id TEXT NOT NULL,
    icf_code TEXT NOT NULL,
    qualifier INT NOT NULL
);

INSERT INTO hc_descriptor (person_id, icf_code, qualifier)
VALUES ('WorkerOrphan', 'b1143', 1);
