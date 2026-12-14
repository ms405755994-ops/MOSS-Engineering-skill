@echo off
setlocal EnableExtensions DisableDelayedExpansion
title MOSS Engineering - Install or Update

set "MOSS_REPO=ms405755994-ops/MOSS-Engineering-skill"
set "MOSS_MARKETPLACE=moss-engineering"
set "MOSS_PLUGIN=moss-engineering-skill"
set "MOSS_REF=main"
set "WORK=%TEMP%\moss-codex-%RANDOM%-%RANDOM%"
set "MARKET_JSON=%WORK%-marketplaces.json"
set "PLUGIN_JSON=%WORK%-plugins.json"
set "RESULT=1"
set "TARGET_HOME="

echo.
echo ============================================================
echo   MOSS Engineering - One-click Install / Update
echo ============================================================
echo.
echo This tool installs or updates MOSS in ONE selected Codex profile.
echo It does not edit system environment variables, copy login data,
echo close Codex windows, or modify other CODEX_HOME folders.
echo.

if /i "%~1"=="--home" goto USE_ARGUMENT
if not "%~1"=="" goto USAGE

:SELECT_PROFILE
echo Select the Codex profile to manage:
echo.
echo   [1] Default profile: "%USERPROFILE%\.codex"
if defined CODEX_HOME echo   [2] Inherited CODEX_HOME: "%CODEX_HOME%"
echo   [3] Enter a custom CODEX_HOME (recommended for dual-account setups)
echo   [Q] Quit
echo.
set /p "CHOICE=Choice: "

if /i "%CHOICE%"=="Q" goto CANCEL
if "%CHOICE%"=="1" (
    set "TARGET_HOME=%USERPROFILE%\.codex"
    goto PROFILE_SELECTED
)
if "%CHOICE%"=="2" (
    if not defined CODEX_HOME (
        echo.
        echo No inherited CODEX_HOME was found.
        goto SELECT_PROFILE
    )
    set "TARGET_HOME=%CODEX_HOME%"
    goto PROFILE_SELECTED
)
if "%CHOICE%"=="3" (
    echo.
    set /p "TARGET_HOME=Enter the full CODEX_HOME path: "
    if not defined TARGET_HOME goto SELECT_PROFILE
    goto PROFILE_SELECTED
)
echo Invalid choice.
goto SELECT_PROFILE

:USE_ARGUMENT
if "%~2"=="" goto USAGE
set "TARGET_HOME=%~2"
goto PROFILE_SELECTED

:PROFILE_SELECTED
for %%I in ("%TARGET_HOME%") do set "TARGET_HOME=%%~fI"

echo.
echo Selected CODEX_HOME:
echo   "%TARGET_HOME%"
echo.
set /p "CONFIRM=Continue with this profile? [Y/N]: "
if /i not "%CONFIRM%"=="Y" goto CANCEL

if not exist "%TARGET_HOME%\" (
    echo.
    echo The selected folder does not exist:
    echo   "%TARGET_HOME%"
    set /p "CREATE=Create this folder? [Y/N]: "
    if /i not "%CREATE%"=="Y" goto CANCEL
    md "%TARGET_HOME%" 2>nul
    if not exist "%TARGET_HOME%\" (
        echo ERROR: Could not create the selected folder.
        goto END
    )
)

where.exe codex >nul 2>&1
if errorlevel 1 (
    echo.
    echo ERROR: Codex CLI was not found in PATH.
    echo Install or repair Codex CLI, then run this file again.
    goto END
)

where.exe git >nul 2>&1
if errorlevel 1 (
    echo.
    echo ERROR: Git was not found in PATH.
    echo Install Git for Windows, then run this file again.
    goto END
)

call codex --version
if errorlevel 1 (
    echo ERROR: Codex CLI could not start.
    goto END
)

call codex plugin --help >nul 2>&1
if errorlevel 1 (
    echo.
    echo ERROR: This Codex CLI does not expose the plugin commands.
    echo Update Codex CLI first. This tool will not modify Codex itself.
    goto END
)

rem Scope all following Codex CLI operations to the selected profile.
rem SETLOCAL restores the caller's environment automatically on exit.
set "CODEX_HOME=%TARGET_HOME%"

echo.
echo [1/5] Checking the selected profile and marketplace configuration...
call :CHECK_MARKET
set "MARKET_STATUS=%ERRORLEVEL%"

