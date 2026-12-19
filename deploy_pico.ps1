param(
    [string]$SharedLibPath = "C:\Users\txl50\OneDrive\code\Shared_UI_Lib\shared_ui_lib",
    [string]$Port = "",
    [switch]$SyncRtc
)

$ErrorActionPreference = "Stop"

$mpremoteArgs = @()
if ($Port -ne "") {
    $mpremoteArgs += @("connect", $Port)
}

function Invoke-Mp {
    param([string[]]$Cmd)
    Write-Host "mpremote $($Cmd -join ' ')"
    & mpremote @mpremoteArgs @Cmd
    if ($LASTEXITCODE -ne 0) {
        throw "mpremote failed with exit code $LASTEXITCODE"
    }
}

Write-Host "Deploying Shared_UI_Lib MCU subset from $SharedLibPath ..."
Invoke-Mp @("fs", "mkdir", ":/lib") 2>$null
Invoke-Mp @("fs", "mkdir", ":/lib/shared_ui_lib") 2>$null
Invoke-Mp @("fs", "mkdir", ":/lib/shared_ui_lib/drivers") 2>$null

Invoke-Mp @("fs", "cp", "$SharedLibPath\__init__.py", ":/lib/shared_ui_lib/")
Invoke-Mp @("fs", "cp", "-r", "$SharedLibPath\core", ":/lib/shared_ui_lib/")
Invoke-Mp @("fs", "cp", "-r", "$SharedLibPath\assets", ":/lib/shared_ui_lib/")
Invoke-Mp @("fs", "cp", "$SharedLibPath\drivers\__init__.py", ":/lib/shared_ui_lib/drivers/")
Invoke-Mp @("fs", "cp", "$SharedLibPath\drivers\base.py", ":/lib/shared_ui_lib/drivers/")
Invoke-Mp @("fs", "cp", "$SharedLibPath\drivers\profiles.py", ":/lib/shared_ui_lib/drivers/")
Invoke-Mp @("fs", "cp", "$SharedLibPath\drivers\epd_ssd16xx.py", ":/lib/shared_ui_lib/drivers/")
Invoke-Mp @("fs", "cp", "$SharedLibPath\drivers\oled_ssd1306.py", ":/lib/shared_ui_lib/drivers/")
Invoke-Mp @("fs", "cp", "$SharedLibPath\drivers\mpy_framebuf.py", ":/lib/shared_ui_lib/drivers/")

Write-Host "Deploying Look_Up app ..."
Invoke-Mp @("fs", "cp", "config.py", ":/")
Invoke-Mp @("fs", "cp", "main.py", ":/")
Invoke-Mp @("fs", "cp", "-r", "look_up", ":/")

if ($SyncRtc) {
    Write-Host "Syncing Pico 2 RTC from host PC clock ..."
    Invoke-Mp @("rtc", "--set")
}

Write-Host "Done! Reset the Pico 2 (or run 'mpremote run main.py') to launch Look_Up."
