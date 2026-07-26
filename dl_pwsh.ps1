$env:HTTP_PROXY=$null
$env:HTTPS_PROXY=$null
$env:http_proxy=$null
$env:https_proxy=$null
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$url = "https://github.com/PowerShell/PowerShell/releases/download/v7.6.3/PowerShell-7.6.3-win-x64.msi"
$out = Join-Path $env:TEMP "PS7.msi"
Write-Output "Downloading PowerShell 7.6.3..."
Invoke-WebRequest -Uri $url -OutFile $out -UseBasicParsing
Write-Output "Download complete: $out"
