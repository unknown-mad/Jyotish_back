-- Run if users table already exists (add password_hash column)
ALTER TABLE users ADD COLUMN IF NOT EXISTS password_hash VARCHAR(255);
