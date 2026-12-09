# =====================================================================
# Imagen del proyecto de automatización de red (multistage)
#   Etapa 1 "dependencias": instala las librerías en /install
#   Etapa 2 "pruebas":      análisis estático + pruebas (la usa Jenkins)
#   Etapa 3 "final":        imagen mínima, sin herramientas de prueba
#                           y con un usuario sin privilegios
# Las credenciales NO van en la imagen: se pasan con --env-file .env
# Base "bullseye": el Docker de la VM DEVASC (19.03) bloquea la llamada
# clone3 que usan las imágenes Debian 12, y pip falla con
# "RuntimeError: can't start new thread". Bullseye (glibc 2.31) no la usa.
# =====================================================================

# ---------- Etapa 1: dependencias ----------
FROM python:3.12-slim-bullseye AS dependencias
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --progress-bar off --prefix=/install -r requirements.txt

# ---------- Etapa 2: pruebas y análisis estático (CI) ----------
FROM python:3.12-slim-bullseye AS pruebas
WORKDIR /app
COPY requirements.txt requirements-dev.txt ./
RUN pip install --no-cache-dir --progress-bar off -r requirements.txt -r requirements-dev.txt
COPY . .
RUN flake8 --max-line-length=120 . \
 && bandit -q -r . -x ./tests -ll \
 && python -m unittest discover -s tests -v

# ---------- Etapa 3: imagen final ----------
FROM python:3.12-slim-bullseye AS final
LABEL proyecto="Automatizacion de inventario y configuracion de red" \
      curso="DevOps: Fundamentos - IDAT"
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
RUN useradd --create-home --uid 10001 automatizador
WORKDIR /app
COPY --from=dependencias /install /usr/local
COPY --chown=automatizador:automatizador *.py ./
COPY --chown=automatizador:automatizador red ./red
COPY --chown=automatizador:automatizador api_local ./api_local
COPY --chown=automatizador:automatizador datos ./datos
RUN mkdir reportes && chown automatizador:automatizador reportes
USER automatizador
ENTRYPOINT ["python", "inventario.py"]
CMD ["--fuente", "auto"]
