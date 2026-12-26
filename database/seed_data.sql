INSERT INTO users (username, email, password_hash, role, is_active) VALUES
('admin',          'admin@example.edu',      '$2b$12$.Qy6KzZZ8joUtQYFNtqeLOrxnZngSKIEunUFi.Mq9ypK6Aet5f7li',  'Administrator', TRUE),
('samsmith',        'ssmith@example.edu',      '$2b$12$.Qy6KzZZ8joUtQYFNtqeLOrxnZngSKIEunUFi.Mq9ypK6Aet5f7li',  'Lecturer',      TRUE),
('azariagrey',      'agrey@example.edu',       '$2b$12$.Qy6KzZZ8joUtQYFNtqeLOrxnZngSKIEunUFi.Mq9ypK6Aet5f7li',  'Lecturer',      TRUE),
('aaliyahmichaels', 'amichaels@example.edu',   '$2b$12$.Qy6KzZZ8joUtQYFNtqeLOrxnZngSKIEunUFi.Mq9ypK6Aet5f7li',  'Lecturer',      TRUE),
('benjamincarter',  'bcarter@example.edu',     '$2b$12$.Qy6KzZZ8joUtQYFNtqeLOrxnZngSKIEunUFi.Mq9ypK6Aet5f7li',  'Lecturer',      TRUE),
('adastudent',    'astudent@example.edu',    '$2b$12$.Qy6KzZZ8joUtQYFNtqeLOrxnZngSKIEunUFi.Mq9ypK6Aet5f7li',  'Student',       TRUE),
('bolastudent',     'bstudent@example.edu',      '$2b$12$.Qy6KzZZ8joUtQYFNtqeLOrxnZngSKIEunUFi.Mq9ypK6Aet5f7li',  'Student',       TRUE),
('chidistudent',   'cstudent@example.edu',     '$2b$12$.Qy6KzZZ8joUtQYFNtqeLOrxnZngSKIEunUFi.Mq9ypK6Aet5f7li',  'Student',       TRUE),
('dayostudent',      'dstudent@example.edu',       '$2b$12$.Qy6KzZZ8joUtQYFNtqeLOrxnZngSKIEunUFi.Mq9ypK6Aet5f7li',  'Student',       TRUE);


INSERT INTO departments (dept_name, dept_code) VALUES
('Computer Science',     'CSC'),
('Software Engineering', 'SEN'),
('Mass Communications',  'MAS'),
('Economics',            'ECO');


INSERT INTO programmes (prog_name, dept_id) VALUES
('BSc Computer Science',     1),
('BSc Software Engineering', 2),
('BSc Mass Communications',  3),
('BSc Economics',            4);


INSERT INTO administrators (full_name, email, user_id) VALUES
('System Administrator', 'admin@example.edu', 1);


INSERT INTO lecturers (full_name, email, staff_number, dept_id, user_id) VALUES
('Sam Smith',        'ssmith@example.edu',    'STAFF001', 1, 2),
('Azaria Grey',      'agrey@example.edu',     'STAFF002', 2, 3),
('Aaliyah Michaels', 'amichaels@example.edu', 'STAFF003', 3, 4),
('Benjamin Carter',  'bcarter@example.edu',   'STAFF004', 4, 5);


INSERT INTO students (matric_no, full_name, email, level_of_study, dept_id, prog_id, user_id) VALUES
('90000000245', 'Ada Student',  'astudent@example.edu', '100', 1, 1, 6),
('90000000246', 'Bola Student',   'bstudent@example.edu',   '200', 2, 2, 7),
('90000000247', 'Chidi Student', 'cstudent@example.edu',  '300', 3, 3, 8),
('90000000248', 'Dayo Student',    'dstudent@example.edu',    '400', 4, 4, 9);


