<?php
declare(strict_types=1);
require_once dirname(__DIR__, 2) . '/backend/src/bootstrap.php';

Http::requireMethod('POST');
$body = Http::jsonBody();
$fileId = $body['file_id'] ?? '';
$fileToken = $body['file_token'] ?? '';
$target = strtolower((string) ($body['target'] ?? ''));
$settings = $body['settings'] ?? [];
if (!is_string($fileId) || !preg_match('/^[a-f0-9]{32}$/', $fileId)
    || !is_string($fileToken) || strlen($fileToken) !== 64
    || !is_array($settings)) {
    Http::failure('The conversion request is invalid.', 400);
}

$fileQuery = $pdo->prepare('SELECT * FROM files WHERE id = :id');
$fileQuery->execute([':id' => $fileId]);
$file = $fileQuery->fetch();
if (!$file || !Http::authorizeToken($fileToken, $file['token_hash']) || (int) $file['expires_at'] <= time()) {
    Http::failure('The uploaded file is unavailable or has expired.', 404);
}
if (!WorkerHealth::isRunning()) {
    Http::failure('The conversion worker is not running. Start the Python worker and retry.', 503);
}

try {
    $stage = 'conversion registry';
    $registry = ConversionCapabilities::registry();
    $route = null;
    foreach ($registry['routes'] as $candidate) {
        if ($candidate['source'] === $file['source_format'] && $candidate['target'] === $target) {
            $route = $candidate;
            break;
        }
    }
    if ($route === null) {
        Http::failure('This conversion combination is not supported.', 422);
    }
    $available = false;
    foreach (ConversionCapabilities::availableRoutes() as $candidate) {
        if ($candidate['source'] === $file['source_format'] && $candidate['target'] === $target) {
            $available = ($candidate['available'] ?? false) === true;
            break;
        }
    }
    if (!$available) {
        Http::failure('The required conversion tools are not installed on this server.', 422);
    }
    $allowedSettings = array_flip($route['settings'] ?? []);
    foreach ($settings as $key => $value) {
        if (!isset($allowedSettings[$key])) {
            Http::failure('A conversion setting is not supported for this format.', 400);
        }
    }
    if (isset($settings['dpi']) && (!is_int($settings['dpi']) || !in_array($settings['dpi'], [96, 144, 200], true))) {
        Http::failure('Choose a supported image resolution.', 400);
    }

    $id = bin2hex(random_bytes(16));
    $token = bin2hex(random_bytes(32));
    $now = time();
    $stage = 'job database insert';
    $statement = $pdo->prepare(
        "INSERT INTO jobs (id, token_hash, file_id, target_format, settings_json, status, stage, created_at, updated_at, expires_at)
         VALUES (:id, :token_hash, :file_id, :target_format, :settings_json, 'pending', 'Queued for conversion', :created_at, :updated_at, :expires_at)"
    );
    $statement->execute([
        ':id' => $id,
        ':token_hash' => hash('sha256', $token),
        ':file_id' => $fileId,
        ':target_format' => $target,
        ':settings_json' => json_encode($settings, JSON_THROW_ON_ERROR),
        ':created_at' => $now,
        ':updated_at' => $now,
        ':expires_at' => min((int) $file['expires_at'], $now + AppConfig::jobTtlSeconds()),
    ]);
    Http::success(['job_id' => $id, 'job_token' => $token, 'status' => 'pending'], 202);
} catch (Throwable $error) {
    error_log('DocuConvert job creation failed during ' . $stage . ': ' . $error->getMessage());
    Http::failure('The conversion job could not be created.', 500);
}
