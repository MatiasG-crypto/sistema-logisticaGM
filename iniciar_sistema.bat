@echo off
cd /d "%~dp0"
title Sistema Logistico Mercado Libre - TESI
echo =====================================================================
echo  SISTEMA WEB DE GESTION LOGISTICA MERCADO LIBRE
echo  Tecnologico de Estudios Superiores de Ixtapaluca (TESI)
echo  Empresa: BDO Soluciones Efectivas
echo  Residente: David Eduardo Gil Matias (Matricula: 202219822)
echo =====================================================================
echo.
echo Iniciando servidor y base de datos...
start http://localhost:5000
python server.py
pause
