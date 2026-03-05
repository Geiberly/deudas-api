# 📋 API de Consulta de Deudas

Sistema de consulta de saldo de deudas vía QR para negocio local.  
**Backend:** FastAPI + PostgreSQL (Neon cloud en producción)  
**Frontend:** HTML estático con diseño dorado/azul

---

## 🗂️ Estructura del proyecto

```
deudas-api/
├── main.py              # API FastAPI (endpoints de deuda y QR)
├── sync_to_neon.py      # Script: sincroniza DB local → Neon
├── requirements.txt     # Dependencias Python
├── .env.example         # Plantilla de variables de entorno
├── .gitignore
└── static/
    └── consulta.html    # Frontend de consulta para el cliente
```

---

## 🚀 Deployment en Render

### 1. Variables de entorno requeridas en Render

| Variable             | Descripción                              |
|----------------------|------------------------------------------|
| `NEON_DATABASE_URL`  | Connection string de Neon (con sslmode=require) |

### 2. Configuración del servicio en Render

- **Runtime:** Python 3
- **Build command:** `pip install -r requirements.txt`
- **Start command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`

---

## 🖥️ Desarrollo local

```bash
# 1. Crear entorno virtual
python -m venv venv
source venv/bin/activate   # Linux/Mac
venv\Scripts\activate      # Windows

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Configurar variables de entorno
cp .env.example .env
# Editar .env con tus datos reales

# 4. Iniciar la API
uvicorn main:app --reload
```

---

## 🔄 Sincronización Local → Neon

```bash
# Sincronizar una vez
python sync_to_neon.py

# Sincronizar automáticamente cada 5 minutos
python sync_to_neon.py --watch

# Sincronizar cada N minutos
python sync_to_neon.py --watch --interval 10
```

---

## 📡 Endpoints

| Método | Ruta                        | Descripción                       |
|--------|-----------------------------|-----------------------------------|
| GET    | `/`                         | Página de estado de la API        |
| GET    | `/api/deuda/{cedula}`       | Consulta saldo de un cliente      |
| GET    | `/api/qr/{cedula}`          | Genera imagen QR para el cliente  |
| GET    | `/consulta`                 | Frontend HTML (landing)           |
| GET    | `/consulta/{cedula}`        | Frontend HTML con cédula pre-cargada |
| GET    | `/docs`                     | Documentación Swagger interactiva |

---

## ⚠️ Seguridad

- **Nunca subas el archivo `.env`** al repositorio. Está incluido en `.gitignore`.
- Usa siempre `.env.example` como referencia.
- En Render, configura `NEON_DATABASE_URL` directamente en las variables de entorno del servicio.