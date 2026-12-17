param(
    [int]$From = 1,
    [int]$To = 55,
    [switch]$Reset,
    [switch]$Summary
)

$ErrorActionPreference = 'Stop'
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$dataPath = Join-Path $dir 'questions.jsonl'
$outPath = Join-Path $dir 'results.jsonl'
$apiUrl = 'http://localhost:8000/ask'
$utf8 = New-Object System.Text.UTF8Encoding($false)

function Normalize([string]$value) {
    $lower = $value.ToLower()
    return $lower.Replace([char]0x0451, [char]0x0435)
}

function Get-Percentile($sorted, [double]$share) {
    if ($sorted.Count -eq 0) { return 0 }
    $idx = [int][math]::Ceiling($share * $sorted.Count) - 1
    if ($idx -lt 0) { $idx = 0 }
    return $sorted[$idx]
}

function Invoke-Ask([string]$question) {
    $json = @{ question = $question } | ConvertTo-Json -Compress
    $body = [System.Text.Encoding]::UTF8.GetBytes($json)
    for ($attempt = 1; $attempt -le 2; $attempt++) {
        try {
            $response = Invoke-WebRequest -Method Post -Uri $apiUrl -ContentType 'application/json; charset=utf-8' -Body $body -UseBasicParsing -TimeoutSec 300
            $raw = [System.Text.Encoding]::UTF8.GetString($response.RawContentStream.ToArray())
            return $raw | ConvertFrom-Json
        } catch {
            if ($attempt -eq 2) { return $null }
            Start-Sleep -Seconds 5
        }
    }
    return $null
}

if ($Summary) {
    $rows = @(Get-Content -Path $outPath -Encoding UTF8 | Where-Object { $_.Trim().Length -gt 0 } | ForEach-Object { $_ | ConvertFrom-Json })
    $ok = @($rows | Where-Object { $_.error -eq $null })
    $answerable = @($ok | Where-Object { $_.answerable })
    $unanswerable = @($ok | Where-Object { -not $_.answerable })
    $answeredA = @($answerable | Where-Object { $_.source_file })
    $srcMatch = @($answeredA | Where-Object { $_.source_match })
    $kwOk = @($answeredA | Where-Object { $_.keywords_ok })
    $both = @($answeredA | Where-Object { $_.source_match -and $_.keywords_ok })
    $ansRefusals = @($answerable | Where-Object { -not $_.source_file })
    $unansRefusals = @($unanswerable | Where-Object { -not $_.source_file })
    $confirmed = @($ok | Where-Object { $_.verification -eq 'confirmed' })
    $rejected = @($ok | Where-Object { $_.verification -eq 'rejected' })
    $skipped = @($ok | Where-Object { $_.verification -eq 'skipped' })
    $lat = @($ok | ForEach-Object { [double]$_.latency_ms } | Sort-Object)
    $mean = 0
    if ($lat.Count -gt 0) { $mean = ($lat | Measure-Object -Average).Average }
    $sum = @{}
    foreach ($name in @('prompt_tokens', 'completion_tokens', 'verify_prompt_tokens', 'verify_completion_tokens')) {
        $sum[$name] = ($ok | ForEach-Object { [double]$_.$name } | Measure-Object -Sum).Sum
    }
    $total = $ok.Count
    $latMin = 0
    $latMax = 0
    if ($lat.Count -gt 0) {
        $latMin = $lat[0]
        $latMax = $lat[$lat.Count - 1]
    }
    $p50 = Get-Percentile $lat 0.5
    $p95 = Get-Percentile $lat 0.95
    $summary = [ordered]@{}
    $summary['total_rows'] = $rows.Count
    $summary['errors'] = $rows.Count - $total
    $summary['answerable'] = $answerable.Count
    $summary['unanswerable'] = $unanswerable.Count
    $summary['answers_with_source'] = $answeredA.Count
    $summary['answerable_refusals'] = $ansRefusals.Count
    $summary['unanswerable_refusals'] = $unansRefusals.Count
    $summary['source_exact'] = $srcMatch.Count
    $summary['keywords_pass'] = $kwOk.Count
    $summary['source_and_keywords'] = $both.Count
    $summary['verification_confirmed'] = $confirmed.Count
    $summary['verification_rejected'] = $rejected.Count
    $summary['verification_skipped'] = $skipped.Count
    $summary['latency_mean_ms'] = [math]::Round($mean, 0)
    $summary['latency_p50_ms'] = [math]::Round([double]$p50, 0)
    $summary['latency_p95_ms'] = [math]::Round([double]$p95, 0)
    $summary['latency_min_ms'] = [int]$latMin
    $summary['latency_max_ms'] = [int]$latMax
    $summary['prompt_tokens'] = [int]$sum['prompt_tokens']
    $summary['completion_tokens'] = [int]$sum['completion_tokens']
    $summary['verify_prompt_tokens'] = [int]$sum['verify_prompt_tokens']
    $summary['verify_completion_tokens'] = [int]$sum['verify_completion_tokens']
    $summary | ConvertTo-Json -Depth 4
    exit 0
}

