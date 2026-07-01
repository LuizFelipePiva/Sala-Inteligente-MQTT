# Sala inteligente com MQTT e Python

Simulacao de uma sala inteligente usando MQTT em `localhost:1884`.

Cada item roda em um terminal separado:

- broker MQTT local em Python
- lampada
- ar condicionado
- cortina
- sensor de temperatura
- sensor de presenca
- painel de controle

## Como executar

No PowerShell, dentro desta pasta:

```powershell
.\abrir_sala.bat
```

ou

Execute o arquivo abrir_sala.bat

Use o terminal **Painel da Sala** para enviar comandos. Os outros terminais mostram cada item recebendo comandos e publicando status via MQTT.

## Topicos MQTT usados

- `sala/lampada/comando`
- `sala/lampada/status`
- `sala/ar/comando`
- `sala/ar/status`
- `sala/cortina/comando`
- `sala/cortina/status`
- `sala/presenca/comando`
- `sala/sensores/presenca`
- `sala/sensores/temperatura`
- `sala/todos/comando`
- `sala/#` no painel

## Dependencia

Os clientes usam `paho-mqtt`. Nesta maquina ele ja esta instalado. Se precisar instalar em outra maquina:

```powershell
pip install paho-mqtt
```
