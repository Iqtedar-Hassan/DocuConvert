<?php
declare(strict_types=1);
require_once dirname(__DIR__, 2) . '/backend/src/bootstrap.php';

Http::requireMethod('POST');
try {
    if (!isset($_FILES['file']) || !is_array($_FILES['file'])) {
        throw new InvalidArgumentException('Choose a file to upload.');
    }
    $details = UploadValidator::validate($_FILES['file']);
    $storage = AppConfig::storageRoot() . DIRECTORY_SEPARATOR . 'uploads';
    if (!is_dir($storage) && !mkdir($storage, 0700, true) && !is_dir($storage)) {
        throw new RuntimeException('Private upload storage could not be created.');
    }
    $id = bin2hex(random_bytes(16));
    $token = bin2hex(random_bytes(32));
    $destination = $storage . DIRECTORY_SEPARATOR . $id . '.' . $details['extension'];
    if (!move_uploaded_file($_FILES['file']['tmp_name'], $destination)) {
        throw new RuntimeException('The uploaded file could not be stored.');
    }
    chmod($destination, 0600);
    $now = time();
    $statement = $pdo->prepare(
        'INSERT INTO files (id, token_hash, original_name, source_format, mime_type, size_bytes, storage_path, created_at, expires_at)
         VALUES (:id, :token_hash, :original_name, :source_format, :mime_type, :size_bytes, :storage_path, :created_at, :expires_at)'
    );
    try {
        $statement->execute([
            ':id' => $id,
            ':token_hash' => hash('sha256', $token),
            ':original_name' => $details['name'],
            ':source_format' => $details['extension'],
            ':mime_type' => $details['mime'],
            ':size_bytes' => $details['size'],
            ':storage_path' => $destination,
            ':created_at' => $now,
            ':expires_at' => $now + AppConfig::jobTtlSeconds(),
        ]);
    } catch (Throwable $error) {
        @unlink($destination);
        throw $error;
    }
    Http::success([
        'file_id' => $id,
        'file_token' => $token,
        'filename' => $details['name'],
        'format' => $details['extension'],
        'mime_type' => $details['mime'],
        'size' => $details['size'],
    ], 201);
} catch (InvalidArgumentException $error) {
    Http::failure($error->getMessage(), 400);
} catch (Throwable $error) {
    error_log('DocuConvert upload failed: ' . $error->getMessage());
    Http::failure('The file could not be uploaded. Check server storage and PHP upload limits.', 500);
}
