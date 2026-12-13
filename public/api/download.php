<?php
declare(strict_types=1);
require_once dirname(__DIR__, 2) . '/backend/src/bootstrap.php';

Http::requireMethod('GET');
$id = $_GET['job_id'] ?? '';
if (!is_string($id) || !preg_match('/^[a-f0-9]{32}$/', $id)) {
    Http::failure('The requested job is invalid.', 400);
}
$token = Http::jobToken();
$statement = $pdo->prepare('SELECT token_hash, status, result_path, output_name, output_mime, expires_at FROM jobs WHERE id = :id');
$statement->execute([':id' => $id]);
$job = $statement->fetch();
if (!$job || !Http::authorizeToken($token, (string) $job['token_hash']) || (int) $job['expires_at'] <= time()) {
    Http::failure('The download is unavailable or has expired.', 404);
}
if ($job['status'] !== 'completed' || !is_string($job['result_path'])) {
    Http::failure('The converted file is not ready.', 409);
}
$storageRoot = realpath(AppConfig::storageRoot());
$resultPath = realpath($job['result_path']);
if ($storageRoot === false || $resultPath === false
    || !str_starts_with($resultPath, $storageRoot . DIRECTORY_SEPARATOR)
    || !is_file($resultPath) || filesize($resultPath) <= 0) {
    Http::failure('The converted file is unavailable.', 404);
}
$filename = preg_replace('/[\r\n"\\\\]/', '_', (string) $job['output_name']) ?: 'converted-file';
header('Content-Type: ' . $job['output_mime']);
header('Content-Length: ' . filesize($resultPath));
header('Content-Disposition: attachment; filename="' . $filename . '"; filename*=UTF-8\'\'' . rawurlencode((string) $job['output_name']));
header('Cache-Control: no-store, private');
header('X-Content-Type-Options: nosniff');
readfile($resultPath);
