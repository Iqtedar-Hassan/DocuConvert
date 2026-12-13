<?php
declare(strict_types=1);
require_once dirname(__DIR__, 2) . '/backend/src/bootstrap.php';

Http::requireMethod('GET');
$id = $_GET['job_id'] ?? '';
if (!is_string($id) || !preg_match('/^[a-f0-9]{32}$/', $id)) {
    Http::failure('The requested job is invalid.', 400);
}
$token = Http::jobToken();
$statement = $pdo->prepare('SELECT token_hash, status, stage, output_name, error_message, expires_at FROM jobs WHERE id = :id');
$statement->execute([':id' => $id]);
$job = $statement->fetch();
if (!$job || (int) $job['expires_at'] <= time() || !Http::authorizeToken($token, (string) $job['token_hash'])) {
    Http::failure('The conversion job is unavailable or has expired.', 404);
}
if ($job['status'] === 'completed') {
    Http::success(['job_id' => $id, 'status' => 'completed', 'stage' => $job['stage'], 'output_name' => $job['output_name'], 'message' => 'Your converted file is ready.']);
}
if ($job['status'] === 'failed' || $job['status'] === 'expired') {
    Http::success(['job_id' => $id, 'status' => $job['status'], 'stage' => $job['stage'], 'message' => $job['error_message']]);
}
if (in_array($job['status'], ['pending', 'processing'], true) && !WorkerHealth::isRunning()) {
    $message = 'The conversion worker stopped. Restart it and retry the conversion.';
    $failed = $pdo->prepare(
        "UPDATE jobs SET status='failed', stage='Conversion worker stopped', error_message=:message, updated_at=:updated_at
         WHERE id=:id AND status IN ('pending', 'processing')"
    );
    $failed->execute([':message' => $message, ':updated_at' => time(), ':id' => $id]);
    Http::success(['job_id' => $id, 'status' => 'failed', 'stage' => 'Conversion worker stopped', 'message' => $message]);
}
Http::success(['job_id' => $id, 'status' => $job['status'], 'stage' => $job['stage']]);
