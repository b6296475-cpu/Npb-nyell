# Membaca PLU dari Excel lalu memperbarui logika bawaan LINE 00 pada Program Fiks.
# Kompatibel dengan Windows PowerShell bawaan Windows (tanpa Python/Excel).
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

function Read-ZipEntryText($zip, [string]$name) {
    $entry = $zip.GetEntry($name)
    if ($null -eq $entry) { return $null }
    $reader = New-Object System.IO.StreamReader($entry.Open())
    try { return $reader.ReadToEnd() } finally { $reader.Dispose() }
}
function Get-CellColumnIndex([string]$cellRef) {
    $letters = ([regex]::Match($cellRef, '^[A-Z]+')).Value
    $n = 0
    foreach ($ch in $letters.ToCharArray()) { $n = $n * 26 + ([int][char]$ch - [int][char]'A' + 1) }
    return $n - 1
}
function Get-CellText($cell, $shared, $ns) {
    $type = $cell.GetAttribute('t')
    if ($type -eq 'inlineStr') {
        $nodes = $cell.SelectNodes('.//x:t', $ns)
        return (($nodes | ForEach-Object { $_.InnerText }) -join '')
    }
    $v = $cell.SelectSingleNode('x:v', $ns)
    if ($null -eq $v) { return '' }
    if ($type -eq 's') {
        $idx = 0
        if ([int]::TryParse($v.InnerText, [ref]$idx) -and $idx -ge 0 -and $idx -lt $shared.Count) { return [string]$shared[$idx] }
        return ''
    }
    return [string]$v.InnerText
}

$excelDialog = New-Object System.Windows.Forms.OpenFileDialog
$excelDialog.Title = 'Pilih Excel daftar PLU untuk filter LINE 00'
$excelDialog.Filter = 'Excel Workbook (*.xlsx)|*.xlsx'
$excelDialog.Multiselect = $false
if ($excelDialog.ShowDialog() -ne [System.Windows.Forms.DialogResult]::OK) {
    Write-Host 'Proses dibatalkan.' -ForegroundColor Yellow
    exit 0
}
$excelPath = $excelDialog.FileName

$folderDialog = New-Object System.Windows.Forms.FolderBrowserDialog
$folderDialog.Description = 'Pilih folder utama Program Fiks yang berisi folder app'
$folderDialog.ShowNewFolderButton = $false
if ($folderDialog.ShowDialog() -ne [System.Windows.Forms.DialogResult]::OK) {
    Write-Host 'Pemilihan folder Program Fiks dibatalkan.' -ForegroundColor Yellow
    exit 0
}
$programRoot = $folderDialog.SelectedPath
$htmlPath = Join-Path $programRoot 'app\index.html'
if (!(Test-Path -LiteralPath $htmlPath)) {
    # Mengakomodasi jika yang dipilih adalah folder induk yang berisi "program fiks\app\index.html".
    $candidate = Join-Path $programRoot 'program fiks\app\index.html'
    if (Test-Path -LiteralPath $candidate) { $htmlPath = $candidate }
}
if (!(Test-Path -LiteralPath $htmlPath)) {
    [System.Windows.Forms.MessageBox]::Show('File app\index.html tidak ditemukan. Pilih folder utama Program Fiks yang sudah diekstrak.', 'Folder Program Fiks salah', 'OK', 'Error') | Out-Null
    exit 1
}

