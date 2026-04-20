-- Caveman Database Systems
-- Test script: Set up a database for testing the program

-- <<<<< Schema provided in assignment >>>>>

-- CMPUT291 - Winter 2026
-- Mini Project I - Database Schema (DDL)

-- Drop tables if they exist
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS certificates;
DROP TABLE IF EXISTS grades;
DROP TABLE IF EXISTS completion;
DROP TABLE IF EXISTS lessons;
DROP TABLE IF EXISTS modules;
DROP TABLE IF EXISTS enrollments;
DROP TABLE IF EXISTS courses;
DROP TABLE IF EXISTS users;

-- ============================================================================
-- USERS TABLE
-- ============================================================================
CREATE TABLE users (
    uid INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    role TEXT NOT NULL CHECK(role IN ('Student', 'Instructor', 'Admin')),
    pwd TEXT NOT NULL
);

-- ============================================================================
-- COURSES TABLE
-- ============================================================================
CREATE TABLE courses (
    cid INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    category TEXT,
    price REAL NOT NULL CHECK(price >= 0),
    pass_grade REAL NOT NULL CHECK(pass_grade >= 0 AND pass_grade <= 100),
    max_students INTEGER NOT NULL CHECK(max_students > 0)
);

-- ============================================================================
-- ENROLLMENTS TABLE
-- ============================================================================
-- A student can have multiple enrollments in the same course over time
-- Active enrollment: current timestamp is between start_ts and end_ts AND role = 'Student'
-- PRIMARY KEY: (cid, uid, start_ts) allows multiple enrollments but ensures uniqueness per enrollment
CREATE TABLE enrollments (
    cid INTEGER NOT NULL,
    uid INTEGER NOT NULL,
    start_ts TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    end_ts TIMESTAMP NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('Student', 'Instructor')),
    PRIMARY KEY (cid, uid, start_ts),
    FOREIGN KEY (cid) REFERENCES courses(cid) ON DELETE CASCADE,
    FOREIGN KEY (uid) REFERENCES users(uid) ON DELETE CASCADE
);

-- ============================================================================
-- MODULES TABLE
-- ============================================================================
CREATE TABLE modules (
    cid INTEGER NOT NULL,
    mid INTEGER NOT NULL,
    name TEXT NOT NULL,
    summary TEXT,
    weight REAL NOT NULL CHECK(weight >= 0),
    PRIMARY KEY (cid, mid),
    FOREIGN KEY (cid) REFERENCES courses(cid) ON DELETE CASCADE
);

-- ============================================================================
-- LESSONS TABLE
-- ============================================================================
CREATE TABLE lessons (
    cid INTEGER NOT NULL,
    mid INTEGER NOT NULL,
    lid INTEGER NOT NULL,
    title TEXT NOT NULL,
    duration INTEGER NOT NULL CHECK(duration >= 0),
    content TEXT,
    PRIMARY KEY (cid, mid, lid),
    FOREIGN KEY (cid, mid) REFERENCES modules(cid, mid) ON DELETE CASCADE
);

-- ============================================================================
-- COMPLETION TABLE
-- ============================================================================
-- A student can complete the same lesson multiple times across different enrollments
-- PRIMARY KEY: (uid, cid, mid, lid, ts) allows tracking completion per enrollment period
CREATE TABLE completion (
    uid INTEGER NOT NULL,
    cid INTEGER NOT NULL,
    mid INTEGER NOT NULL,
    lid INTEGER NOT NULL,
    ts TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (uid, cid, mid, lid, ts),
    FOREIGN KEY (uid) REFERENCES users(uid) ON DELETE CASCADE,
    FOREIGN KEY (cid, mid, lid) REFERENCES lessons(cid, mid, lid) ON DELETE CASCADE
);

-- ============================================================================
-- GRADES TABLE
-- ============================================================================
-- A student can receive multiple grades for the same module across different enrollments
-- PRIMARY KEY: (uid, cid, mid, received_ts) allows multiple grades per module over time
CREATE TABLE grades (
    uid INTEGER NOT NULL,
    cid INTEGER NOT NULL,
    mid INTEGER NOT NULL,
    received_ts TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    grade REAL NOT NULL CHECK(grade >= 0 AND grade <= 100),
    PRIMARY KEY (uid, cid, mid, received_ts),
    FOREIGN KEY (uid) REFERENCES users(uid) ON DELETE CASCADE,
    FOREIGN KEY (cid, mid) REFERENCES modules(cid, mid) ON DELETE CASCADE
);

