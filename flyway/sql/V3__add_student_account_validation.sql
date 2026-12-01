 feature/project-management
--V3: Add student account validation

ALTER TABLE students
ADD COLUMN account_validated BOOLEAN NOT NULL DEFAULT FALSE;

CREATE INDEX idx_students_account_validated
ON students(account_validated);

ALTER TABLE students
ADD COLUMN account_validated BOOLEAN NOT NULL DEFAULT FALSE;
 main
