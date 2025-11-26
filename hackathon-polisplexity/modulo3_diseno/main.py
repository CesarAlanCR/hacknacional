from fastapi import FastAPI, HTTPException
from pymongo import MongoClient
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pymongo import MongoClient, errors
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
import logging
import os
import time
from bson import ObjectId
from typing import Any, Dict, Optional


app = FastAPI(title="Módulo Diseño - Generador PDF (robusto)")


# Logging
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s %(levelname)s %(message)s')
logger = logging.getLogger("modulo_diseno")


# Configurable Mongo URI por entorno, con fallback a un valor por defecto razonable
MONGO_URI = os.getenv("MONGO_URI", "mongodb://admin:polisplexity2025@mongodb:27017/")


def create_mongo_client(uri: str, retries: int = 3, delay: float = 1.0) -> Optional[MongoClient]:
    """Intentar crear y verificar un cliente MongoDB con reintentos."""
    for attempt in range(1, retries + 1):
        try:
            client = MongoClient(uri, serverSelectionTimeoutMS=3000)
            client.admin.command('ping')
            logger.debug("Conectado a MongoDB (ping OK) en intento %d", attempt)
            return client
        except Exception as e:
            logger.warning("Fallo al conectar a MongoDB en intento %d: %s", attempt, e)
            time.sleep(delay)
    logger.error("No se pudo conectar a MongoDB tras %d intentos", retries)
    return None


