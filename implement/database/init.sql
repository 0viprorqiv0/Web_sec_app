BEGIN;
CREATE EXTENSION pgcrypto;
CREATE ROLE portal_a LOGIN;
CREATE ROLE portal_b LOGIN;
CREATE TABLE student (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    student_code text UNIQUE NOT NULL,
    password_hash text NOT NULL
);
CREATE TABLE app_session (
    token_hash text PRIMARY KEY,
    student_id uuid NOT NULL REFERENCES student,
    expires_at timestamptz NOT NULL
);
CREATE TABLE section (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    course_code text UNIQUE NOT NULL,
    title text NOT NULL,
    term text NOT NULL DEFAULT 'HK 1 · 2026–2027',
    time_slot text NOT NULL,
    capacity int NOT NULL CHECK (capacity > 0)
);
CREATE TABLE enrollment (
    receipt_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id uuid NOT NULL REFERENCES student,
    section_id uuid NOT NULL REFERENCES section,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE(student_id, section_id)
);
CREATE INDEX ON enrollment(section_id);
GRANT SELECT ON student, section, enrollment, app_session TO portal_a, portal_b;
GRANT INSERT, DELETE ON app_session TO portal_a, portal_b;
GRANT INSERT ON enrollment TO portal_a, portal_b;
-- PostgreSQL requires UPDATE privilege for SELECT FOR UPDATE.
GRANT UPDATE (capacity) ON section TO portal_a, portal_b;

-- Fresh lab only. COPY creates an owner-only file outside PGDATA.
CREATE TEMP TABLE bootstrap ON COMMIT DROP AS
SELECT code,encode(gen_random_bytes(18),'hex') AS initial_password
FROM (VALUES ('SV001'), ('SV002')) s(code);
COPY bootstrap TO '/var/lib/postgresql/students.local';
INSERT INTO student(student_code,password_hash)
SELECT code, crypt(initial_password, gen_salt('bf', 11)) FROM bootstrap;
INSERT INTO section(course_code,title,time_slot,capacity) VALUES
('IT101','Cơ sở dữ liệu','Thứ 2 · 07:30 – 09:30',30),
('IT205','Mạng máy tính','Thứ 4 · 13:30 – 15:30',25),
('IT303','An toàn ứng dụng web','Thứ 6 · 09:45 – 11:45',1);
INSERT INTO enrollment(student_id,section_id)
SELECT s.id,c.id FROM student s CROSS JOIN section c
WHERE (s.student_code,c.course_code) IN (('SV001','IT101'),('SV002','IT205'));
COMMIT;
\i /config/upgrade.sql
