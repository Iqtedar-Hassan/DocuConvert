<?php
declare(strict_types=1);

final class AppConfig
{
    public static function projectRoot(): string
    {
        return dirname(__DIR__, 2);
    }

    public static function storageRoot(): string
    {
        $configured = self::environment('DOCUCONVERT_STORAGE_DIR');
        if ($configured === null && PHP_OS_FAMILY === 'Windows') {
            $drive = getenv('SystemDrive') ?: 'C:';
            $configured = rtrim($drive, '\\/') . '\\xampp\\private\\DocuConvert';
        }
        $directory = self::ensureDirectory($configured !== null && $configured !== ''
            ? $configured
            : sys_get_temp_dir() . DIRECTORY_SEPARATOR . 'DocuConvert-private');
        $resolved = realpath($directory);
        if ($resolved === false) {
            throw new RuntimeException('Private application storage could not be resolved.');
        }
        self::assertOutsidePublicRoot($resolved);
        return $resolved;
    }

    public static function databasePath(): string
    {
        $configured = self::environment('DOCUCONVERT_DATABASE_PATH');
        $path = $configured !== null && $configured !== ''
            ? $configured
            : self::storageRoot() . DIRECTORY_SEPARATOR . 'jobs.sqlite';
        self::ensureDirectory(dirname($path));
        $directory = realpath(dirname($path));
        if ($directory === false) {
            throw new RuntimeException('The private database directory could not be resolved.');
        }
        self::assertOutsidePublicRoot($directory . DIRECTORY_SEPARATOR . basename($path));
        return $path;
    }

    public static function pythonExecutable(): string
    {
        $configured = self::environment('DOCUCONVERT_PYTHON');
        if ($configured !== null) {
            return $configured;
        }
        $virtualEnv = self::projectRoot() . DIRECTORY_SEPARATOR . '.venv' . DIRECTORY_SEPARATOR . 'Scripts' . DIRECTORY_SEPARATOR . 'python.exe';
        return is_file($virtualEnv) ? $virtualEnv : (PHP_OS_FAMILY === 'Windows' ? 'python' : 'python3');
    }

    public static function maxUploadBytes(): int
    {
        $value = self::environment('DOCUCONVERT_MAX_UPLOAD_BYTES');
        return $value !== null && ctype_digit($value) ? max(1, (int) $value) : 20 * 1024 * 1024;
    }

    public static function jobTtlSeconds(): int
    {
        $value = self::environment('DOCUCONVERT_JOB_TTL_SECONDS');
        return $value !== null && ctype_digit($value) ? max(300, (int) $value) : 7200;
    }

    public static function environment(string $name): ?string
    {
        $value = getenv($name);
        if ($value === false || $value === '') {
            $value = $_SERVER[$name] ?? null;
        }
        return is_string($value) && $value !== '' ? $value : null;
    }

    private static function ensureDirectory(string $path): string
    {
        if (!is_dir($path) && !mkdir($path, 0700, true) && !is_dir($path)) {
            throw new RuntimeException('Unable to create private application storage.');
        }
        return $path;
    }

    private static function assertOutsidePublicRoot(string $path): void
    {
        $publicRoot = realpath(self::projectRoot() . DIRECTORY_SEPARATOR . 'public');
        if ($publicRoot === false) {
            throw new RuntimeException('The application public root could not be resolved.');
        }
        $publicPrefix = rtrim($publicRoot, '\\/') . DIRECTORY_SEPARATOR;
        if (strcasecmp($path, rtrim($publicRoot, '\\/')) === 0
            || strncasecmp($path, $publicPrefix, strlen($publicPrefix)) === 0) {
            throw new RuntimeException('Private storage and database paths must be outside the public web root.');
        }
    }
}