def sanitize(obj: Any) -> Any:
    """Convierte tipos no-serializables (ObjectId) a formas serializables para JSON/logging."""
    if isinstance(obj, dict):
        return {k: sanitize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [sanitize(i) for i in obj]
    if isinstance(obj, ObjectId):
        return str(obj)
    return obj


def recursive_find(document: Any, keys: list[str]) -> Any:
    """Busca recursivamente por cualquiera de las claves en `keys` dentro de `document`.

    Devuelve el primer valor no-nulo encontrado o None.
    """
    if document is None:
        return None
    if isinstance(document, dict):
        # Búsqueda por claves al mismo nivel
        for k in keys:
            if k in document and document[k] is not None:
                return document[k]
        # Recurse into values
        for v in document.values():
            found = recursive_find(v, keys)
            if found is not None:
                return found
    elif isinstance(document, list):
        for item in document:
            found = recursive_find(item, keys)
            if found is not None:
                return found
    return None


@app.get("/")
def read_root():
    return {"modulo": "Modulo de diseño (PDF) activo - robusto"}


@app.post("/generar-pdf")
def generar_pdf() -> JSONResponse:
    """Genera un PDF a partir del último documento de la colección `esg_reports`.

    Comportamiento robusto:
    - Intenta conectar a la DB y prueba primero `polisplexity-db`, luego `polisplexity_db`.
    - Registra (logging) el documento completo encontrado.
    - Extrae emisiones y region buscando en varios nombres posibles.
    - Genera siempre un PDF (incluso si no hay datos) y devuelve JSON con `ok: true` y los datos extraídos.
    """
    client = create_mongo_client(MONGO_URI)

    last_doc_raw = None
    db_used = None

    if client:
        # Intentar primero la base con guión medio, luego con guión bajo
        for db_name in ("polisplexity-db", "polisplexity_db"):
            try:
                db = client.get_database(db_name)
                coll = db.get_collection("esg_reports")
                last_doc_raw = coll.find_one(sort=[("_id", -1)])
                if last_doc_raw is not None:
                    db_used = db_name
                    break
            except errors.PyMongoError as e:
                logger.warning("Error consultando '%s': %s", db_name, e)

    # Registrar el documento encontrado (incluso si None)
    logger.debug("Último documento RAW encontrado (sin sanitizar): %s", repr(last_doc_raw))

    # Sanitizar para inclusión en JSON/logs
    last_doc = sanitize(last_doc_raw) if last_doc_raw is not None else None
    logger.debug("Último documento SANITIZADO: %s (db: %s)", last_doc, db_used)

    # 'Detective' para emisiones y región
    emission_keys = ["emisiones", "emisiones_kg", "emisiones_calculadas", "total_emissions_kg", "emissions", "emissions_kg"]
    region_keys = ["region", "region_detectada", "region_detected", "region_name", "regionName"]

    emisiones_val = recursive_find(last_doc_raw, emission_keys)
    region_val = recursive_find(last_doc_raw, region_keys)

    # Defaults: emissions -> '0' as string/number, region -> 'Desconocida'
    if emisiones_val is None:
        emisiones_val = 0
    if region_val is None:
        region_val = "Desconocida"

    # Asegurar formato legible
    try:
        emisiones_display = f"{float(emisiones_val)} kg CO2" if emisiones_val != "" else "0 kg CO2"
    except Exception:
        emisiones_display = f"{emisiones_val}"

    region_display = str(region_val)

    # Preparar ruta de salida
    out_file = os.path.abspath(os.path.join(os.getcwd(), "reporte_generado.pdf"))

    # Generar PDF siempre — si falla la versión completa, generar fallback mínimo
    def _render_pdf(path: str, emissions_text: str, region_text: str, raw_doc: Optional[Any]):
        try:
            c = canvas.Canvas(path, pagesize=A4)
            width, height = A4

            # Página 1 - Certificado
            c.setFont("Helvetica-Bold", 28)
            c.setFillColor(colors.darkgreen)
            c.drawCentredString(width / 2, height - 100, "Certificado ASG")

            c.setFont("Helvetica-Bold", 30)
            c.setFillColor(colors.black)
            c.drawCentredString(width / 2, height - 180, emissions_text)
            c.setFont("Helvetica", 16)
            c.drawCentredString(width / 2, height - 220, f"Región: {region_text}")

            c.setStrokeColor(colors.black)
            c.setLineWidth(1)
            c.line(80, 120, 300, 120)
            c.setFont("Helvetica", 12)
            c.drawString(80, 100, "Director de Sostenibilidad")

            # Página 2 - Meta/información del documento
            c.showPage()
            c.setFont("Helvetica-Bold", 16)
            c.drawString(80, height - 100, "Datos extraídos (sanitizados):")

            # Escribir el raw_doc (limitado) para depuración
            summary = str(sanitize(raw_doc)) if raw_doc is not None else "<no document>"
            # Limitar longitud para no romper el PDF
            max_len = 4000
            if len(summary) > max_len:
                summary = summary[:max_len] + "... (truncated)"

            text_obj = c.beginText(80, height - 140)
            text_obj.setFont("Helvetica", 10)
            for line in summary.splitlines():
                text_obj.textLine(line)

            c.drawText(text_obj)
            c.save()
            return True, None
        except Exception as e:
            logger.exception("Error al generar PDF completo: %s", e)
            # Intentar fallback mínimo
            try:
                c = canvas.Canvas(path, pagesize=A4)
                width, height = A4
                c.setFont("Helvetica-Bold", 18)
                c.drawString(80, height - 100, "Reporte (fallback)")
                c.setFont("Helvetica", 12)
                c.drawString(80, height - 140, f"Emisiones: {emissions_text}")
                c.drawString(80, height - 160, f"Región: {region_text}")
                c.save()
                return True, f"fallback: {e}"
            except Exception as e2:
                logger.exception("Error al generar PDF de fallback: %s", e2)
                return False, str(e2)

    ok_pdf, pdf_err = _render_pdf(out_file, emisiones_display, region_display, last_doc_raw)

    response_content: Dict[str, Any] = {
        "ok": True,
        "file": os.path.basename(out_file),
        "db_used": db_used,
        "extracted": {
            "emisiones_raw": emisiones_val,
            "emisiones_display": emisiones_display,
            "region_raw": region_val,
            "region_display": region_display,
        },
        "sanitized_last_document": last_doc,
    }

    if not ok_pdf:
        response_content["pdf_error"] = pdf_err or "unknown"

    # Siempre devolver 200 con ok: true (según requerimiento)
    return JSONResponse(status_code=200, content=response_content)
