<?php
/* Contact form handler for ecopergola.uk — sends enquiries by email. */
declare(strict_types=1);

$TO      = 'info@ecopergola.ae';
$CC      = 'info@ecosmartline.com';
$FROM    = 'website@ecopergola.uk';   // must be a mailbox/domain this server is allowed to send for
$SUBJECT = 'New website enquiry (ecopergola.uk)';

header('X-Robots-Tag: noindex');
$wantsJson = stripos($_SERVER['HTTP_ACCEPT'] ?? '', 'application/json') !== false;

function done(bool $ok, string $err = ''): void {
    global $wantsJson;
    if ($wantsJson) {
        header('Content-Type: application/json');
        http_response_code($ok ? 200 : 400);
        echo json_encode(['ok' => $ok, 'error' => $err]);
    } else {
        header('Location: ' . ($ok ? '/thank-you/' : '/contact/?error=1'), true, 303);
    }
    exit;
}

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') { header('Location: /contact/', true, 303); exit; }

function field(string $k, int $max): string {
    $v = trim((string)($_POST[$k] ?? ''));
    $v = str_replace(["\r", "\0"], '', $v);
    return mb_substr($v, 0, $max);
}

// spam traps: honeypot filled, or submitted in under 3 seconds
if (field('website', 200) !== '') done(true);
$ts = (int)field('ts', 20);
if ($ts > 0 && (microtime(true) * 1000 - $ts) < 3000) done(true);

$name     = str_replace("\n", ' ', field('name', 80));
$phone    = str_replace("\n", ' ', field('phone', 30));
$email    = str_replace("\n", '', field('email', 120));
$service  = str_replace("\n", ' ', field('service', 80));
$location = str_replace("\n", ' ', field('location', 80));
$message  = field('message', 2000);
$page     = str_replace("\n", '', field('page', 200));

if ($name === '' || strlen(preg_replace('/\D/', '', $phone)) < 7) done(false, 'missing');
if ($email !== '' && !filter_var($email, FILTER_VALIDATE_EMAIL)) $email = '';
if (preg_match_all('#https?://#i', $message) > 2) done(true); // link spam

// simple rate limit: 5 per IP per hour
$ip = $_SERVER['REMOTE_ADDR'] ?? '0';
$rl = sys_get_temp_dir() . '/ecp_rl_' . md5($ip);
$hits = array_filter(explode(',', (string)@file_get_contents($rl)), fn($t) => $t && (time() - (int)$t) < 3600);
if (count($hits) >= 5) done(false, 'rate');
$hits[] = time();
@file_put_contents($rl, implode(',', $hits));

$body  = "New enquiry from ecopergola.uk\n\n";
$body .= "Name:     $name\nPhone:    $phone\nEmail:    " . ($email ?: '-') . "\n";
$body .= "Service:  " . ($service ?: '-') . "\nLocation: " . ($location ?: '-') . "\n\n";
$body .= "Message:\n" . ($message ?: '-') . "\n\n";
$body .= "WhatsApp: https://wa.me/" . preg_replace('/\D/', '', $phone) . "\n";
$body .= "Page: $page\nIP: $ip\nTime: " . gmdate('Y-m-d H:i') . " UTC\n";

$headers  = "From: Eco Pergola Website <$FROM>\r\n";
if ($CC) $headers .= "Cc: $CC\r\n";
if ($email) $headers .= "Reply-To: " . str_replace(['<', '>'], '', $name) . " <$email>\r\n";
$headers .= "MIME-Version: 1.0\r\nContent-Type: text/plain; charset=UTF-8\r\nX-Mailer: ecopergola.uk\r\n";

$subject = '=?UTF-8?B?' . base64_encode($SUBJECT . ($service ? " - $service" : '')) . '?=';
$sent = @mail($TO, $subject, $body, $headers, '-f' . $FROM);

// keep a copy outside public_html in case mail delivery fails
$logDir = dirname(__DIR__) . '/enquiries';
if (!is_dir($logDir)) @mkdir($logDir, 0700, true);
@file_put_contents($logDir . '/' . gmdate('Y-m') . '.log', str_repeat('-', 40) . "\n" . $body, FILE_APPEND | LOCK_EX);

done($sent, $sent ? '' : 'mail');