-- ============================================================================
-- CERTIFICATES TABLE
-- ============================================================================
-- A student can earn multiple certificates for the same course across different enrollments
-- PRIMARY KEY: (cid, uid, received_ts) allows multiple certificates over time
CREATE TABLE certificates (
    cid INTEGER NOT NULL,
    uid INTEGER NOT NULL,
    received_ts TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    final_grade REAL NOT NULL CHECK(final_grade >= 0 AND final_grade <= 100),
    PRIMARY KEY (cid, uid, received_ts),
    FOREIGN KEY (cid) REFERENCES courses(cid) ON DELETE CASCADE,
    FOREIGN KEY (uid) REFERENCES users(uid) ON DELETE CASCADE
);

-- ============================================================================
-- PAYMENTS TABLE
-- ============================================================================
-- A student can make multiple payments for the same course (multiple enrollments)
-- PRIMARY KEY: (uid, cid, ts) ensures unique payment records
CREATE TABLE payments (
    uid INTEGER NOT NULL,
    cid INTEGER NOT NULL,
    ts TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    credit_card_no TEXT NOT NULL,
    expiry_date TEXT NOT NULL,
    PRIMARY KEY (uid, cid, ts),
    FOREIGN KEY (uid) REFERENCES users(uid) ON DELETE CASCADE,
    FOREIGN KEY (cid) REFERENCES courses(cid) ON DELETE CASCADE
);

-- ============================================================================
-- END OF SCHEMA
-- ============================================================================


-- Tests for login functionality
-- 1. Login as student
-- 2. Login as instructor
-- 3. Login as admin

INSERT INTO users (uid, name, email, role, pwd) VALUES
    (1, 'Student Test', 'student@example.com', 'Student', 'test1'),
    (2, 'Instructor Test', 'instructor@example.com', 'Instructor', 'test2'),
    (3, 'Admin Test', 'admin@example.com', 'Admin', 'test3')

;

-- <<<<< Tests of Functionality >>>>>

-- Searching for courses
-- Test 1: Keyword 'rock', no filters
-- Test 2: Keyword 'Test-2', category 'Test-2A'
-- Test 3: Keyword 'Test-3', price range 10 to 30

INSERT INTO courses (cid, title, description, category, price, pass_grade, max_students) VALUES

    (1, 'Test-1 rock',	'Test keywords in title',				'Test-1',	1,  1,  1),
    (2, 'Test-1',	'Test keywords in description: rock',			'Test-1',	1,  1,  1),
    (3, 'Test-1 rOcK',	'Test case insensitive match',				'Test-1',	1,  1,  1),
    (4, 'Test-1 ROCK',	'Test case insensitive match',				'Test-1',	1,  1,  1),
    (5, 'Test-1',	'Test case insensitive match: rOcK',			'Test-1',  	1,  1,  1),
    (6, 'Test-1',	'Test case insensitive match: ROCK',			'Test-1', 	1,  1,  1),
    (7, 'Test-1 rock',	'Test 1 should return 7 rows (including this one)',	'Test-1',	1,  1,  1),

    (8,  'Test-2',	'Test 2 should return only this row',	'Test-2A',	1,  1,  1),
    (9,  'Test-2',	'If you can see this, test 2 failed!',	'Test-2B',	1,  1,  1),
    (10, 'Test-2',	'If you can see this, test 2 failed!',	'xxTest-2Axx',	1,  1,  1),
    (11, 'Test-2',	'If you can see this, test 2 failed!',	'',		1,  1,  1),
    (12, 'Test-2',	'If you can see this, test 2 failed!',	NULL,		1,  1,  1),

    (13, 'Test-3',	'Test 3 should return 3 rows',		'Test-3',	10, 1,  1),
    (14, 'Test-3',	'Test 3 should return 3 rows',		'Test-3',	20, 1,  1),
    (15, 'Test-3',	'Test 3 should return 3 rows',		'Test-3',	30, 1,  1),
    (16, 'Test-3',	'If you can see this, test 3 failed!',	'Test-3',	9,  1,  1),
    (17, 'Test-3',	'If you can see this, test 3 failed!',	'Test-3',	31, 1,  1)

;

-- Enroll in course as student
-- Test 4: Search for 'Test-4', no filters
--     Try to enroll in Test-4A (should succeed)
--     Try to enroll in Test-4B (should fail because course is full)
--     Try to enroll in Test-4C (should fail because student is already enrolled)
--     Try to enroll in Test-4D (should succeed despite previous enrollment, because end_ts is in the past)
--     Try to enroll in Test-4E (should succeed despite previous enrollment, because enrollment role is Instructor)
--     Try to enroll in Test-4F (should succeed; tests whether enrollment_count counts enrollments that have ended)
--     Try to enroll in Test-4G (should succeed; tests whether enrollment_count counts enrollments where role is Instructor)

