# Windows 11: Keep Awake & Block Update Reboots (Plugged In)

Open **Command Prompt as Administrator** (*Start → type `cmd` → Right-click Command Prompt → Run as administrator*).

*(All commands are chained with `&` on a single line for clean one-click copy-pasting.)*

## 1. Stop Sleep, Screen Off, Dimming, and Disk Spin-Down (AC Power)

```
powercfg /change standby-timeout-ac 0 & powercfg /change hibernate-timeout-ac 0 & powercfg /change monitor-timeout-ac 0 & powercfg /change disk-timeout-ac 0 & powercfg /setacvalueindex SCHEME_CURRENT SUB_VIDEO VIDEODIM 0 & powercfg /setactive SCHEME_CURRENT

```

## 2. Stop Windows Updates & Block Automatic Reboots

```
net stop wuauserv & sc config wuauserv start= disabled & reg add "HKLM\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU" /v NoAutoRebootWithLoggedOnUsers /t REG_DWORD /d 1 /f & reg add "HKLM\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU" /v AUOptions /t REG_DWORD /d 2 /f

```

> **Belt-and-Suspenders Tip:** Also open **Settings → Windows Update** and click **Pause for 1 week** once so Windows 11's Update Medic (`WaaSMedicSvc`) doesn't silently re-enable `wuauserv` overnight.

## 3. Restore Normal Settings When Finished

```
sc config wuauserv start= demand & net start wuauserv & reg delete "HKLM\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU" /v NoAutoRebootWithLoggedOnUsers /f & reg delete "HKLM\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU" /v AUOptions /f & powercfg /change monitor-timeout-ac 15 & powercfg /change standby-timeout-ac 30 & powercfg /setacvalueindex SCHEME_CURRENT SUB_VIDEO VIDEODIM 10 & powercfg /setactive SCHEME_CURRENT

```