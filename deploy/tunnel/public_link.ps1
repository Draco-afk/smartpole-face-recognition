# Public https link to the laptop's Smart Pole (Cloudflare quick tunnel: free, no account).
# Run through run_public_link.bat. Closing this window closes the link.
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$local = "http://localhost:8000"

function Test-Server {
    try { Invoke-WebRequest "$local/api/public-config" -UseBasicParsing -TimeoutSec 3 | Out-Null; return $true } catch { return $false }
}

# 1. cloudflared (installed with: winget install Cloudflare.cloudflared)
$cf = (Get-Command cloudflared -ErrorAction SilentlyContinue).Source
if (-not $cf) { $cf = Join-Path ${env:ProgramFiles(x86)} "cloudflared\cloudflared.exe" }
if (-not (Test-Path $cf)) {
    Write-Host "ไม่พบโปรแกรม cloudflared ติดตั้งก่อนด้วยคำสั่ง:  winget install Cloudflare.cloudflared" -ForegroundColor Red
    exit 1
}

# 2. the Smart Pole server (opens start.bat in its own window if it is not running)
if (-not (Test-Server)) {
    Write-Host "เปิดเซิร์ฟเวอร์ Smart Pole (start.bat) ..."
    Start-Process -FilePath (Join-Path $root "start.bat") -WorkingDirectory $root
    $up = $false
    for ($i = 0; $i -lt 60 -and -not $up; $i++) { Start-Sleep -Seconds 1; $up = Test-Server }
    if (-not $up) { Write-Host "เซิร์ฟเวอร์ยังไม่ขึ้นใน 60 วินาที ดูข้อความในหน้าต่าง start.bat" -ForegroundColor Red; exit 1 }
}

# 3. the tunnel; its log goes to a file so this window only shows the link
$log = Join-Path $env:TEMP "smartpole-tunnel.log"
$url = $null
# Cloudflare limits how often free links are made (answer 429): wait and ask again, up to 4 times
for ($try = 1; $try -le 4 -and -not $url; $try++) {
    Remove-Item $log, "$log.out" -ErrorAction SilentlyContinue
    $p = Start-Process $cf -ArgumentList "tunnel", "--no-autoupdate", "--url", $local `
        -NoNewWindow -PassThru -RedirectStandardError $log -RedirectStandardOutput "$log.out"
    Write-Host "กำลังขอลิงก์จาก Cloudflare (ครั้งที่ $try) ..."
    for ($i = 0; $i -lt 45 -and -not $url -and -not $p.HasExited; $i++) {
        Start-Sleep -Seconds 1
        if (Test-Path $log) {
            $m = Select-String -Path $log -Pattern "https://[a-z0-9-]+\.trycloudflare\.com" | Select-Object -First 1
            if ($m) { $url = $m.Matches[0].Value }
        }
    }
    if (-not $url) {
        if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
        $why = if (Test-Path $log) { (Get-Content $log -Tail 1) } else { "ไม่มีบันทึก" }
        Write-Host "  ยังไม่ได้: $why" -ForegroundColor DarkYellow
        if ($try -lt 4) { Start-Sleep -Seconds (20 * $try) }
    }
}
if (-not $url) {
    Write-Host "ขอลิงก์ไม่สำเร็จ ลองใหม่อีกครั้งในอีกไม่กี่นาที (บันทึกอยู่ที่ $log)" -ForegroundColor Red
    exit 1
}

Set-Clipboard -Value "$url/m"
Write-Host ""
Write-Host "  ======================================================" -ForegroundColor Yellow
Write-Host "   ลิงก์สาธารณะพร้อมแล้ว (คัดลอกลิงก์มือถือไว้แล้ว วางใน LINE ได้เลย)" -ForegroundColor Yellow
Write-Host ""
Write-Host "   มือถือ รปภ./ผู้บริหาร:  $url/m" -ForegroundColor Green
Write-Host "   เว็บเต็ม:              $url" -ForegroundColor Green
Write-Host ""
Write-Host "   ผ่านลิงก์นี้: ไม่มีบัญชีผู้ดูแลระบบ ไม่มีภาพจากกล้อง"
Write-Host "   ปิดหน้าต่างนี้ = ปิดลิงก์ (เปิดใหม่จะได้ลิงก์ใหม่)"
Write-Host "  ======================================================" -ForegroundColor Yellow
Write-Host ""

Wait-Process -Id $p.Id
Write-Host "ลิงก์ปิดแล้ว (cloudflared หยุดทำงาน)" -ForegroundColor Red
