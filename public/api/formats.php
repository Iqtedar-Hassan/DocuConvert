<?php
declare(strict_types=1);
require_once dirname(__DIR__, 2) . '/backend/src/bootstrap.php';

Http::requireMethod('GET');
$source = strtolower((string) ($_GET['source'] ?? ''));
try {
    $registry = ConversionCapabilities::registry();
    $available = ConversionCapabilities::availableRoutes();
    $availableByKey = [];
    foreach ($available as $route) {
        $availableByKey[$route['source'] . ':' . $route['target']] = $route;
    }
    $routes = [];
    foreach ($registry['routes'] as $route) {
        if ($route['source'] !== $source) {
            continue;
        }
        $capability = $availableByKey[$route['source'] . ':' . $route['target']] ?? null;
        if (is_array($capability) && ($capability['available'] ?? false) === true) {
            $routes[] = $route;
        }
    }
    Http::success(['source' => $source, 'routes' => $routes]);
} catch (Throwable $error) {
    error_log('DocuConvert format listing failed: ' . $error->getMessage());
    Http::failure('Supported conversion options could not be loaded.', 503);
}
