# WatchMesh Dashboard — Windows local launcher (zero dependency)
# Uses .NET HttpListener built into Windows. No Python / Node needed.

$ErrorActionPreference = 'Stop'

$ScriptDir = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Path }
$Root = Join-Path $ScriptDir 'static'
if (-not (Test-Path $Root)) { throw "static/ folder not found under $ScriptDir" }

# Pick first free port starting at 8080
$Port = 0
foreach ($p in 8080, 8090, 8081, 8091, 8000, 8001) {
    try {
        $l = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $p)
        $l.Start(); $l.Stop(); $Port = $p; break
    } catch {}
}
if ($Port -eq 0) { throw 'No free port found in 8080/8090/8081/8091/8000/8001' }

$Url = "http://localhost:$Port/"
$Listener = [System.Net.HttpListener]::new()
$Listener.Prefixes.Add($Url)
$Listener.Start()

Write-Host ''
Write-Host " WatchMesh Dashboard" -ForegroundColor Cyan
Write-Host " Serving  $Root" -ForegroundColor DarkGray
Write-Host " URL      $Url" -ForegroundColor Green
Write-Host " Press Ctrl+C to stop" -ForegroundColor DarkGray
Write-Host ''

Start-Process $Url | Out-Null

$Mime = @{
    '.html'='text/html; charset=utf-8'; '.htm'='text/html; charset=utf-8'
    '.js'='application/javascript; charset=utf-8'; '.mjs'='application/javascript; charset=utf-8'
    '.css'='text/css; charset=utf-8'; '.json'='application/json; charset=utf-8'
    '.svg'='image/svg+xml'; '.png'='image/png'; '.jpg'='image/jpeg'; '.jpeg'='image/jpeg'
    '.gif'='image/gif'; '.ico'='image/x-icon'; '.map'='application/json'
    '.woff'='font/woff'; '.woff2'='font/woff2'; '.ttf'='font/ttf'
    '.txt'='text/plain; charset=utf-8'
}

try {
    while ($Listener.IsListening) {
        $ctx = $Listener.GetContext()
        try {
            $rel = [System.Uri]::UnescapeDataString($ctx.Request.Url.AbsolutePath)
            if ($rel -eq '/' -or $rel -eq '') { $rel = '/index.html' }
            $safe = $rel -replace '\.\.', ''
            $file = Join-Path $Root ($safe.TrimStart('/').Replace('/', [IO.Path]::DirectorySeparatorChar))

            if (Test-Path $file -PathType Leaf) {
                $ext  = [IO.Path]::GetExtension($file).ToLower()
                $type = if ($Mime.ContainsKey($ext)) { $Mime[$ext] } else { 'application/octet-stream' }
                $bytes = [IO.File]::ReadAllBytes($file)
                $ctx.Response.ContentType = $type
                $ctx.Response.Headers['Cache-Control'] = 'no-store'
                $ctx.Response.ContentLength64 = $bytes.Length
                $ctx.Response.StatusCode = 200
                $ctx.Response.OutputStream.Write($bytes, 0, $bytes.Length)
            } else {
                $ctx.Response.StatusCode = 404
                $msg = [Text.Encoding]::UTF8.GetBytes("404 Not Found: $rel")
                $ctx.Response.OutputStream.Write($msg, 0, $msg.Length)
            }
        } catch {
            try { $ctx.Response.StatusCode = 500 } catch {}
        } finally {
            try { $ctx.Response.OutputStream.Close() } catch {}
        }
    }
} finally {
    $Listener.Stop(); $Listener.Close()
}
