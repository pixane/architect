param([string]$Desktop = "solidcraft.exe")
$ErrorActionPreference = 'Stop'
$app = Get-Command -Name $Desktop -CommandType Application
& $app.Source --control 7878
