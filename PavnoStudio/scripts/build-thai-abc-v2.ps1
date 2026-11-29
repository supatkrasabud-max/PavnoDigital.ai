# สร้างสมุดฝึกเขียน ก-ฮ v2 จาก design\thai-abc-v2\book.html (ใช้ mascots.js ของ coloring-v2)
#   .\scripts\build-coloring-v2.ps1            PDF A4 + US Letter + ตัวอย่างฟรี + รูปสินค้า
#   .\scripts\build-coloring-v2.ps1 -Shots 3,10  เฉพาะภาพหน้าที่เลือก (ไว้ตรวจงาน)
# ผลลัพธ์อยู่ที่ design\coloring-v2\out\
param([int[]]$Shots)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$dir = Join-Path $root 'design\thai-abc-v2'
$out = Join-Path $dir 'out'
New-Item -ItemType Directory -Force $out | Out-Null
$chrome = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
$enc = New-Object Text.UTF8Encoding $false


$base = 'file:///' + (Join-Path $dir 'book.html').Replace([string][char]92, '/').Replace(' ', '%20')
$log = Join-Path $env:TEMP 'pavno-thaiabc.log'
function Invoke-Chrome($argsList) { Start-Process -FilePath $chrome -ArgumentList $argsList -Wait -NoNewWindow -RedirectStandardError $log }
function Save-Shot($n, $name) {
  $png = Join-Path $env:TEMP 'pavno-thaiabc.png'  # Chrome แยกอาร์กิวเมนต์ที่มีช่องว่าง จึงเขียนลง TEMP ก่อน
  if (Test-Path $png) { Remove-Item $png }
  Invoke-Chrome @('--headless=new','--disable-gpu','--hide-scrollbars','--allow-file-access-from-files','--force-device-scale-factor=1','--window-size=580,820','--virtual-time-budget=10000',"--screenshot=$png","$base`?shot=$n")
  if (-not (Test-Path $png)) { throw "shot failed: $n" }
  Move-Item $png (Join-Path $out $name) -Force
}
function Save-Pdf($query, $name) {
  $pdf = Join-Path $env:TEMP 'pavno-thaiabc.pdf'
  if (Test-Path $pdf) { Remove-Item $pdf }
  Invoke-Chrome @('--headless=new','--disable-gpu','--allow-file-access-from-files','--no-pdf-header-footer','--virtual-time-budget=15000',"--print-to-pdf=$pdf","$base$query")
  if (-not (Test-Path $pdf)) { throw "pdf failed: $name" }
  Move-Item $pdf (Join-Path $out $name) -Force
}

if ($Shots) { foreach ($n in $Shots) { Save-Shot $n "check-p$n.png" }; Write-Output "ok shots: $($Shots -join ',')"; return }

Save-Pdf '' 'PAVNO-Thai-ABC-A4.pdf'
Save-Pdf '?sample=1' 'thai-abc-sample.pdf'
# รูปสินค้าบนเว็บ (580×820)
Save-Shot 1 'thai-abc-cover.png'; Save-Shot 6 'thai-abc-page.png'
Save-Shot 4 'thai-abc-g1.png'; Save-Shot 14 'thai-abc-g2.png'; Save-Shot 51 'thai-abc-g3.png'
Write-Output "ไฟล์อยู่ที่ $out"