$lines = @([System.IO.File]::ReadAllLines($dataPath, [System.Text.Encoding]::UTF8) | Where-Object { $_.Trim().Length -gt 0 })
$items = @($lines | ForEach-Object { $_ | ConvertFrom-Json })
$selected = @($items | Where-Object { [int]($_.id.Substring(1)) -ge $From -and [int]($_.id.Substring(1)) -le $To })
if ($Reset) { [System.IO.File]::WriteAllLines($outPath, [string[]]@(), $utf8) }
$rows = 0
foreach ($item in $selected) {
    $resp = Invoke-Ask ([string]$item.question)
    if ($null -eq $resp) {
        $record = [ordered]@{ id = [string]$item.id; answerable = [bool]$item.answerable; error = 'request failed' }
        [System.IO.File]::AppendAllLines($outPath, [string[]]@($record | ConvertTo-Json -Compress -Depth 4), $utf8)
        $rows++
        Write-Output ('{0} FAILED' -f $item.id)
        continue
    }
    $answer = [string]$resp.answer
    $srcFile = $null
    $srcHeading = $null
    if ($null -ne $resp.source) {
        $srcFile = [string]$resp.source.file
        $srcHeading = [string]$resp.source.heading
    }
    $kwOk = $null
    $srcMatch = $null
    if ($item.answerable) {
        $norm = Normalize $answer
        $kwOk = $true
        foreach ($group in $item.keywords) {
            $hit = $false
            foreach ($alt in ([string]$group).Split('|')) {
                if ($norm.Contains((Normalize $alt))) { $hit = $true; break }
            }
            if (-not $hit) { $kwOk = $false; break }
        }
        $srcMatch = ($null -ne $item.source) -and ($srcFile -eq [string]$item.source)
    }
    $verif = [string]$resp.verification.status
    $record = [ordered]@{
        id = [string]$item.id
        answerable = [bool]$item.answerable
        expected_source = [string]$item.source
        answer = $answer
        source_file = $srcFile
        source_heading = $srcHeading
        verification = $verif
        source_match = $srcMatch
        keywords_ok = $kwOk
        latency_ms = [int]$resp.latency_ms
        prompt_tokens = [int]$resp.prompt_tokens
        completion_tokens = [int]$resp.completion_tokens
        verify_prompt_tokens = [int]$resp.verify_prompt_tokens
        verify_completion_tokens = [int]$resp.verify_completion_tokens
        error = $null
    }
    [System.IO.File]::AppendAllLines($outPath, [string[]]@($record | ConvertTo-Json -Compress -Depth 4), $utf8)
    $rows++
    Write-Output ('{0} {1}ms {2} kw={3} src={4}' -f $item.id, $resp.latency_ms, $verif, $kwOk, $srcMatch)
}
Write-Output ('written {0} rows to results.jsonl' -f $rows)
