<?php
declare(strict_types=1);

require_once __DIR__ . '/Config.php';
require_once __DIR__ . '/Database.php';
require_once __DIR__ . '/Http.php';
require_once __DIR__ . '/UploadValidator.php';
require_once __DIR__ . '/ConversionCapabilities.php';
require_once __DIR__ . '/WorkerHealth.php';

Http::securityHeaders();

try {
    $pdo = Database::connect();
} catch (Throwable $error) {
    error_log('DocuConvert database initialization failed: ' . $error->getMessage());
    Http::failure('The application storage is unavailable. Check the server configuration.', 500);
}
