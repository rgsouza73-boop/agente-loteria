@echo off
chcp 65001 >nul
title Instalador do Agente de Loteria

echo.
echo ============================================================
echo   INSTALADOR DO AGENTE DE LOTERIA
echo   Isso pode levar alguns minutos. Nao feche esta janela!
echo ============================================================
echo.

:: Verifica se esta rodando como Administrador
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [ERRO] Execute este arquivo como Administrador!
    echo.
    echo  Como fazer:
    echo  1. Clique com o botao direito neste arquivo
    echo  2. Escolha "Executar como administrador"
    echo.
    pause
    exit /b 1
)

echo [1/4] Verificando o winget (gerenciador de instalacao do Windows)...
winget --version >nul 2>&1
if %errorLevel% neq 0 (
    echo.
    echo [ERRO] Seu Windows nao tem o winget instalado.
    echo Acesse a Microsoft Store e instale o "App Installer".
    echo Ou atualize o Windows para a versao mais recente.
    pause
    exit /b 1
)
echo       OK!
echo.

echo [2/4] Instalando Python 3.12...
winget install --id Python.Python.3.12 --silent --accept-source-agreements --accept-package-agreements
if %errorLevel% neq 0 (
    echo       Python ja esta instalado ou houve um aviso. Continuando...
)
echo       OK!
echo.

echo [3/4] Instalando Docker Desktop...
winget install --id Docker.DockerDesktop --silent --accept-source-agreements --accept-package-agreements
if %errorLevel% neq 0 (
    echo       Docker ja esta instalado ou houve um aviso. Continuando...
)
echo       OK!
echo.

echo [4/4] Instalando as bibliotecas Python necessarias...
:: Atualiza o PATH para incluir o Python recem instalado
set "PATH=%PATH%;%LOCALAPPDATA%\Programs\Python\Python312;%LOCALAPPDATA%\Programs\Python\Python312\Scripts"

pip install openpyxl requests python-dotenv schedule --quiet
if %errorLevel% neq 0 (
    echo.
    echo [AVISO] Erro ao instalar bibliotecas. Tente fechar e abrir novamente como Administrador.
) else (
    echo       OK!
)

echo.
echo ============================================================
echo   INSTALACAO CONCLUIDA!
echo ============================================================
echo.
echo  PROXIMOS PASSOS:
echo.
echo  1. REINICIE o computador (necessario para o Docker funcionar)
echo.
echo  2. Apos reiniciar, abra o Docker Desktop e aguarde ele iniciar
echo     (aparece um icone de baleia na bandeja do sistema)
echo.
echo  3. Volte ao Claude para continuar a configuracao do agente
echo.
echo ============================================================
echo.
pause
