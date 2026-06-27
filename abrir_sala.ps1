$RootPath = Split-Path -Parent $MyInvocation.MyCommand.Path

function Start-RoomItem {
    param(
        [string]$Title,
        [string]$Script
    )

    $command = @"
`$host.UI.RawUI.WindowTitle = '$Title'
Set-Location -LiteralPath '$RootPath'
python '$Script'
"@

    Start-Process -FilePath "powershell.exe" -ArgumentList @(
        "-NoExit",
        "-ExecutionPolicy", "Bypass",
        "-Command", $command
    )
}

Start-RoomItem "MQTT Broker" "mqtt_broker.py"
Start-Sleep -Seconds 1
Start-RoomItem "Item - Lampada" "lampada.py"
Start-RoomItem "Item - Ar Condicionado" "ar_condicionado.py"
Start-RoomItem "Item - Cortina" "cortina.py"
Start-RoomItem "Item - Sensor Temperatura" "sensor_temperatura.py"
Start-RoomItem "Item - Sensor Presenca" "sensor_presenca.py"
Start-Sleep -Seconds 1
Start-RoomItem "Painel da Sala" "painel.py"

Write-Host "Sala inteligente iniciada. Use o terminal 'Painel da Sala' para enviar comandos."
