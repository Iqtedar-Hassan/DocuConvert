<?php
declare(strict_types=1);

final class Http
{
    public static function securityHeaders(): void
    {
        header("Content-Security-Policy: default-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'; object-src 'none'; connect-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'");
        header('X-Content-Type-Options: nosniff');
        header('Referrer-Policy: strict-origin-when-cross-origin');
        header('Permissions-Policy: camera=(), microphone=(), geolocation=()');
        header('X-Frame-Options: DENY');
    }

    public static function json(array $payload, int $status = 200): never
    {
        http_response_code($status);
        header('Content-Type: application/json; charset=utf-8');
        header('Cache-Control: no-store');
        echo json_encode($payload, JSON_UNESCAPED_SLASHES | JSON_INVALID_UTF8_SUBSTITUTE);
        exit;
    }

    public static function success(array $data, int $status = 200): never
    {
        self::json(['success' => true, 'data' => $data], $status);
    }

    public static function failure(string $message, int $status): never
    {
        self::json(['success' => false, 'message' => $message], $status);
    }

    public static function requireMethod(string $method): void
    {
        if (strtoupper($_SERVER['REQUEST_METHOD'] ?? '') !== strtoupper($method)) {
            header('Allow: ' . strtoupper($method));
            self::failure('Method not allowed.', 405);
        }
    }

    public static function jsonBody(): array
    {
        $raw = file_get_contents('php://input');
        $decoded = json_decode($raw === false ? '' : $raw, true);
        if (!is_array($decoded)) {
            self::failure('A valid JSON request body is required.', 400);
        }
        return $decoded;
    }

    public static function jobToken(): string
    {
        $token = $_SERVER['HTTP_X_JOB_TOKEN'] ?? '';
        if (!is_string($token) || strlen($token) < 32 || strlen($token) > 128) {
            self::failure('A valid access token is required.', 401);
        }
        return $token;
    }

    public static function authorizeToken(string $provided, string $storedHash): bool
    {
        return hash_equals($storedHash, hash('sha256', $provided));
    }
}
