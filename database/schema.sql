-- =====================================================================
-- GTTI 47NB SGD - College Management System
-- Database Schema (MySQL / MariaDB - XAMPP compatible)
-- =====================================================================

CREATE DATABASE IF NOT EXISTS gtti_47nb_sgd CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE gtti_47nb_sgd;

-- ---------------------------------------------------------------------
-- Admin login
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS admins (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ---------------------------------------------------------------------
-- Trades (fixed 6 trades of the college)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS trades (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE
);

INSERT INTO trades (name) VALUES
    ('Electronics Application'),
    ('Electrician'),
    ('Welding'),
    ('HVACR'),
    ('Mechanical Draftsman'),
    ('Civil Draftsman')
ON DUPLICATE KEY UPDATE name = VALUES(name);

-- ---------------------------------------------------------------------
-- Students
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS students (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    father_name VARCHAR(150) NOT NULL,
    roll_no VARCHAR(50) NOT NULL UNIQUE,
    cnic VARCHAR(20),
    dob DATE,
    phone VARCHAR(20),
    father_contact VARCHAR(20),
    photo VARCHAR(255),
    admission_date DATE NOT NULL,
    trade VARCHAR(100) NOT NULL,
    shift ENUM('Morning','Evening') NOT NULL,
    address TEXT,
    duration_years INT NOT NULL DEFAULT 2,   -- Morning = 2, Evening = 1 (auto-set)
    status ENUM('Active','Passed Out','Left') DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ---------------------------------------------------------------------
-- Student daily attendance (trade + shift wise)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS attendance_students (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    trade VARCHAR(100) NOT NULL,
    shift ENUM('Morning','Evening') NOT NULL,
    att_date DATE NOT NULL,
    status ENUM('Present','Absent') NOT NULL DEFAULT 'Absent',
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    UNIQUE KEY uniq_student_day (student_id, att_date)
);

-- ---------------------------------------------------------------------
-- Fees (yearly - not monthly)
-- 2-year (Morning) trades  -> 2 rows (year 1, year 2)
-- 1-year (Evening) trades  -> 1 row  (year 1)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS fees (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    year_number INT NOT NULL,          -- 1 or 2
    due_date DATE NOT NULL,            -- admission_date (+1 year for year 2)
    paid TINYINT(1) NOT NULL DEFAULT 0,
    paid_date DATE NULL,
    amount DECIMAL(10,2) DEFAULT 0,
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    UNIQUE KEY uniq_student_year (student_id, year_number)
);

-- ---------------------------------------------------------------------
-- Teachers
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS teachers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    photo VARCHAR(255),
    contact_no VARCHAR(20),
    rank_title VARCHAR(100),          -- Senior Teacher / Lab Assistant / etc
    trade VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS attendance_teachers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    teacher_id INT NOT NULL,
    att_date DATE NOT NULL,
    status ENUM('Present','Absent') NOT NULL DEFAULT 'Absent',
    FOREIGN KEY (teacher_id) REFERENCES teachers(id) ON DELETE CASCADE,
    UNIQUE KEY uniq_teacher_day (teacher_id, att_date)
);

-- ---------------------------------------------------------------------
-- Other Staff
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS staff (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    photo VARCHAR(255),
    contact_no VARCHAR(20),
    rank_title VARCHAR(100),          -- Peon / Sweeper / etc
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS attendance_staff (
    id INT AUTO_INCREMENT PRIMARY KEY,
    staff_id INT NOT NULL,
    att_date DATE NOT NULL,
    status ENUM('Present','Absent') NOT NULL DEFAULT 'Absent',
    FOREIGN KEY (staff_id) REFERENCES staff(id) ON DELETE CASCADE,
    UNIQUE KEY uniq_staff_day (staff_id, att_date)
);

-- ---------------------------------------------------------------------
-- Default admin account
-- Username: gtti_admin   Password: gtti@attendance2026
-- (password_hash below is generated by the app on first run if missing;
--  this row is a fallback using werkzeug pbkdf2 hash)
-- ---------------------------------------------------------------------
INSERT INTO admins (username, password_hash)
SELECT 'gtti_admin', 'PLACEHOLDER'
WHERE NOT EXISTS (SELECT 1 FROM admins WHERE username = 'gtti_admin');
