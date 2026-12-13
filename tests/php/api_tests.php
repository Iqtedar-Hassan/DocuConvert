<?php
declare(strict_types=1);

require_once dirname(__DIR__, 2) . '/backend/src/Config.php';
require_once dirname(__DIR__, 2) . '/backend/src/Database.php';
require_once dirname(__DIR__, 2) . '/backend/src/Http.php';
require_once dirname(__DIR__, 2) . '/backend/src/ConversionCapabilities.php';

$storage = sys_get_temp_dir() . DIRECTORY_SEPARATOR . 'DocuConvert-test-' . bin2hex(random_bytes(6));
putenv('DOCUCONVERT_STORAGE_DIR=' . $storage);
$pdo = Database::connect();

$token = bin2hex(random_bytes(32));
if (!Http::authorizeToken($token, hash('sha256', $token))) {
    throw new RuntimeException('Valid job token was rejected.');
}
if (Http::authorizeToken(str_repeat('a', 64), hash('sha256', $token))) {
    throw new RuntimeException('Invalid job token was accepted.');
}
$registry = ConversionCapabilities::registry();
$keys = array_map(static fn (array $route): string => $route['source'] . ':' . $route['target'], $registry['routes']);
if (!in_array('pdf:png', $keys, true) || !in_array('txt:docx', $keys, true)) {
    throw new RuntimeException('Expected implemented routes are missing from the registry.');
}
echo "PHP API foundation tests passed.\n";

unset($pdo);
foreach (glob($storage . DIRECTORY_SEPARATOR . '*') ?: [] as $path) {
    if (is_file($path)) {
        unlink($path);
    }
}
if (is_dir($storage)) {
    rmdir($storage);
}
