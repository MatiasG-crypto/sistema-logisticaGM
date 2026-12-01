@echo off
chcp 65001 > nul
cls
echo =========================================================================
echo    SISTEMA DE GESTION LOGISTICA MERCADO LIBRE - SUBIR A GITHUB
echo    Tecnologico de Estudios Superiores de Ixtapaluca (TESI)
echo    Residente: David Eduardo Gil Matias
echo =========================================================================
echo.

REM 1. Verificar si git está instalado
git --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [AVISO] Git aun no esta disponible en el PATH actual.
    echo Si acabas de instalarlo, por favor cierra y vuelve a abrir esta ventana.
    echo.
    echo Si no lo has instalado, descargalo gratis en: https://git-scm.com/download/win
    echo o ejecuta en PowerShell: winget install --id Git.Git -e --source winget
    echo.
    pause
    exit /b 1
)

echo [1/5] Git detectado correctamente:
git --version
echo.

REM 2. Configurar usuario si no existe
git config --global user.name >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    set /p GIT_NAME="Ingresa tu nombre para los commits (ej: David Gil): "
    git config --global user.name "%GIT_NAME%"
)

git config --global user.email >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    set /p GIT_EMAIL="Ingresa tu correo de GitHub (ej: david@correo.com): "
    git config --global user.email "%GIT_EMAIL%"
)

echo [2/5] Inicializando repositorio Git local...
if not exist ".git" (
    git init
    git branch -M main
)

echo [3/5] Agregando archivos al area de preparacion (staging)...
git add .
REM .gitignore excluye .env, logistica.db y respaldos/ (secretos y datos).

echo [4/5] Creando commit inicial...
git commit -m "feat: Sistema de Gestion Logistica Mercado Libre y Control de Repartidores - Version Completa TESI"

git remote get-url origin >nul 2>&1
if %ERRORLEVEL% EQU 0 goto :push

echo.
echo =========================================================================
echo   CONECTAR CON TU REPOSITORIO DE GITHUB
echo =========================================================================
echo 1. Ve a https://github.com/new y crea un nuevo repositorio (ej. sistema-logistica-tesi)
echo 2. NO selecciones 'Initialize with README', dejalo vacio.
echo 3. Copia la URL HTTPS que te da GitHub (ej: https://github.com/tu-usuario/sistema-logistica-tesi.git)
echo.
set /p REPO_URL="Pega aqui la URL de tu repositorio de GitHub: "

if "%REPO_URL%"=="" (
    echo [ERROR] No ingresaste ninguna URL. Operacion cancelada.
    pause
    exit /b 1
)

git remote add origin %REPO_URL%

:push
echo [5/5] Subiendo proyecto a la rama principal (main)...
git push -u origin main

if %ERRORLEVEL% EQU 0 (
    echo.
    echo =========================================================================
    echo   [EXITO] Tu proyecto ya esta en GitHub listo para colaborar!
    echo   Revisa la guia 'GUIA_GITHUB_COLABORACION.md' para invitar al
    echo   otro ingeniero como colaborador con acceso de edicion.
    echo =========================================================================
) else (
    echo.
    echo [NOTA] Si te pidio credenciales, ingresa tu usuario y un Personal Access Token (PAT)
    echo o autoriza en la ventana del navegador que se abrio.
)

echo.
pause
