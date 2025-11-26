# Usamos una imagen ligera de Python
FROM python:3.9-slim

# Creamos una carpeta de trabajo dentro del contenedor
WORKDIR /app

# Copiamos los archivos de requerimientos e instalamos dependencias
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiamos todo el código del desarrollador al contenedor
COPY . .

# Comando para iniciar la aplicación (usaremos FastAPI por ser rápido)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "80"]