INSERT INTO courses (course_code, course_title, dept_id, lecturer_id) VALUES
-- 100 Level
('CSC101', 'Introduction to Computer Science',      1, 1),
('CSC112', 'Databases',                             1, 1),
('SEN101', 'Introduction to Software Engineering',  2, 2),
('SEN122', 'Software Requirements Engineering',     2, 2),
('MAS101', 'Introduction to Journalism',            3, 3),
('MAS102', 'Introduction to Mass Communication',    3, 3),
('ECO101', 'Introduction to Economics',             4, 4),
('ECO112', 'Microeconomics I',                      4, 4),

-- 200 Level
('CSC201', 'Computer Programming I',                1, 1),
('CSC214', 'Introduction to Cybersecurity',         1, 1),
('SEN201', 'Software Design and Architecture',      2, 2),
('SEN212', 'Software Testing and Quality Assurance',2, 2),
('MAS201', 'Media and Communication Ethics',        3, 3),
('MAS202', 'Media Writing',                         3, 3),
('ECO201', 'Macroeconomics I',                      4, 4),
('ECO222', 'Econometrics and the Real World',       4, 4),

-- 300 Level
('CSC301', 'Algorithms',                            1, 1),
('CSC323', 'Formal Methods',                        1, 1),
('SEN311', 'Software Graphics and Design',          2, 2),
('SEN323', 'Software Maintenance and Evolution',    2, 2),
('MAS301', 'Entertainment Law',                     3, 3),
('MAS302', 'Media Management',                      3, 3),
('ECO312', 'International Economics',               4, 4),
('ECO327', 'Development Economics',                 4, 4),

-- 400 Level
('CSC401', 'Advanced Algorithms',                   1, 1),
('CSC412', 'Research Methods in Computer Science',  1, 1),
('SEN401', 'Advanced Software Engineering Topics',  2, 2),
('SEN421', 'Software Final Research',               2, 2),
('MAS401', 'Mass Communication and Media Research', 3, 3),
('MAS402', 'Media Production',                      3, 3),
('ECO411', 'Advanced Economic Theory',              4, 4),
('ECO425', 'Economic Policy Analysis',              4, 4);


INSERT INTO course_enrollment (student_id, course_id) VALUES
(1, 1),   -- Ada   -> CSC101
(1, 2),   -- Ada   -> CSC112
(2, 11),  -- Bola  -> SEN201
(2, 12),  -- Bola  -> SEN212
(3, 21),  -- Chidi -> MAS301
(3, 22),  -- Chidi -> MAS302
(4, 31),  -- Dayo  -> ECO411
(4, 32);  -- Dayo  -> ECO425



INSERT INTO attendance_sessions (course_id, lecturer_id, sess_date, sess_title) VALUES
(1,  1, '2026-05-05 09:00:00', 'CSC101 - Week 1: Introduction'),
(1,  1, '2026-05-12 09:00:00', 'CSC101 - Week 2: Number Systems'),
(1,  1, '2026-05-19 09:00:00', 'CSC101 - Week 3: Logic Gates'),
(11, 2, '2026-05-06 09:00:00', 'SEN201 - Week 1: Design Principles'),
(11, 2, '2026-05-13 09:00:00', 'SEN201 - Week 2: UML Diagrams'),
(11, 2, '2026-05-20 09:00:00', 'SEN201 - Week 3: Architecture Patterns'),
(21, 3, '2026-05-07 11:00:00', 'MAS301 - Week 1: Entertainment Law Basics'),
(21, 3, '2026-05-14 11:00:00', 'MAS301 - Week 2: Copyright and IP'),
(31, 4, '2026-05-08 10:00:00', 'ECO411 - Week 1: Advanced Theory Intro'),
(31, 4, '2026-05-15 10:00:00', 'ECO411 - Week 2: General Equilibrium');



INSERT INTO attendance_records (sess_id, student_id, status) VALUES
-- Ada on CSC101
(1, 1, 'Present'),
(2, 1, 'Present'),
(3, 1, 'Absent'),

-- Bola on SEN201
(4, 2, 'Present'),
(5, 2, 'Present'),
(6, 2, 'Present'),

-- Chidi on MAS301
(7, 3, 'Present'),
(8, 3, 'Absent'),

-- Dayo on ECO411
(9,  4, 'Present'),
(10, 4, 'Present');