if "%MARKET_STATUS%"=="9" (
    echo.
    echo ERROR: Codex could not read this profile's configuration.
    echo No MOSS changes have been made.
    echo Check config.toml for unsupported settings or syntax errors.
    if exist "%MARKET_JSON%" type "%MARKET_JSON%"
    goto END
)
if "%MARKET_STATUS%"=="2" (
    echo.
    echo ERROR: A marketplace named moss-engineering exists, but its
    echo source is not the official MOSS GitHub repository.
    echo Nothing was overwritten or removed.
    if exist "%MARKET_JSON%" type "%MARKET_JSON%"
    goto END
)
if "%MARKET_STATUS%"=="3" (
    echo.
    echo ERROR: Could not parse the Codex marketplace JSON response.
    echo Update Codex CLI and try again.
    if exist "%MARKET_JSON%" type "%MARKET_JSON%"
    goto END
)

if "%MARKET_STATUS%"=="1" (
    echo MOSS marketplace is not registered. Adding it now...
    echo.
    call codex plugin marketplace add %MOSS_REPO% --ref %MOSS_REF% --sparse .agents/plugins --sparse plugin --json
    if errorlevel 1 (
        echo.
        echo ERROR: Could not add the MOSS marketplace.
        goto END
    )

    call :CHECK_MARKET
    if errorlevel 1 (
        echo.
        echo ERROR: Marketplace registration could not be verified.
        goto END
    )
) else (
    echo MOSS marketplace is already registered from the expected repository.
)

echo.
echo [2/5] Refreshing the MOSS marketplace from GitHub...
call codex plugin marketplace upgrade %MOSS_MARKETPLACE% --json
if errorlevel 1 (
    echo.
    echo ERROR: Marketplace refresh failed. The installed plugin was not removed.
    goto END
)

echo.
echo [3/5] Installing or refreshing the MOSS plugin...
echo The same command handles a first install and an existing installation.
call codex plugin add %MOSS_PLUGIN%@%MOSS_MARKETPLACE% --json
if errorlevel 1 (
    echo.
    echo ERROR: Plugin installation/update failed.
    echo Existing plugin data was not deliberately removed by this tool.
    goto END
)

echo.
echo [4/5] Verifying the installed plugin...
call codex plugin list --marketplace %MOSS_MARKETPLACE% --json > "%PLUGIN_JSON%" 2>&1
if errorlevel 1 (
    echo.
    echo ERROR: Could not read the plugin installation status.
    if exist "%PLUGIN_JSON%" type "%PLUGIN_JSON%"
    goto END
)

powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; try { $j = Get-Content -Raw -LiteralPath '%PLUGIN_JSON%' | ConvertFrom-Json } catch { Write-Host 'Invalid plugin-list JSON.'; exit 3 }; $p = @($j.installed | Where-Object { $_.name -eq '%MOSS_PLUGIN%' -and $_.marketplaceName -eq '%MOSS_MARKETPLACE%' }); if ($p.Count -lt 1) { Write-Host 'MOSS plugin is not listed as installed.'; exit 1 }; Write-Host ('Plugin: ' + $p[0].name); Write-Host ('Marketplace: ' + $p[0].marketplaceName); Write-Host ('Version: ' + $p[0].version); Write-Host ('Enabled: ' + $p[0].enabled); exit 0"
if errorlevel 1 (
    echo.
    echo ERROR: MOSS was not confirmed as installed.
    type "%PLUGIN_JSON%"
    goto END
)

echo.
echo [5/5] Installation/update completed.
echo.
echo Target CODEX_HOME:
echo   "%TARGET_HOME%"
echo.
echo MOSS is installed in this Codex profile only.
echo Start a NEW Codex session, or restart this Codex app when convenient,
echo so the updated plugin capabilities are loaded.
echo.
set "RESULT=0"
goto END

:CHECK_MARKET
call codex plugin marketplace list --json > "%MARKET_JSON%" 2>&1
if errorlevel 1 exit /b 9
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; try { $j = Get-Content -Raw -LiteralPath '%MARKET_JSON%' | ConvertFrom-Json } catch { exit 3 }; $m = @($j.marketplaces | Where-Object { $_.name -eq '%MOSS_MARKETPLACE%' }); if ($m.Count -eq 0) { exit 1 }; $s = [string]$m[0].marketplaceSource.source; if ($s -match 'ms405755994-ops/MOSS-Engineering-skill') { exit 0 }; exit 2"
exit /b %ERRORLEVEL%

:USAGE
echo Usage:
echo   %~nx0
echo   %~nx0 --home "C:\full\path\to\CODEX_HOME"
goto END

:CANCEL
echo.
echo Cancelled. No changes were made.
set "RESULT=2"
goto END

:END
if exist "%MARKET_JSON%" del /q "%MARKET_JSON%" >nul 2>&1
if exist "%PLUGIN_JSON%" del /q "%PLUGIN_JSON%" >nul 2>&1
echo.
if "%RESULT%"=="0" (
    echo RESULT: PASS
) else (
    if not "%RESULT%"=="2" echo RESULT: STOPPED - review the message above.
)
echo.
pause
endlocal & exit /b %RESULT%
