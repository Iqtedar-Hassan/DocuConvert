<?php
declare(strict_types=1);

final class UploadValidator
{
    private const MIME_BY_EXTENSION = [
        'pdf' => ['application/pdf'],
        'doc' => ['application/msword', 'application/x-ole-storage', 'application/CDFV2', 'application/octet-stream'],
        'docx' => ['application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'application/zip', 'application/octet-stream'],
        'ppt' => ['application/vnd.ms-powerpoint', 'application/x-ole-storage', 'application/CDFV2', 'application/octet-stream'],
        'pptx' => ['application/vnd.openxmlformats-officedocument.presentationml.presentation', 'application/zip', 'application/octet-stream'],
        'xls' => ['application/vnd.ms-excel', 'application/x-ole-storage', 'application/CDFV2', 'application/octet-stream'],
        'xlsx' => ['application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'application/zip', 'application/octet-stream'],
        'txt' => ['text/plain', 'application/octet-stream'],
        'jpg' => ['image/jpeg'],
        'jpeg' => ['image/jpeg'],
        'png' => ['image/png'],
    ];

    public static function validate(array $file): array
    {
        if (!isset($file['error'], $file['tmp_name'], $file['name'], $file['size']) || !is_string($file['tmp_name'])) {
            throw new InvalidArgumentException('Choose a file to upload.');
        }
        if ($file['error'] !== UPLOAD_ERR_OK || !is_uploaded_file($file['tmp_name'])) {
            throw new InvalidArgumentException(self::uploadError((int) $file['error']));
        }
        $size = (int) $file['size'];
        $actualSize = filesize($file['tmp_name']);
        if ($actualSize === false || $size !== $actualSize || $size <= 0 || $size > AppConfig::maxUploadBytes()) {
            throw new InvalidArgumentException('The file is empty or exceeds the configured upload limit.');
        }

        $originalName = self::safeOriginalName((string) $file['name']);
        $extension = strtolower(pathinfo($originalName, PATHINFO_EXTENSION));
        if (!isset(self::MIME_BY_EXTENSION[$extension])) {
            throw new InvalidArgumentException('This file extension is not supported.');
        }
        $finfo = new finfo(FILEINFO_MIME_TYPE);
        $mime = $finfo->file($file['tmp_name']);
        if (!is_string($mime) || !in_array($mime, self::MIME_BY_EXTENSION[$extension], true)) {
            throw new InvalidArgumentException('The file content does not match its extension.');
        }

        $bytes = file_get_contents($file['tmp_name'], false, null, 0, min($size, 8192));
        if ($bytes === false || !self::hasValidSignature($extension, $bytes)) {
            throw new InvalidArgumentException('The uploaded file signature is invalid.');
        }
        if (in_array($extension, ['docx', 'pptx', 'xlsx'], true)) {
            self::validateOfficeArchive($file['tmp_name'], $extension);
        }
        if ($extension === 'txt') {
            $text = file_get_contents($file['tmp_name']);
            if ($text === false || str_contains($text, "\0") || !preg_match('//u', $text)) {
                throw new InvalidArgumentException('Text files must contain valid UTF-8 text.');
            }
        }

        return [
            'name' => $originalName,
            'extension' => $extension === 'jpeg' ? 'jpg' : $extension,
            'mime' => $mime,
            'size' => $size,
        ];
    }

    private static function hasValidSignature(string $extension, string $bytes): bool
    {
        return match ($extension) {
            'pdf' => str_starts_with($bytes, '%PDF-'),
            'jpg', 'jpeg' => str_starts_with($bytes, "\xFF\xD8\xFF"),
            'png' => str_starts_with($bytes, "\x89PNG\r\n\x1A\n"),
            'doc', 'ppt', 'xls' => str_starts_with($bytes, "\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1"),
            'docx', 'pptx', 'xlsx' => str_starts_with($bytes, "PK\x03\x04") && class_exists(ZipArchive::class),
            'txt' => !str_contains($bytes, "\0"),
            default => false,
        };
    }

    private static function validateOfficeArchive(string $path, string $extension): void
    {
        if (!class_exists(ZipArchive::class)) {
            throw new RuntimeException('The PHP ZIP extension is required to validate Office documents.');
        }
        $required = match ($extension) {
            'docx' => 'word/document.xml',
            'pptx' => 'ppt/presentation.xml',
            'xlsx' => 'xl/workbook.xml',
        };
        $zip = new ZipArchive();
        if ($zip->open($path, ZipArchive::RDONLY) !== true) {
            throw new InvalidArgumentException('The Office document archive is invalid.');
        }
        try {
            if ($zip->numFiles > 5000 || $zip->locateName('[Content_Types].xml') === false || $zip->locateName($required) === false) {
                throw new InvalidArgumentException('The file is not a valid supported Office document.');
            }
            $uncompressedBytes = 0;
            for ($index = 0; $index < $zip->numFiles; $index++) {
                $stat = $zip->statIndex($index);
                $uncompressedBytes += (int) ($stat['size'] ?? 0);
                if ($uncompressedBytes > 100 * 1024 * 1024) {
                    throw new InvalidArgumentException('The Office document expands beyond the allowed archive size.');
                }
            }
        } finally {
            $zip->close();
        }
    }

    private static function safeOriginalName(string $name): string
    {
        $name = str_replace('\\', '/', $name);
        $name = basename($name);
        $name = preg_replace('/[\x00-\x1F\x7F]/u', '', $name) ?? '';
        if ($name === '' || strlen($name) > 240) {
            throw new InvalidArgumentException('The filename is invalid.');
        }
        return $name;
    }

    private static function uploadError(int $code): string
    {
        return match ($code) {
            UPLOAD_ERR_INI_SIZE, UPLOAD_ERR_FORM_SIZE => 'The uploaded file exceeds the server upload limit.',
            UPLOAD_ERR_PARTIAL => 'The upload was interrupted. Please try again.',
            UPLOAD_ERR_NO_FILE => 'Choose a file to upload.',
            UPLOAD_ERR_NO_TMP_DIR, UPLOAD_ERR_CANT_WRITE => 'The server could not store the uploaded file.',
            default => 'The upload failed. Please try again.',
        };
    }
}