INSERT INTO courses (cid, title, description, category, price, pass_grade, max_students) VALUES

    (18, 'Test-4A',	'Enrollment should succeed',	'Test-4',	1, 1, 100),
    (19, 'Test-4B',	'Enrollment should fail',	'Test-4',	1, 1, 1),
    (20, 'Test-4C',	'Enrollment should fail',	'Test-4',	1, 1, 100),
    (21, 'Test-4D',	'Enrollment should succeed',	'Test-4',	1, 1, 100),
    (22, 'Test-4E',	'Enrollment should succeed',	'Test-4',	1, 1, 100),
    (23, 'Test-4F',	'Enrollment should succeed',	'Test-4',	1, 1, 1),
    (24, 'Test-4G',	'Enrollment should succeed',	'Test-4',	1, 1, 1)

;

INSERT INTO users (uid, name, email, role, pwd) VALUES
    (4, 'Dummy Student 1', 'dummys1@example.com', 'Student', 'dummy');

INSERT INTO enrollments (cid, uid, start_ts, end_ts, role) VALUES

    (19,	4,	'2026-01-01T00:00:00',	'2027-01-01T00:00:00',	'Student'),    -- Fill Test-4B
    (20,	1,	'2026-01-01T00:00:00',	'2027-01-01T00:00:00',	'Student'),    -- Enroll student 1 in Test-4C
    (21,	1,	'2014-01-01T00:00:00',	'2024-01-01T00:00:00',	'Student'),    -- Inactive enrollment
    (23,	4,	'2014-01-01T00:00:00',	'2024-01-01T00:00:00',  'Student'),    -- Inactive enrollment
    (22,	1,	'2026-01-01T00:00:00',	'2027-01-01T00:00:00',	'Instructor'), -- Inactive enrollment
    (24,	4,	'2026-01-01T00:00:00',	'2027-01-01T00:00:00',	'Instructor')  -- Inactive enrollment

;

-- Test 5: Test 'view enrolled courses' function

INSERT INTO courses (cid, title, description, category, price, pass_grade, max_students) VALUES

    (25, 'Test-5',	'Test: View enrolled courses',	'Test-5',	1, 1, 1)

;

INSERT INTO modules (cid, mid, name, summary, weight) VALUES

    (25,	1,	'Test-5.1',	'',	1),
    (25,	2,	'Test-5.2',	'',	2),
    (25,	3,	'Test-5.3',	'',	3)

;

INSERT INTO lessons (cid, mid, lid, title, duration, content) VALUES

    (25,	1,	1,	'Test-5.1.1 (status should be Completed)',	1,	'Lorem ipsum'), -- Completed
    (25,	1,	2,	'Test-5.1.2 (status should be Not Completed)',	1,	'Lorem ipsum'), -- Completed during previous enrollment period
    (25,	1,	3,	'Test-5.1.3 (status should be Not Completed)',	1,	'Lorem ipsum')  -- Never completed

;

INSERT INTO enrollments (cid, uid, start_ts, end_ts, role) VALUES

    (25, 1, '2014-01-01 00:00:00', '2019-01-01 00:00:00', 'Student'),
    (25, 1, '2026-01-01 00:00:00', '2028-01-01 00:00:00', 'Student')
;

INSERT INTO completion (cid, uid, mid, lid, ts) VALUES

    (25, 1, 1, 1, '2026-02-01 05:00:00'),
    (25, 1, 1, 2, '2017-02-01 05:00:00')

;

-- Test 6: Test certificate recalculation
--   Login as Test Instructor
--   Change passing grade of Test-6 from 50 to 70

INSERT INTO users (uid, name, email, role, pwd) VALUES

--  (4,  'Dummy Student 1', 'dummys1@example.com', 'Student', 'dummy'),
    (5,  'Dummy Student 2', 'dummys2@example.com', 'Student', 'dummy'),
    (6,  'Dummy Student 3', 'dummys3@example.com', 'Student', 'dummy'),
    (7,  'Dummy Student 4', 'dummys4@example.com', 'Student', 'dummy'),
    (8,  'Dummy Student 5', 'dummys5@example.com', 'Student', 'dummy'),
    (9,  'Dummy Student 6', 'dummys6@example.com', 'Student', 'dummy'),
    (10, 'Dummy Student 7', 'dummys7@example.com', 'Student', 'dummy'),
    (11, 'Dummy Student 8', 'dummys8@example.com', 'Student', 'dummy'),
    (12, 'Dummy Student 9', 'dummys9@example.com', 'Student', 'dummy'),
    (13, 'Dummy Student 10', 'dummys10@example.com', 'Student', 'dummy')

;

INSERT INTO courses (cid, title, description, category, price, pass_grade, max_students) VALUES

    (26, 'Test-6',	'Test: Change pass grade from 50 to 70',	'Test-6',	1, 50, 10)

;