$excelZip = $null
try {
    # Baca workbook XLSX secara langsung sebagai ZIP/XML.
    $excelZip = [System.IO.Compression.ZipFile]::OpenRead($excelPath)
    $wbText = Read-ZipEntryText $excelZip 'xl/workbook.xml'
    $relText = Read-ZipEntryText $excelZip 'xl/_rels/workbook.xml.rels'
    if (!$wbText -or !$relText) { throw 'Struktur workbook Excel tidak valid.' }
    [xml]$wb = $wbText
    [xml]$rels = $relText
    $wbNs = New-Object System.Xml.XmlNamespaceManager($wb.NameTable)
    $wbNs.AddNamespace('x', 'http://schemas.openxmlformats.org/spreadsheetml/2006/main')
    $relNs = New-Object System.Xml.XmlNamespaceManager($rels.NameTable)
    $relNs.AddNamespace('p', 'http://schemas.openxmlformats.org/package/2006/relationships')
    $sheet = $wb.SelectSingleNode('//x:sheets/x:sheet[1]', $wbNs)
    if ($null -eq $sheet) { throw 'Sheet pertama tidak ditemukan.' }
    $rid = $sheet.GetAttribute('id', 'http://schemas.openxmlformats.org/officeDocument/2006/relationships')
    $rel = $rels.SelectSingleNode("//p:Relationship[@Id='$rid']", $relNs)
    if ($null -eq $rel) { throw 'Referensi sheet pertama tidak ditemukan.' }
    $target = $rel.GetAttribute('Target').Replace('\','/')
    if ($target.StartsWith('/')) { $sheetEntry = $target.TrimStart('/') }
    elseif ($target.StartsWith('xl/')) { $sheetEntry = $target }
    else { $sheetEntry = 'xl/' + $target.TrimStart('./') }
    $sheetText = Read-ZipEntryText $excelZip $sheetEntry
    if (!$sheetText) { throw "Data sheet pertama tidak ditemukan: $sheetEntry" }

    $shared = New-Object System.Collections.Generic.List[string]
    $ssText = Read-ZipEntryText $excelZip 'xl/sharedStrings.xml'
    if ($ssText) {
        [xml]$ss = $ssText
        $ssNs = New-Object System.Xml.XmlNamespaceManager($ss.NameTable)
        $ssNs.AddNamespace('x', 'http://schemas.openxmlformats.org/spreadsheetml/2006/main')
        foreach ($si in $ss.SelectNodes('//x:si', $ssNs)) {
            $parts = $si.SelectNodes('.//x:t', $ssNs)
            $shared.Add((($parts | ForEach-Object { $_.InnerText }) -join ''))
        }
    }

    [xml]$ws = $sheetText
    $ns = New-Object System.Xml.XmlNamespaceManager($ws.NameTable)
    $ns.AddNamespace('x', 'http://schemas.openxmlformats.org/spreadsheetml/2006/main')
    $rows = $ws.SelectNodes('//x:sheetData/x:row', $ns)
    if ($rows.Count -lt 2) { throw 'Sheet pertama tidak berisi daftar PLU.' }
    $headers = @{}
    foreach ($cell in $rows[0].SelectNodes('x:c', $ns)) {
        $col = Get-CellColumnIndex $cell.GetAttribute('r')
        $headers[$col] = (Get-CellText $cell $shared $ns).Trim().ToUpperInvariant()
    }
    $pluCol = $null
    foreach ($key in $headers.Keys) { if ($headers[$key] -in @('PLU','PRDCD','KODE')) { $pluCol = [int]$key; break } }
    if ($null -eq $pluCol) { throw 'Kolom PLU tidak ditemukan pada header sheet pertama.' }

    $seen = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
    $pluList = New-Object System.Collections.Generic.List[string]
    for ($ri = 1; $ri -lt $rows.Count; $ri++) {
        foreach ($cell in $rows[$ri].SelectNodes('x:c', $ns)) {
            if ((Get-CellColumnIndex $cell.GetAttribute('r')) -eq $pluCol) {
                $plu = ([string](Get-CellText $cell $shared $ns)).Trim()
                if ($plu -match '^\d+\.0+$') { $plu = $plu.Split('.')[0] }
                if ($plu -match '^\d+$' -and $seen.Add($plu)) { $pluList.Add($plu) }
                break
            }
        }
    }
    if ($pluList.Count -eq 0) { throw 'Tidak ada PLU angka yang valid pada sheet pertama.' }

    # Temukan blok daftar bawaan yang memang digunakan oleh proses filter LINE 00.
    $html = [System.IO.File]::ReadAllText($htmlPath)
    $pattern = '(?s)/\* Filter bawaan dari BUAH\.xlsx:.*?env\.log\("\s*✓ " \+ api\.num\(buahExcelPlu\.length\) \+ " PLU dari BUAH\.xlsx dimuat sebagai filter bawaan"\);'
    $matches = [regex]::Matches($html, $pattern)
    if ($matches.Count -ne 1) {
        throw 'Blok filter bawaan tidak ditemukan atau jumlahnya tidak tepat satu. Pastikan memakai Program Fiks versi LINE 00 FILTER BUAH yang sudah disiapkan.'
    }

    $quoted = @($pluList | ForEach-Object { '"' + $_ + '"' }) -join ', '
    $newBlock = @"
/* Filter bawaan dari Excel: daftar PLU pada sheet pertama.
   Daftar ini otomatis mengecualikan PLU dari hasil LINE 00 saja. */
  var buahExcelPlu = [$quoted];
  for (i = 0; i < buahExcelPlu.length; i++) {
    var buahKey = api.normPlu(buahExcelPlu[i]);
    if (buahKey) plulineDict[buahKey] = buahExcelPlu[i];
  }
  env.log("   ✓ " + api.num(buahExcelPlu.length) + " PLU dari Excel dimuat sebagai filter bawaan");
"@
    $updatedHtml = [regex]::Replace($html, $pattern, [System.Text.RegularExpressions.MatchEvaluator]{ param($m) $newBlock.TrimEnd() }, 1)

    # Simpan cadangan sebelum menimpa index.html.
    $backupPath = $htmlPath + '.backup-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
    Copy-Item -LiteralPath $htmlPath -Destination $backupPath -ErrorAction Stop
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($htmlPath, $updatedHtml, $utf8)

    Write-Host ''
    Write-Host 'UPDATE LOGIKA PROGRAM FIKS BERHASIL' -ForegroundColor Green
    Write-Host ('Excel sumber       : ' + $excelPath)
    Write-Host ('Program diperbarui : ' + $htmlPath)
    Write-Host ('Jumlah PLU unik    : ' + $pluList.Count)
    Write-Host ('Cadangan lama      : ' + $backupPath)
    Write-Host ''
    Write-Host 'Daftar PLU sekarang sudah tertanam di logika filter LINE 00. Jalankan ulang / refresh Program Fiks agar perubahan digunakan.' -ForegroundColor Cyan
    [System.Windows.Forms.MessageBox]::Show("Berhasil! $($pluList.Count) PLU sudah otomatis dimasukkan ke logika filter LINE 00 Program Fiks.`n`nBackup index.html dibuat sebelum perubahan.", 'Update berhasil', 'OK', 'Information') | Out-Null
}
catch {
    Write-Host ('ERROR: ' + $_.Exception.Message) -ForegroundColor Red
    [System.Windows.Forms.MessageBox]::Show($_.Exception.Message, 'Update gagal', 'OK', 'Error') | Out-Null
    exit 1
}
finally {
    if ($excelZip) { $excelZip.Dispose() }
}
