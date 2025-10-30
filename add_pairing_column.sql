-- Add pairing column to existing users table
-- Run this SQL script in your MySQL database

USE evana_db;

-- Add the paired_with_email column to the user table
ALTER TABLE user 
ADD COLUMN paired_with_email VARCHAR(120) NULL 
AFTER role;

-- Add an index for better performance on pairing queries
CREATE INDEX idx_user_paired_email ON user(paired_with_email);

-- Verify the changes
DESCRIBE user;

-- Show current users (optional - to see the new column)
SELECT id, name, email, role, paired_with_email, created_at FROM user;