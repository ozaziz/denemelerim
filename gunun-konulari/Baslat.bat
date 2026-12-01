@echo off
chcp 65001 >nul
cd /d "%~dp0"
where pythonw >nul 2>nul && (start "" pythonw "gunun_konulari.py" & exit /b)
where pyw >nul 2>nul && (start "" pyw "gunun_konulari.py" & exit /b)
where python >nul 2>nul && (start "" /min python "gunun_konulari.py" & exit /b)
echo Python bulunamadi. https://www.python.org/downloads/ adresinden kurun ("Add python.exe to PATH" kutusunu isaretleyin).
pause
