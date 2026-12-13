<?php
declare(strict_types=1);

final class WorkerHealth
{
    public static function isRunning(): bool
    {
        $heartbeat = AppConfig::storageRoot() . DIRECTORY_SEPARATOR . 'worker.heartbeat';
        if (is_link($heartbeat) || !is_file($heartbeat)) {
            return false;
        }
        $updatedAt = file_get_contents($heartbeat);
        return is_string($updatedAt) && ctype_digit(trim($updatedAt)) && time() - (int) trim($updatedAt) <= 20;
    }
}
