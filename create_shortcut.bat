@echo off
chcp 65001 >nul
cd /d "%~dp0"
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\' + [char]0x9ED1+[char]0x6C99+[char]0x5C0F+[char]0x5E6B+[char]0x624B+'.lnk'); $py=(Get-Command pyw -ErrorAction SilentlyContinue).Source; if(-not $py){$py=(Get-Command pythonw).Source}; $s.TargetPath=$py; $s.Arguments='\"'+(Get-Location).Path+'\main.py\"'; $s.WorkingDirectory=(Get-Location).Path; $s.IconLocation=(Get-Location).Path+'\icon.ico'; $s.Description='BDO Helper'; $s.Save()"
echo Done. Desktop shortcut created.
pause
