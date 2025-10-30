-- ================================================================
-- EVANA DATABASE MIGRATION SCRIPT
-- Run this script in your MySQL server to update the database structure
-- Password: namrata19
-- ================================================================

USE evana_db;

-- ================================================================
-- STEP 1: BACKUP EXISTING DATA (RECOMMENDED)
-- ================================================================
-- Before running this script, backup your existing data:
-- mysqldump -u root -p evana_db > evana_backup_$(date +%Y%m%d_%H%M%S).sql

-- ================================================================
-- STEP 2: UPDATE USER TABLE STRUCTURE
-- ================================================================

-- Add new columns to user table if they don't exist
ALTER TABLE user 
ADD COLUMN IF NOT EXISTS created_at DATETIME DEFAULT CURRENT_TIMESTAMP;

-- Add index on email for faster lookups
CREATE INDEX IF NOT EXISTS idx_user_email ON user(email);

-- Ensure proper constraints
ALTER TABLE user 
MODIFY COLUMN name VARCHAR(100) NOT NULL,
MODIFY COLUMN email VARCHAR(120) NOT NULL,
MODIFY COLUMN password VARCHAR(200) NOT NULL,
MODIFY COLUMN role VARCHAR(20) NOT NULL DEFAULT 'user';

-- ================================================================
-- STEP 3: UPDATE REMINDER TABLE STRUCTURE
-- ================================================================

-- Add new columns to reminder table
ALTER TABLE reminder 
ADD COLUMN IF NOT EXISTS created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
ADD COLUMN IF NOT EXISTS updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP;

-- Update column constraints
ALTER TABLE reminder 
MODIFY COLUMN user_id INT NOT NULL,
MODIFY COLUMN label VARCHAR(200) NOT NULL,
MODIFY COLUMN time VARCHAR(10) NOT NULL,
MODIFY COLUMN status BOOLEAN NOT NULL DEFAULT FALSE;

-- Add foreign key constraint if it doesn't exist
-- Note: This will fail if there are orphaned records
SET FOREIGN_KEY_CHECKS = 0;
ALTER TABLE reminder 
ADD CONSTRAINT IF NOT EXISTS fk_reminder_user 
FOREIGN KEY (user_id) REFERENCES user(id) ON DELETE CASCADE;
SET FOREIGN_KEY_CHECKS = 1;

-- ================================================================
-- STEP 4: UPDATE MOOD_LOG TABLE STRUCTURE
-- ================================================================

-- Check current mood_log structure and update
ALTER TABLE mood_log 
MODIFY COLUMN user_id INT NOT NULL,
MODIFY COLUMN mood VARCHAR(50) NOT NULL,
MODIFY COLUMN value INT NOT NULL,
ADD COLUMN IF NOT EXISTS created_at DATETIME DEFAULT CURRENT_TIMESTAMP;

-- Change date column from VARCHAR to DATE if needed
-- WARNING: This will convert existing date strings to DATE format
-- Make sure your existing dates are in YYYY-MM-DD format
ALTER TABLE mood_log 
MODIFY COLUMN date DATE NOT NULL;

-- Change activity column to TEXT for longer descriptions
ALTER TABLE mood_log 
MODIFY COLUMN activity TEXT;

-- Add index on date for faster queries
CREATE INDEX IF NOT EXISTS idx_mood_log_date ON mood_log(date);

-- Add foreign key constraint
SET FOREIGN_KEY_CHECKS = 0;
ALTER TABLE mood_log 
ADD CONSTRAINT IF NOT EXISTS fk_mood_log_user 
FOREIGN KEY (user_id) REFERENCES user(id) ON DELETE CASCADE;
SET FOREIGN_KEY_CHECKS = 1;

-- ================================================================
-- STEP 5: UPDATE CONVERSATION TABLE STRUCTURE
-- ================================================================

-- Update conversation table structure
ALTER TABLE conversation 
MODIFY COLUMN user_id INT NOT NULL,
MODIFY COLUMN sender VARCHAR(50) NOT NULL,
MODIFY COLUMN message TEXT NOT NULL;

-- Rename 'time' column to 'timestamp' and change to DATETIME
-- WARNING: This will drop the old 'time' column
ALTER TABLE conversation 
ADD COLUMN IF NOT EXISTS timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP;

-- If you have existing data in 'time' column, you might want to migrate it first
-- UPDATE conversation SET timestamp = STR_TO_DATE(CONCAT(CURDATE(), ' ', time), '%Y-%m-%d %H:%i %p') WHERE time IS NOT NULL;

-- Then drop the old time column (uncomment if you're sure)
-- ALTER TABLE conversation DROP COLUMN IF EXISTS time;

-- Add foreign key constraint
SET FOREIGN_KEY_CHECKS = 0;
ALTER TABLE conversation 
ADD CONSTRAINT IF NOT EXISTS fk_conversation_user 
FOREIGN KEY (user_id) REFERENCES user(id) ON DELETE CASCADE;
SET FOREIGN_KEY_CHECKS = 1;

-- ================================================================
-- STEP 6: VERIFY TABLE STRUCTURES
-- ================================================================

-- Check the final structure of all tables
DESCRIBE user;
DESCRIBE reminder;
DESCRIBE mood_log;
DESCRIBE conversation;

-- ================================================================
-- STEP 7: VERIFY FOREIGN KEY CONSTRAINTS
-- ================================================================

SELECT 
    TABLE_NAME,
    COLUMN_NAME,
    CONSTRAINT_NAME,
    REFERENCED_TABLE_NAME,
    REFERENCED_COLUMN_NAME
FROM 
    INFORMATION_SCHEMA.KEY_COLUMN_USAGE 
WHERE 
    REFERENCED_TABLE_SCHEMA = 'evana_db'
    AND REFERENCED_TABLE_NAME IS NOT NULL;

-- ================================================================
-- STEP 8: CHECK DATA INTEGRITY
-- ================================================================

-- Check for orphaned records (records without valid user_id)
SELECT 'Orphaned Reminders' as table_name, COUNT(*) as count
FROM reminder r 
LEFT JOIN user u ON r.user_id = u.id 
WHERE u.id IS NULL

UNION ALL

SELECT 'Orphaned Mood Logs' as table_name, COUNT(*) as count
FROM mood_log m 
LEFT JOIN user u ON m.user_id = u.id 
WHERE u.id IS NULL

UNION ALL

SELECT 'Orphaned Conversations' as table_name, COUNT(*) as count
FROM conversation c 
LEFT JOIN user u ON c.user_id = u.id 
WHERE u.id IS NULL;

-- ================================================================
-- STEP 9: SAMPLE DATA VERIFICATION QUERIES
-- ================================================================

-- Check user table
SELECT id, name, email, role, created_at FROM user LIMIT 5;

-- Check reminder table with user names
SELECT r.id, u.name as user_name, r.label, r.time, r.status, r.created_at 
FROM reminder r 
JOIN user u ON r.user_id = u.id 
LIMIT 5;

-- Check mood_log table with user names
SELECT m.id, u.name as user_name, m.date, m.mood, m.value, m.created_at 
FROM mood_log m 
JOIN user u ON m.user_id = u.id 
ORDER BY m.date DESC 
LIMIT 5;

-- Check conversation table with user names
SELECT c.id, u.name as user_name, c.sender, LEFT(c.message, 50) as message_preview, c.timestamp 
FROM conversation c 
JOIN user u ON c.user_id = u.id 
ORDER BY c.timestamp DESC 
LIMIT 5;

-- ================================================================
-- MIGRATION COMPLETE
-- ================================================================

SELECT 'Database migration completed successfully!' as status;