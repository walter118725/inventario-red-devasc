#!/bin/bash
# ------------------------------------------------------------------
# Prepara el entorno y ejecuta el inventario de red en la VM DEVASC.
# Uso:  ./scripts/ejecutar.sh [auto|cisco|local]
# ------------------------------------------------------------------
set -e

cd "$(dirname "$0")/.."            # ir a la raíz del proyecto
FUENTE="${1:-auto}"

# 1. Entorno virtual aislado (como en el laboratorio de Python)
if [ ! -d "venv" ]; then
    echo "[1/4] Creando entorno virtual..."
    python3 -m venv venv
fi
source venv/bin/activate

# 2. Dependencias desde requirements.txt
echo "[2/4] Instalando dependencias..."
pip3 install -q -r requirements.txt

# 3. Archivo .env con credenciales y permisos solo para el propietario
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "      Se creó .env a partir de .env.example"
fi
chmod 600 .env

# 4. Levantar la API local de respaldo en segundo plano
echo "[3/4] Iniciando API local de respaldo..."
python3 api_local/app.py > reportes/api_local.log 2>&1 &
PID_API=$!
trap 'kill $PID_API 2>/dev/null' EXIT
sleep 2

echo "[4/4] Consultando inventario (fuente: $FUENTE)..."
python3 inventario.py --fuente "$FUENTE"
