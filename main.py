from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
import psycopg2
import psycopg2.extras
import os
from dotenv import load_dotenv
from datetime import date
import qrcode
import io
from fastapi.responses import StreamingResponse

load_dotenv()

app = FastAPI(
    title="API de Consulta de Deudas",
    description="Consulta el saldo de deuda de clientes por número de documento",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db_connection():
    # En producción (Render) usa NEON_DATABASE_URL
    # En local usa las variables individuales del .env
    neon_url = os.getenv("NEON_DATABASE_URL")
    if neon_url:
        return psycopg2.connect(neon_url, cursor_factory=psycopg2.extras.RealDictCursor)
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        database=os.getenv("DB_NAME", "ventas"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
        cursor_factory=psycopg2.extras.RealDictCursor
    )


# ─────────────────────────────────────────────
#  ENDPOINT PRINCIPAL: consulta de deuda
# ─────────────────────────────────────────────
@app.get("/api/deuda/{document_number}")
def consultar_deuda(document_number: str):
    """
    Retorna el resumen de deuda de un cliente por número de documento (DNI / Cédula).
    Busca en customers + debt_accounts con un solo JOIN.
    """
    try:
        conn = get_db_connection()
        cur  = conn.cursor()

        # ── JOIN customers ↔ debt_accounts ────────────────────────────────
        cur.execute("""
            SELECT
                c.id                  AS customer_id,
                c.name,
                c.document_type,
                c.document_number,
                c.phone,
                c.email,
                c.address,
                da.id                 AS debt_account_id,
                da.balance_usd,
                da.balance_bs,
                da.status,
                da.last_activity_at,
                da.last_paid_at
            FROM customers c
            JOIN debt_accounts da ON da.customer_id = c.id
            WHERE c.document_number = %s
        """, (document_number,))

        row = cur.fetchone()
        cur.close()
        conn.close()

        if not row:
            raise HTTPException(status_code=404, detail="Cliente no encontrado")

        tiene_deuda = float(row["balance_usd"]) > 0 or float(row["balance_bs"]) > 0

        return {
            "cliente": {
                "id":              row["customer_id"],
                "name":            row["name"],
                "document_type":   row["document_type"],
                "document_number": row["document_number"],
                "phone":           row["phone"],
                "email":           row["email"],
                "address":         row["address"],
            },
            "deuda": {
                "debt_account_id":  row["debt_account_id"],
                "balance_usd":      float(row["balance_usd"]),
                "balance_bs":       float(row["balance_bs"]),
                "status":           row["status"],
                "tiene_deuda":      tiene_deuda,
                "last_activity_at": str(row["last_activity_at"]) if row["last_activity_at"] else None,
                "last_paid_at":     str(row["last_paid_at"])     if row["last_paid_at"]     else None,
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error de base de datos: {str(e)}")


# ─────────────────────────────────────────────
#  ENDPOINT: generar QR para un cliente
# ─────────────────────────────────────────────
@app.get("/api/qr/{document_number}")
def generar_qr(document_number: str, base_url: str = "http://localhost:8000"):
    """
    Genera y devuelve la imagen QR que apunta a la página de consulta del cliente.
    """
    url = f"{base_url}/consulta/{document_number}"
    img = qrcode.make(url)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return StreamingResponse(buf, media_type="image/png",
                             headers={"Content-Disposition": f"inline; filename=qr_{document_number}.png"})


# ─────────────────────────────────────────────
#  PÁGINA WEB: consulta de deuda del cliente
# ─────────────────────────────────────────────
# ─────────────────────────────────────────────
#  PÁGINA WEB: landing del QR (sin parámetro)
# ─────────────────────────────────────────────
@app.get("/consulta", response_class=HTMLResponse)
def pagina_consulta_home():
    with open("static/consulta.html", "r", encoding="utf-8") as f:
        return f.read()

@app.get("/consulta/{document_number}", response_class=HTMLResponse)
def pagina_consulta(document_number: str):
    with open("static/consulta.html", "r", encoding="utf-8") as f:
        return f.read()


@app.get("/", response_class=HTMLResponse)
def root():
    return """
    <html><body style="font-family:sans-serif;padding:40px">
    <h2>✅ API de Deudas activa</h2>
    <ul>
      <li><a href="/docs">📖 Documentación interactiva (Swagger)</a></li>
      <li><a href="/api/deuda/12345678">🔍 Ejemplo: consulta DNI 12345678</a></li>
      <li><a href="/api/qr/12345678?base_url=http://localhost:8000">📷 Ejemplo: QR para DNI 12345678</a></li>
    </ul>
    </body></html>
    """

# Sirve archivos estáticos (CSS, JS)
app.mount("/static", StaticFiles(directory="static"), name="static")