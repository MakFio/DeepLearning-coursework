param()

# Скачивание корпуса: документация Yandex DataSphere, раздел concepts.
# Источник: https://github.com/yandex-cloud/docs, лицензия CC-BY-4.0.
# Коммит зафиксирован, чтобы корпус не менялся между запусками.
# Сообщения только латиницей: Windows PowerShell 5.1 ломает кодировку без BOM.

$ErrorActionPreference = 'Stop'

$Commit = 'ab28f1b9482edf27f78c905a7c9d9106389272bb'
$SourceRoot = "https://raw.githubusercontent.com/yandex-cloud/docs/$Commit/md-docs/datasphere/concepts"
$TargetRoot = "$PSScriptRoot/../corpus/datasphere/concepts"

$Files = @(
    'budget.md',
    'community.md',
    'configurations.md',
    'data-processing-operations.md',
    'data-processing-template.md',
    'data-processing.md',
    'dataset.md',
    'deploy/index.md',
    'deploy/metrics.md',
    'deploy/monitoring.md',
    'docker.md',
    'filestores.md',
    'freetier.md',
    'index.md',
    'jobs/airflow.md',
    'jobs/cli.md',
    'jobs/docker.md',
    'jobs/environment.md',
    'jobs/fork.md',
    'jobs/index.md',
    'jobs/work-with-spark.md',
    'limits.md',
    'magic.md',
    'models/foundation-models.md',
    'models/index.md',
    'preinstalled-packages.md',
    'project.md',
    'resource-model.md',
    'resources.md',
    's3-connector.md',
    'secrets.md',
    'spark-connector.md',
    'temporary-data-processing-clusters.md'
)

foreach ($File in $Files) {
    $Url = "$SourceRoot/$File"
    $Dest = Join-Path $TargetRoot $File
    $Dir = Split-Path $Dest -Parent
    if (-not (Test-Path $Dir)) { New-Item -ItemType Directory -Path $Dir -Force | Out-Null }
    Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile $Dest
    Write-Host "loaded $File"
}

$Stats = Get-ChildItem -Path $TargetRoot -Recurse -File -Filter *.md | Measure-Object -Property Length -Sum
Write-Host ("files: {0}, total bytes: {1:N0}" -f $Stats.Count, $Stats.Sum)
