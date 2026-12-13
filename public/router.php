<?php
declare(strict_types=1);

$requestPath = parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH) ?: '/';
if (str_starts_with($requestPath, '/assets/')) {
    $assetRoot = realpath(dirname(__DIR__) . '/frontend/assets');
    $assetPath = realpath($assetRoot . DIRECTORY_SEPARATOR . str_replace('/', DIRECTORY_SEPARATOR, substr($requestPath, 8)));
    if ($assetRoot !== false && $assetPath !== false && str_starts_with($assetPath, $assetRoot . DIRECTORY_SEPARATOR) && is_file($assetPath)) {
        $mime = match (strtolower(pathinfo($assetPath, PATHINFO_EXTENSION))) {
            'css' => 'text/css; charset=utf-8',
            'js' => 'application/javascript; charset=utf-8',
            'png' => 'image/png',
            'jpg', 'jpeg' => 'image/jpeg',
            'svg' => 'image/svg+xml',
            'webp' => 'image/webp',
            default => 'application/octet-stream',
        };
        header('Content-Type: ' . $mime);
        header('X-Content-Type-Options: nosniff');
        readfile($assetPath);
        return true;
    }
    http_response_code(404);
    return true;
}
if ($requestPath === '/') {
    require __DIR__ . '/index.php';
    return true;
}
return false;
