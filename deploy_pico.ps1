param(
    [string]$SharedLibPath = "C:\Users\txl50\OneDrive\code\shared_pi_core\shared_pi_core",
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

Write-Host "Deploying shared_pi_core offline MCU subset from $SharedLibPath ..."
Invoke-Mp @("fs", "mkdir", ":/lib") 2>$null
Invoke-Mp @("fs", "mkdir", ":/lib/shared_pi_core") 2>$null
Invoke-Mp @("fs", "mkdir", ":/lib/shared_pi_core/boards") 2>$null
Invoke-Mp @("fs", "mkdir", ":/lib/shared_pi_core/displays") 2>$null
Invoke-Mp @("fs", "mkdir", ":/lib/shared_pi_core/runner") 2>$null

Invoke-Mp @("fs", "cp", "$SharedLibPath\__init__.py", ":/lib/shared_pi_core/")
Invoke-Mp @("fs", "cp", "-r", "$SharedLibPath\runtime", ":/lib/shared_pi_core/")
Invoke-Mp @("fs", "cp", "-r", "$SharedLibPath\ui", ":/lib/shared_pi_core/")
Invoke-Mp @("fs", "cp", "-r", "$SharedLibPath\assets", ":/lib/shared_pi_core/")
Invoke-Mp @("fs", "cp", "$SharedLibPath\boards\__init__.py", ":/lib/shared_pi_core/boards/")
Invoke-Mp @("fs", "cp", "$SharedLibPath\boards\mpy_bus.py", ":/lib/shared_pi_core/boards/")
Invoke-Mp @("fs", "cp", "$SharedLibPath\displays\__init__.py", ":/lib/shared_pi_core/displays/")
Invoke-Mp @("fs", "cp", "$SharedLibPath\displays\base.py", ":/lib/shared_pi_core/displays/")
Invoke-Mp @("fs", "cp", "$SharedLibPath\displays\profiles.py", ":/lib/shared_pi_core/displays/")
Invoke-Mp @("fs", "cp", "$SharedLibPath\displays\epd_ssd16xx.py", ":/lib/shared_pi_core/displays/")
Invoke-Mp @("fs", "cp", "$SharedLibPath\displays\oled_ssd1306.py", ":/lib/shared_pi_core/displays/")
Invoke-Mp @("fs", "cp", "$SharedLibPath\displays\factory.py", ":/lib/shared_pi_core/displays/")
Invoke-Mp @("fs", "cp", "$SharedLibPath\runner\__init__.py", ":/lib/shared_pi_core/runner/")
Invoke-Mp @("fs", "cp", "$SharedLibPath\runner\loop.py", ":/lib/shared_pi_core/runner/")

Write-Host "Deploying Look_Up app ..."
Invoke-Mp @("fs", "cp", "config.py", ":/")
Invoke-Mp @("fs", "cp", "main.py", ":/")
Invoke-Mp @("fs", "cp", "-r", "look_up", ":/")

if ($SyncRtc) {
    Write-Host "Syncing Pico 2 RTC from host PC clock ..."
    Invoke-Mp @("rtc", "--set")
}

Write-Host "Done! Reset the Pico 2 (or run 'mpremote run main.py') to launch Look_Up."