INSERT INTO modules (cid, mid, name, summary, weight) VALUES

    (26,	1,	'Test-6.1',	'',	1),
    (26,	2,	'Test-6.2',	'',	2)

;

INSERT INTO lessons (cid, mid, lid, title, duration, content) VALUES

    (26,	1,	1,	'Test-6.1.1',	1,	'Lorem ipsum'),
    (26,	2,	1,	'Test-6.2.1',	1,	'Lorem ipsum')

;

INSERT INTO enrollments (cid, uid, start_ts, end_ts, role) VALUES

    (26, 2, '2026-01-01 00:00:00', '2028-01-01 00:00:00', 'Instructor'), -- Make Test Instructor the teacher of the course

    (26, 4, '2026-01-01 00:00:00', '2028-01-01 00:00:00', 'Student'),
    (26, 5, '2026-01-01 00:00:00', '2028-01-01 00:00:00', 'Student'),
    (26, 6, '2026-01-01 00:00:00', '2028-01-01 00:00:00', 'Student'),
    (26, 7, '2026-01-01 00:00:00', '2028-01-01 00:00:00', 'Student'),
    (26, 8, '2026-01-01 00:00:00', '2028-01-01 00:00:00', 'Student'),
    (26, 9, '2026-01-01 00:00:00', '2028-01-01 00:00:00', 'Student'),
    (26, 10, '2026-01-01 00:00:00', '2028-01-01 00:00:00', 'Student'),
    (26, 11, '2026-01-01 00:00:00', '2028-01-01 00:00:00', 'Student'),
    (26, 12, '2014-01-01 00:00:00', '2016-01-01 00:00:00', 'Student'), -- Inactive enrollment, should keep cert
    (26, 13, '2014-01-01 00:00:00', '2016-01-01 00:00:00', 'Student')  -- Inactive enrollment, should not get cert
;

INSERT INTO completion (cid, uid, mid, lid, ts) VALUES

    (26, 4, 1, 1, '2026-02-01 05:00:00'), -- Should get certificate
    (26, 4, 2, 1, '2026-02-01 05:00:00'),

    (26, 5, 1, 1, '2026-02-01 05:00:00'), -- Should keep existing certificate
    (26, 5, 2, 1, '2026-02-01 05:00:00'),

    (26, 6, 1, 1, '2026-02-01 05:00:00'), -- Should not get certificate

    (26, 7, 1, 1, '2026-02-01 05:00:00'), -- Should lose existing certificate

    (26, 8, 1, 1, '2026-02-01 05:00:00'), -- Weighted avg test: Should not get certificate
    (26, 8, 2, 1, '2026-02-01 05:00:00'),

    (26, 9, 1, 1, '2026-02-01 05:00:00'), -- Weighted avg test: Should lose existing certificate
    (26, 9, 2, 1, '2026-02-01 05:00:00'),

    (26, 10, 1, 1, '2026-02-01 05:00:00'), -- Weighted avg test: Should get certificate
    (26, 10, 2, 1, '2026-02-01 05:00:00'),

    (26, 11, 1, 1, '2026-02-01 05:00:00'), -- Weighted avg test: Should keep certificate
    (26, 11, 2, 1, '2026-02-01 05:00:00'),

    (26, 12, 1, 1, '2026-02-01 05:00:00'), -- Inactive enrollment; should not get certificate despite passing
    (26, 12, 2, 1, '2026-02-01 05:00:00'),

    (26, 13, 1, 1, '2026-02-01 05:00:00')  -- Inactive enrollment; should keep existing certificate despite failing

;

INSERT INTO grades (uid, cid, mid, grade) VALUES

    (4, 26, 1, 100), -- Pass
    (4, 26, 2, 100),

    (5, 26, 1, 100), -- Pass
    (5, 26, 2, 100),

    (6, 26, 1, 100), -- Lessons not completed; fail
    (6, 26, 2, 100),

    (7, 26, 1, 100), -- Lessons not completed; fail
    (7, 26, 2, 100),

    (8, 26, 1, 100),  -- Weighted avg 66.6%; fail
    (8, 26, 2, 50),

    (9, 26, 1, 60), -- Weighted avg 60%; fail

    (10, 26, 2, 70), -- Weighted avg 70%; pass

    (11, 26, 1, 50), -- Weighted avg 83%; pass
    (11, 26, 2, 100),

    (12, 26, 1, 100), -- Inactive enrollment: Should not get certificate
    (12, 26, 2, 100),

    (13, 26, 1, 0),   -- Inactive enrollment: Should keep certificate
    (13, 26, 2, 0)

;

INSERT INTO certificates (cid, uid, final_grade) VALUES

    (26, 5, 100),
    (26, 7, 100),
    (26, 9, 100),
    (26, 11, 100),
    (26, 13, 100)

;

