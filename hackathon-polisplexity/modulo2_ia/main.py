from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

# Modelo de datos que Leo te enviará desde n8n
class CarbonRequest(BaseModel):
    kwh_consumidos: float
    region: str  # Ej: "Norte", "Sur", "Central"

# Factores de emisión simulados (CENACE 2024 aprox)
FACTORES_EMISION = {
    "norte": 0.450,  # kg CO2e por kWh
    "sur": 0.400,
    "central": 0.500,
    "baja_california": 0.420
}

@app.post("/calcular-huella")
def calcular_huella(datos: CarbonRequest):
    region_norm = datos.region.lower().strip()
    
    # Validación simple
    if region_norm not in FACTORES_EMISION:
        # Si no encuentra la región, usa un promedio nacional por defecto
        factor = 0.480
        region_usada = "promedio_nacional"
    else:
        factor = FACTORES_EMISION[region_norm]
        region_usada = region_norm

    # Fórmula del PDF: Emisiones = Actividad * Factor
    total_co2_kg = datos.kwh_consumidos * factor

    return {
        "status": "success",
        "region_detectada": region_usada,
        "factor_aplicado": factor,
        "total_emisiones_kg": round(total_co2_kg, 2),
        "mensaje": f"Tu consumo generó {round(total_co2_kg, 2)} kg de CO2"
    }