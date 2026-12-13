<?php
declare(strict_types=1);

final class Database
{
    public static function connect(): PDO
    {
        $pdo = new PDO('sqlite:' . AppConfig::databasePath(), null, null, [
            PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
            PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
            PDO::ATTR_EMULATE_PREPARES => false,
            PDO::ATTR_TIMEOUT => 5,
        ]);
        $pdo->exec('PRAGMA foreign_keys = ON');
        $pdo->exec('PRAGMA busy_timeout = 5000');
        $journalMode = strtolower((string) $pdo->query('PRAGMA journal_mode')->fetchColumn());
        if ($journalMode !== 'wal') {
            $pdo->exec('PRAGMA journal_mode = WAL');
        }
        $pdo->exec('PRAGMA busy_timeout = 5000');
        $schemaVersion = (int) $pdo->query('PRAGMA user_version')->fetchColumn();
        if ($schemaVersion < 1) {
            self::initialize($pdo);
        }
        return $pdo;
    }

    private static function initialize(PDO $pdo): void
    {
        $pdo->exec('BEGIN IMMEDIATE');
        try {
            $schemaVersion = (int) $pdo->query('PRAGMA user_version')->fetchColumn();
            if ($schemaVersion >= 1) {
                $pdo->exec('COMMIT');
                return;
            }
            $pdo->exec(<<<'SQL'
            CREATE TABLE IF NOT EXISTS files (
                id TEXT PRIMARY KEY,
                token_hash TEXT NOT NULL,
                original_name TEXT NOT NULL,
                source_format TEXT NOT NULL,
                mime_type TEXT NOT NULL,
                size_bytes INTEGER NOT NULL,
                storage_path TEXT NOT NULL,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                token_hash TEXT NOT NULL,
                file_id TEXT NOT NULL REFERENCES files(id) ON DELETE CASCADE,
                target_format TEXT NOT NULL,
                settings_json TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('pending', 'processing', 'completed', 'failed', 'expired')),
                stage TEXT NOT NULL,
                result_path TEXT,
                output_name TEXT,
                output_mime TEXT,
                error_message TEXT,
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS jobs_queue ON jobs(status, created_at);
            CREATE INDEX IF NOT EXISTS files_expiry ON files(expires_at);
            CREATE INDEX IF NOT EXISTS jobs_expiry ON jobs(expires_at);
            SQL);
            $pdo->exec('PRAGMA user_version = 1');
            $pdo->exec('COMMIT');
        } catch (Throwable $error) {
            $pdo->exec('ROLLBACK');
            throw $error;
        }
    }
}
