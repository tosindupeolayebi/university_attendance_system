DROP TABLE IF EXISTS attendance_records CASCADE;

DROP TABLE IF EXISTS attendance_sessions CASCADE;

DROP TABLE IF EXISTS course_enrollment CASCADE;

DROP TABLE IF EXISTS courses CASCADE;

DROP TABLE IF EXISTS administrators CASCADE;

DROP TABLE IF EXISTS lecturers CASCADE;

DROP TABLE IF EXISTS students CASCADE;

DROP TABLE IF EXISTS programmes CASCADE;

DROP TABLE IF EXISTS departments CASCADE;

DROP TABLE IF EXISTS users CASCADE;


CREATE TABLE users (

    user_id SERIAL PRIMARY KEY,

    username VARCHAR(50) UNIQUE NOT NULL,

    email VARCHAR(100) UNIQUE NOT NULL,

    password_hash VARCHAR(255) NOT NULL,

    role VARCHAR(20) NOT NULL CHECK (role IN ('Administrator', 'Lecturer', 'Student')),

    is_active BOOLEAN DEFAULT TRUE NOT NULL,

    must_change_password BOOLEAN DEFAULT FALSE NOT NULL

);


CREATE TABLE departments (

    dept_id SERIAL PRIMARY KEY,

    dept_name VARCHAR(100) UNIQUE NOT NULL,

    dept_code VARCHAR(50) UNIQUE NOT NULL

);


CREATE TABLE programmes (

    prog_id SERIAL PRIMARY KEY,

    prog_name VARCHAR(100) NOT NULL,

    dept_id INT NOT NULL REFERENCES departments(dept_id) ON DELETE RESTRICT

);


CREATE TABLE students (

    student_id SERIAL PRIMARY KEY,

    matric_no VARCHAR(20) UNIQUE NOT NULL,

    full_name VARCHAR(150) NOT NULL,

    email VARCHAR(100) UNIQUE NOT NULL,

    level_of_study VARCHAR(20) NOT NULL,

    dept_id INT NOT NULL REFERENCES departments(dept_id) ON DELETE RESTRICT,

    prog_id INT NOT NULL REFERENCES programmes(prog_id) ON DELETE RESTRICT,

    user_id INT UNIQUE NOT NULL REFERENCES users(user_id) ON DELETE CASCADE

);


CREATE TABLE lecturers (

    lecturer_id SERIAL PRIMARY KEY,

    full_name VARCHAR(150) NOT NULL,

    email VARCHAR(100) UNIQUE NOT NULL,

    staff_number VARCHAR(50) UNIQUE NOT NULL,

    dept_id INT NOT NULL REFERENCES departments(dept_id) ON DELETE RESTRICT,

    user_id INT UNIQUE NOT NULL REFERENCES users(user_id) ON DELETE CASCADE

);


CREATE TABLE administrators (

    admin_id SERIAL PRIMARY KEY,

    full_name VARCHAR(150) NOT NULL,

    email VARCHAR(100) UNIQUE NOT NULL,

    user_id INT UNIQUE NOT NULL REFERENCES users(user_id) ON DELETE CASCADE

);


CREATE TABLE courses (

    course_id SERIAL PRIMARY KEY,

    course_code VARCHAR(10) UNIQUE NOT NULL,

    course_title VARCHAR(150) NOT NULL,

    dept_id INT NOT NULL REFERENCES departments(dept_id) ON DELETE RESTRICT,

    lecturer_id INT NOT NULL REFERENCES lecturers(lecturer_id) ON DELETE RESTRICT

);


CREATE TABLE course_enrollment (

    id SERIAL PRIMARY KEY,

    student_id INT NOT NULL REFERENCES students(student_id) ON DELETE CASCADE,

    course_id INT NOT NULL REFERENCES courses(course_id) ON DELETE CASCADE,

    enrolled_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    UNIQUE (student_id, course_id)

);



CREATE TABLE attendance_sessions (

    sess_id SERIAL PRIMARY KEY,

    course_id INT NOT NULL REFERENCES courses(course_id) ON DELETE CASCADE,

    lecturer_id INT NOT NULL REFERENCES lecturers(lecturer_id) ON DELETE RESTRICT,

    sess_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    sess_title VARCHAR(100) NOT NULL,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP

);


CREATE TABLE attendance_records (

    record_id SERIAL PRIMARY KEY,

    sess_id INT NOT NULL REFERENCES attendance_sessions(sess_id) ON DELETE CASCADE,

    student_id INT NOT NULL REFERENCES students(student_id) ON DELETE CASCADE,

    status VARCHAR(7) NOT NULL CHECK (status IN ('Present', 'Absent')),

    recorded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    UNIQUE (sess_id, student_id)

);
