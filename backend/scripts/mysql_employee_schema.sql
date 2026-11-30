-- ==============================================================================
-- Central Bank of India — Payment Aggregator & RFQ Portal (PAPG)
-- MySQL Employee Directory Schema & Master Seed Script
-- ==============================================================================

CREATE DATABASE IF NOT EXISTS cbi_papg CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE cbi_papg;

-- 1. Create employees master table
CREATE TABLE IF NOT EXISTS employees (
    employee_id INT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL,
    mobile_no VARCHAR(50),
    designation VARCHAR(255),
    grade VARCHAR(50),
    department VARCHAR(255),
    dept_cd VARCHAR(50),
    location_type VARCHAR(20) NOT NULL COMMENT 'CO, RO, ZO, BO, ADMIN',
    branch_id INT NOT NULL,
    branch_name VARCHAR(255) NOT NULL,
    region_id INT NOT NULL,
    region_name VARCHAR(255) NOT NULL,
    zone_id INT NOT NULL,
    zone_name VARCHAR(255) NOT NULL,
    is_active CHAR(1) DEFAULT 'Y',
    password_hash VARCHAR(255) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_emp_email (email),
    INDEX idx_emp_role (location_type),
    INDEX idx_emp_branch (branch_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Optional sample real staff entries for initial bootstrap:
-- Central Office Administrator (CO)
INSERT INTO employees (
    employee_id, name, email, mobile_no, designation, grade, department, dept_cd,
    location_type, branch_id, branch_name, region_id, region_name, zone_id, zone_name, is_active
) VALUES (
    145538, 'Central Office Administrator', 'admin.co@cbi.co.in', '9820011223',
    'Chief Manager', 'Scale-IV', 'Information Technology', 'CO08646',
    'CO', 1000, 'Central Office Mumbai', 100, 'Corporate Office', 0, 'Central Office', 'Y'
) ON DUPLICATE KEY UPDATE name=VALUES(name), is_active='Y';

-- Zonal Manager (ZO)
INSERT INTO employees (
    employee_id, name, email, mobile_no, designation, grade, department, dept_cd,
    location_type, branch_id, branch_name, region_id, region_name, zone_id, zone_name, is_active
) VALUES (
    145539, 'West Zonal Head', 'zm.west@cbi.co.in', '9820022334',
    'Zonal Manager', 'Scale-V', 'Zonal Management', 'ZO001',
    'ZO', 1002, 'West Zonal Office', 10, 'Mumbai Metropolitan Region', 1, 'West Zone', 'Y'
) ON DUPLICATE KEY UPDATE name=VALUES(name), is_active='Y';

-- Regional Manager (RO)
INSERT INTO employees (
    employee_id, name, email, mobile_no, designation, grade, department, dept_cd,
    location_type, branch_id, branch_name, region_id, region_name, zone_id, zone_name, is_active
) VALUES (
    145540, 'Mumbai South Regional Head', 'rm.south@cbi.co.in', '9820033445',
    'Regional Manager', 'Scale-IV', 'Regional Operations', 'RO001',
    'RO', 1003, 'Mumbai South Regional Office', 10, 'Mumbai Region', 1, 'West Zone', 'Y'
) ON DUPLICATE KEY UPDATE name=VALUES(name), is_active='Y';

-- Branch Manager / Officer (BO)
INSERT INTO employees (
    employee_id, name, email, mobile_no, designation, grade, department, dept_cd,
    location_type, branch_id, branch_name, region_id, region_name, zone_id, zone_name, is_active
) VALUES (
    145541, 'Mumbai Main Branch Officer', 'bm.main@cbi.co.in', '9820044556',
    'Branch Manager', 'Scale-III', 'Retail & Digital Banking', 'BO001',
    'BO', 1001, 'Mumbai Main Branch', 10, 'Mumbai Region', 1, 'West Zone', 'Y'
) ON DUPLICATE KEY UPDATE name=VALUES(name), is_active='Y';
