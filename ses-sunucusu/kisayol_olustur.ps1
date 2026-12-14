$k = Split-Path -Parent $MyInvocation.MyCommand.Path
$w = New-Object -ComObject WScript.Shell
$masa = [Environment]::GetFolderPath("Desktop")
$l = $w.CreateShortcut((Join-Path $masa "Robot Ses Sunucusu.lnk"))
$l.TargetPath = "$env:USERPROFILE\AppData\Local\Programs\Python\Python311\pythonw.exe"
$l.Arguments = '"' + (Join-Path $k "robot_ses_sunucusu.pyw") + '"'
$l.WorkingDirectory = $k
$l.IconLocation = (Join-Path $k "robot.ico")
$l.Description = "Robot Ses Sunucusu"
$l.Save()
Write-Output ("Kisayol: " + (Join-Path $masa "Robot Ses Sunucusu.lnk"))
