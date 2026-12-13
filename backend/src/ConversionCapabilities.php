<?php
declare(strict_types=1);

final class ConversionCapabilities
{
    public static function availableRoutes(): array
    {
        $script = AppConfig::projectRoot() . DIRECTORY_SEPARATOR . 'converter' . DIRECTORY_SEPARATOR . 'main.py';
        $command = [AppConfig::pythonExecutable(), '-u', $script, '--capabilities'];
        $pipes = [];
        $environment = getenv();
        foreach (['DOCUCONVERT_STORAGE_DIR', 'DOCUCONVERT_DATABASE_PATH', 'DOCUCONVERT_LIBREOFFICE_PATH'] as $name) {
            $value = AppConfig::environment($name);
            if ($value !== null) {
                $environment[$name] = $value;
            }
        }
        $process = proc_open($command, [0 => ['pipe', 'r'], 1 => ['pipe', 'w'], 2 => ['pipe', 'w']], $pipes, AppConfig::projectRoot(), $environment, ['bypass_shell' => true]);
        if (!is_resource($process)) {
            throw new RuntimeException('The Python conversion engine could not be started.');
        }
        fclose($pipes[0]);
        stream_set_timeout($pipes[1], 10);
        stream_set_timeout($pipes[2], 10);
        $stdout = stream_get_contents($pipes[1]);
        $stderr = stream_get_contents($pipes[2]);
        $stdoutTimedOut = stream_get_meta_data($pipes[1])['timed_out'] ?? false;
        $stderrTimedOut = stream_get_meta_data($pipes[2])['timed_out'] ?? false;
        fclose($pipes[1]);
        fclose($pipes[2]);
        if ($stdoutTimedOut || $stderrTimedOut) {
            proc_terminate($process);
            proc_close($process);
            throw new RuntimeException('The Python conversion engine timed out.');
        }
        $exitCode = proc_close($process);
        $payload = json_decode(is_string($stdout) ? $stdout : '', true);
        if ($exitCode !== 0 || !is_array($payload) || !isset($payload['routes']) || !is_array($payload['routes'])) {
            error_log('DocuConvert capability check failed with exit code ' . $exitCode . ': ' . trim($stderr));
            throw new RuntimeException('Conversion capabilities are temporarily unavailable.');
        }
        return $payload['routes'];
    }

    public static function registry(): array
    {
        $path = AppConfig::projectRoot() . DIRECTORY_SEPARATOR . 'config' . DIRECTORY_SEPARATOR . 'conversion_matrix.json';
        $registry = json_decode((string) file_get_contents($path), true);
        if (!is_array($registry) || !isset($registry['routes'], $registry['formats'])) {
            throw new RuntimeException('The conversion registry is invalid.');
        }
        return $registry;
    }
}
