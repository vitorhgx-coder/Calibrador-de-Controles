@echo off
chcp 65001 >nul
title Criando o instalador - Calibrador de Controle V1.1.1
cd /d "%~dp0"
echo ==================================================
echo   Calibrador de Controle V1.1.1 - Criar instalador
echo ==================================================
echo.
python --version >nul 2>&1
if errorlevel 1 (
  echo Python nao encontrado.
  echo Instale em https://www.python.org/downloads/ marcando "Add Python to PATH" e rode de novo.
  pause
  exit /b 1
)
echo [1/5] Instalando ferramentas...
python -m pip install --upgrade pip >nul 2>&1
python -m pip install vgamepad pyinstaller
if errorlevel 1 goto erro

echo.
echo [2/5] Baixando drivers para embutir no instalador...
if exist payload rmdir /s /q payload
mkdir payload
python src\preparar.py

echo.
echo [3/5] Criando o programa principal...
python -m PyInstaller --noconfirm --clean --onefile --noconsole --uac-admin --icon "%~dp0src\icone.ico" --collect-all vgamepad --distpath build_tmp\dist --workpath build_tmp\work --name CalibradorControle "%~dp0src\controle_calibrador.py"
if not exist "build_tmp\dist\CalibradorControle.exe" goto erro
copy /y "build_tmp\dist\CalibradorControle.exe" "payload\CalibradorControle.exe" >nul

echo.
echo [4/5] Criando o instalador...
python -m PyInstaller --noconfirm --clean --onefile --noconsole --uac-admin --icon "%~dp0src\icone.ico" --add-data "%~dp0payload;payload" --distpath build_tmp\dist2 --workpath build_tmp\work2 --name Instalador_CalibradorControle_V1.1.1 "%~dp0src\instalador.py"
if not exist "build_tmp\dist2\Instalador_CalibradorControle_V1.1.1.exe" goto erro
copy /y "build_tmp\dist2\Instalador_CalibradorControle_V1.1.1.exe" "%~dp0Instalador_CalibradorControle_V1.1.1.exe" >nul

echo.
echo [5/5] Limpando arquivos temporarios...
rmdir /s /q build_tmp
rmdir /s /q payload
del /q *.spec >nul 2>&1

echo.
echo ==================================================
echo   PRONTO!  Arquivo criado nesta pasta:
echo   Instalador_CalibradorControle_V1.1.1.exe
echo ==================================================
echo Esse unico arquivo instala tudo. Pode enviar para quem precisar.
pause
exit /b 0

:erro
echo.
echo DEU ERRO. Tire um print desta tela e mande para ajuda.
pause
exit /b 1
