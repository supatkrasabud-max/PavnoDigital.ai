# สร้างสมุดระบายสี v2 จาก design\coloring-v2\book.html
#   .\scripts\build-coloring-v2.ps1            PDF A4 + US Letter + ตัวอย่างฟรี + รูปสินค้า
#   .\scripts\build-coloring-v2.ps1 -Shots 3,10  เฉพาะภาพหน้าที่เลือก (ไว้ตรวจงาน)
# ผลลัพธ์อยู่ที่ design\coloring-v2\out\
param([int[]]$Shots)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$dir = Join-Path $root 'design\coloring-v2'
$out = Join-Path $dir 'out'
New-Item -ItemType Directory -Force $out | Out-Null
$chrome = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
$enc = New-Object Text.UTF8Encoding $false

# 1) รวมภาพตัวการ์ตูน 24 ตัว (เส้น + สี) เป็น mascots.js
$m = [ordered]@{}
foreach ($f in Get-ChildItem (Join-Path $root 'design\mascots-lineart') -Filter *.svg) {
  $id = $f.BaseName
  $m[$id] = [ordered]@{ line = [IO.File]::ReadAllText($f.FullName); color = [IO.File]::ReadAllText((Join-Path $root "dist\assets\mascots\$id.svg")) }
}
[IO.File]::WriteAllText((Join-Path $dir 'mascots.js'), 'window.MASCOTS=' + ($m | ConvertTo-Json -Compress -Depth 4) + ';', $enc)

$base = 'file:///' + (Join-Path $dir 'book.html').Replace([string][char]92, '/').Replace(' ', '%20')
$log = Join-Path $env:TEMP 'pavno-coloring.log'
function Invoke-Chrome($argsList) { Start-Process -FilePath $chrome -ArgumentList $argsList -Wait -NoNewWindow -RedirectStandardError $log }
function Save-Shot($n, $name) {
  $png = Join-Path $env:TEMP 'pavno-coloring.png'  # Chrome แยกอาร์กิวเมนต์ที่มีช่องว่าง จึงเขียนลง TEMP ก่อน
  if (Test-Path $png) { Remove-Item $png }
  Invoke-Chrome @('--headless=new','--disable-gpu','--hide-scrollbars','--allow-file-access-from-files','--force-device-scale-factor=1','--window-size=580,820','--virtual-time-budget=10000',"--screenshot=$png","$base`?shot=$n")
  if (-not (Test-Path $png)) { throw "shot failed: $n" }
  Move-Item $png (Join-Path $out $name) -Force
}
function Save-Pdf($query, $name) {
  $pdf = Join-Path $env:TEMP 'pavno-coloring.pdf'
  if (Test-Path $pdf) { Remove-Item $pdf }
  Invoke-Chrome @('--headless=new','--disable-gpu','--allow-file-access-from-files','--no-pdf-header-footer','--virtual-time-budget=15000',"--print-to-pdf=$pdf","$base$query")
  if (-not (Test-Path $pdf)) { throw "pdf failed: $name" }
  Move-Item $pdf (Join-Path $out $name) -Force
}

if ($Shots) { foreach ($n in $Shots) { Save-Shot $n "check-p$n.png" }; Write-Output "ok shots: $($Shots -join ',')"; return }

Save-Pdf '' 'PAVNO-Coloring-24-A4.pdf'
Save-Pdf '?size=letter' 'PAVNO-Coloring-24-USLetter.pdf'
Save-Pdf '?sample=1' 'coloring-sample.pdf'
# รูปสินค้าบนเว็บ (580×820)
Save-Shot 1 'coloring-cover.png'; Save-Shot 3 'coloring-page.png'
Save-Shot 10 'coloring-g1.png'; Save-Shot 23 'coloring-g2.png'; Save-Shot 21 'coloring-g3.png'; Save-Shot 28 'coloring-g4.png'
Write-Output "ไฟล์อยู่ที่ $out"
