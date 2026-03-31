"""
APIs de Entrenamiento - FastAPI Application
============================================
Cuatro APIs para ejercicios de entrenamiento con IA.
Ejecutar: python apis.py
"""

import random
from datetime import date, datetime, timedelta
from typing import List, Optional

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
import uvicorn

# ---------------------------------------------------------------------------
# Seed para reproducibilidad
# ---------------------------------------------------------------------------
random.seed(42)

# ---------------------------------------------------------------------------
# FastAPI App
# ---------------------------------------------------------------------------
app = FastAPI(
    title="APIs de Entrenamiento",
    description="Cuatro APIs para ejercicios de entrenamiento con agentes de IA.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Pydantic Models
# ---------------------------------------------------------------------------

# --- CRM ---
class ContactoBase(BaseModel):
    nombre: str
    email: str
    telefono: str
    empresa: str
    monto: float
    etapa: str = Field(..., pattern="^(prospecto|calificado|propuesta|ganado|perdido)$")

class Contacto(ContactoBase):
    id: int

class ContactoCrear(ContactoBase):
    pass

class ContactoActualizar(BaseModel):
    nombre: Optional[str] = None
    email: Optional[str] = None
    telefono: Optional[str] = None
    empresa: Optional[str] = None
    monto: Optional[float] = None
    etapa: Optional[str] = None

# --- Metricas ---
class Metrica(BaseModel):
    id: int
    periodo: str
    mrr: float
    tasa_abandono: float
    usuarios_activos: int
    nps: int

class MetricaCrear(BaseModel):
    periodo: str
    mrr: float
    tasa_abandono: float
    usuarios_activos: int
    nps: int

# --- Conocimiento ---
class Documento(BaseModel):
    id: int
    titulo: str
    categoria: str
    contenido: str
    etiquetas: List[str]

class BusquedaQuery(BaseModel):
    consulta: str

# --- Ventas ---
class VentaBase(BaseModel):
    cliente: str
    producto: str
    monto: float
    estado: str = Field(..., pattern="^(prospeccion|negociacion|propuesta|ganada|perdida)$")
    vendedor: str

class Venta(VentaBase):
    id: int

class VentaCrear(VentaBase):
    pass

class VentaActualizarEstado(BaseModel):
    estado: str = Field(..., pattern="^(prospeccion|negociacion|propuesta|ganada|perdida)$")

# ---------------------------------------------------------------------------
# Seed data helpers
# ---------------------------------------------------------------------------

def _random_date_2025():
    start = date(2025, 1, 1)
    offset = random.randint(0, 364)
    return (start + timedelta(days=offset)).isoformat()

def _random_colombian_phone():
    prefix = random.choice(["300", "301", "302", "310", "311", "312", "313", "314", "315", "316", "317", "318", "319", "320", "321", "322", "323", "324", "325", "350", "351"])
    number = random.randint(1000000, 9999999)
    return f"+57 {prefix} {number:07d}"[:16]

# ---------------------------------------------------------------------------
# Seed: CRM Contactos
# ---------------------------------------------------------------------------
_nombres = [
    "Alejandro Martinez", "Sofia Hernandez", "Carlos Rodriguez", "Valentina Lopez",
    "Diego Garcia", "Camila Sanchez", "Fernando Ramirez", "Isabella Torres",
    "Ricardo Flores", "Mariana Diaz", "Andres Morales", "Lucia Castillo",
    "Javier Ortiz", "Daniela Gutierrez", "Roberto Mendoza", "Paula Vargas",
    "Miguel Reyes", "Ana Jimenez", "Eduardo Ruiz", "Laura Romero",
    "Gabriel Herrera", "Carmen Medina", "Oscar Aguilar", "Elena Castro",
    "Santiago Pena", "Patricia Vega", "Luis Navarro", "Renata Guerrero",
    "Victor Campos", "Monica Delgado",
]

_empresas = [
    "TechNova Solutions", "Grupo Avante", "DataPulse AI", "Cloudbridge MX",
    "Nexus Digital", "Fincore Capital", "GreenVolt Energy", "MedTech Global",
    "Urbanova Inmobiliaria", "AgroSmart Technologies", "LogiTrack Systems",
    "EduSpark Platform", "RetailPro Commerce", "Sinergia Consulting",
    "CyberShield Security", "BlueSea Logistics", "Nova Health", "Altavista Partners",
    "Infraestructura Titan", "FoodChain Express",
]

_etapas = ["prospecto", "calificado", "propuesta", "ganado", "perdido"]

contactos_db: List[dict] = []
for i in range(30):
    contactos_db.append({
        "id": i + 1,
        "nombre": _nombres[i],
        "email": _nombres[i].lower().replace(" ", ".") + "@" + _empresas[i % len(_empresas)].lower().replace(" ", "").replace(".", "") + ".com",
        "telefono": _random_colombian_phone(),
        "empresa": _empresas[i % len(_empresas)],
        "monto": round(random.uniform(5000, 250000), 2),
        "etapa": random.choice(_etapas),
    })

_contacto_id_counter = len(contactos_db)

# ---------------------------------------------------------------------------
# Seed: Metricas
# ---------------------------------------------------------------------------
metricas_db: List[dict] = []
base_mrr = 45000.0
base_active = 1200
base_nps = 42

for month_idx in range(12):
    growth = 1 + random.uniform(0.03, 0.055)
    base_mrr *= growth
    churn = round(random.uniform(2.0, 8.0), 2)
    new_users = random.randint(40, 120)
    churned = int(base_active * churn / 100)
    base_active = base_active - churned + new_users
    base_nps = max(20, min(80, base_nps + random.randint(-5, 7)))

    metricas_db.append({
        "id": month_idx + 1,
        "periodo": f"2025-{month_idx + 1:02d}",
        "mrr": round(base_mrr, 2),
        "tasa_abandono": churn,
        "usuarios_activos": base_active,
        "nps": base_nps,
    })

_metrica_id_counter = len(metricas_db)

# ---------------------------------------------------------------------------
# Seed: Base de Conocimiento
# ---------------------------------------------------------------------------
conocimiento_db: List[dict] = [
    {
        "id": 1,
        "titulo": "Resumen del Pitch Deck",
        "categoria": "Ventas",
        "contenido": (
            "Nuestra empresa, TechNova Solutions, nacio en 2019 con la mision de democratizar el acceso a herramientas "
            "de inteligencia artificial para empresas medianas en America Latina. Identificamos que el 78% de las PyMEs "
            "de la region carecen de soluciones tecnologicas adecuadas para competir en mercados globales. Nuestra "
            "plataforma ofrece automatizacion inteligente, analisis predictivo y asistentes conversacionales que se "
            "integran con los sistemas existentes del cliente en menos de 48 horas.\n\n"
            "Nuestro modelo de negocio se basa en suscripciones SaaS con tres niveles: Starter ($299/mes), Professional "
            "($899/mes) y Enterprise ($2,499/mes). El ingreso recurrente mensual (MRR) actual es de $85,000 con un "
            "margen bruto del 82%. La relacion LTV/CAC es de 4.2x, superando el benchmark de la industria de 3x. "
            "Buscamos una ronda Serie A de $5 millones para expandir el equipo de ventas y entrar en el mercado brasileno."
        ),
        "etiquetas": ["pitch", "inversores", "ventas", "estrategia"],
    },
    {
        "id": 2,
        "titulo": "Terminos de Servicio",
        "categoria": "Legal",
        "contenido": (
            "Los presentes Terminos de Servicio regulan el acceso y uso de la plataforma TechNova Solutions y todos "
            "sus servicios asociados. Al registrarse o utilizar nuestros servicios, el usuario acepta estos terminos "
            "en su totalidad. La plataforma se ofrece bajo un modelo de suscripcion mensual o anual, y el acceso "
            "se activa una vez confirmado el pago correspondiente.\n\n"
            "TechNova se compromete a mantener una disponibilidad del servicio del 99.5% mensual. En caso de "
            "incumplimiento del SLA, el cliente tendra derecho a un credito proporcional al tiempo de inactividad. "
            "La cancelacion del servicio puede realizarse en cualquier momento. Los contratos anuales pueden cancelarse "
            "con 30 dias de anticipacion al vencimiento."
        ),
        "etiquetas": ["legal", "terminos", "contrato", "SLA"],
    },
    {
        "id": 3,
        "titulo": "Playbook de Onboarding",
        "categoria": "Operaciones",
        "contenido": (
            "El proceso de onboarding de nuevos clientes consta de cuatro fases que se completan en 14 dias habiles. "
            "Fase 1 (Dia 1-2): Bienvenida y configuracion inicial. Fase 2 (Dia 3-5): Integracion tecnica con los "
            "sistemas existentes del cliente (CRM, ERP, herramientas de comunicacion). Fase 3 (Dia 6-10): Capacitacion "
            "y adopcion con tres sesiones de entrenamiento. Fase 4 (Dia 11-14): Validacion y go-live. La meta es "
            "alcanzar un 80% de adopcion del equipo en los primeros 30 dias."
        ),
        "etiquetas": ["onboarding", "implementacion", "clientes", "proceso"],
    },
    {
        "id": 4,
        "titulo": "Sales Playbook",
        "categoria": "Ventas",
        "contenido": (
            "El ciclo de ventas promedio es de 45 dias para planes Professional y 90 dias para Enterprise. "
            "El proceso sigue la metodologia MEDDIC adaptada al mercado latinoamericano. Etapa 1 - Prospeccion: "
            "generar 40 leads calificados por vendedor por mes. Etapa 2 - Descubrimiento: calificar usando BANT. "
            "Etapa 3 - Demo y Propuesta: enviar dentro de 48 horas, incluir tres opciones de precio. "
            "Etapa 4 - Negociacion y Cierre: descuento 15% anual, 20% pago anticipado. Comisiones: 10% ACV nuevos, 5% upsell."
        ),
        "etiquetas": ["ventas", "proceso", "MEDDIC", "comisiones"],
    },
    {
        "id": 5,
        "titulo": "Preguntas Frecuentes (FAQ)",
        "categoria": "Soporte",
        "contenido": (
            "Como inicio sesion? Al crear su cuenta recibira un correo con enlace de activacion. "
            "Metodos de pago: tarjetas Visa/Mastercard/Amex, transferencia bancaria (SPEI/PSE), facturacion directa enterprise. "
            "Exportacion de datos: CSV, JSON o Excel desde el panel de administracion. "
            "Soporte: Starter=email 24h, Professional=chat 4h + CSM, Enterprise=telefono 24/7 + CSM senior."
        ),
        "etiquetas": ["FAQ", "soporte", "pagos", "acceso"],
    },
    {
        "id": 6,
        "titulo": "Politica de Reembolsos",
        "categoria": "Legal",
        "contenido": (
            "Garantia de satisfaccion de 30 dias para todos los planes nuevos. Reembolso completo sin preguntas "
            "durante los primeros 30 dias. Despues del periodo de garantia no hay reembolsos por periodos parciales. "
            "Contratos anuales: reembolso prorrateado con penalizacion del 20%, notificar con 30 dias de anticipacion. "
            "Proceso: 10 dias habiles tarjetas, 15 dias habiles transferencias."
        ),
        "etiquetas": ["reembolsos", "legal", "facturacion", "garantia"],
    },
    {
        "id": 7,
        "titulo": "Guia de Producto",
        "categoria": "Producto",
        "contenido": (
            "La plataforma TechNova tiene cuatro modulos: Automatizacion (flujos drag-and-drop, 150+ plantillas), "
            "Analitica (dashboard en tiempo real, 30+ metricas, modelos predictivos de churn y forecasting), "
            "Asistente IA (chatbot multilingue integrado con WhatsApp, Messenger, Slack), "
            "Integraciones (API REST, webhooks, conectores nativos Salesforce/HubSpot/SAP/Stripe)."
        ),
        "etiquetas": ["producto", "funcionalidades", "modulos", "IA"],
    },
    {
        "id": 8,
        "titulo": "Cultura y Valores",
        "categoria": "Recursos Humanos",
        "contenido": (
            "Cinco valores: 1) Impacto sobre actividad - medimos resultados, no horas. 85% remoto. "
            "2) Transparencia radical - finanzas abiertas, decisiones documentadas. "
            "3) Aprendizaje continuo - $2,000 USD/ano educacion, tech talks semanales. "
            "4) Cliente obsesion - todos dedican 4h/mes a interaccion directa con clientes. "
            "5) Diversidad - 52% liderazgo mujeres, 8 nacionalidades."
        ),
        "etiquetas": ["cultura", "valores", "RRHH", "remoto"],
    },
]

# ---------------------------------------------------------------------------
# Seed: Ventas / Pipeline
# ---------------------------------------------------------------------------
_productos = [
    "Plan Starter", "Plan Professional", "Plan Enterprise",
    "Modulo Analitica", "Modulo Automatizacion", "Modulo IA",
]

_vendedores = [
    "Ana Jimenez", "Miguel Reyes", "Laura Romero", "Gabriel Herrera",
    "Oscar Aguilar", "Patricia Vega",
]

_estados_venta = ["prospeccion", "negociacion", "propuesta", "ganada", "perdida"]

ventas_db: List[dict] = []
for i in range(25):
    ventas_db.append({
        "id": i + 1,
        "cliente": random.choice(_nombres),
        "producto": random.choice(_productos),
        "monto": round(random.uniform(3000, 150000), 2),
        "estado": random.choice(_estados_venta),
        "vendedor": random.choice(_vendedores),
    })

_venta_id_counter = len(ventas_db)

# ---------------------------------------------------------------------------
# Root endpoint
# ---------------------------------------------------------------------------
@app.get("/", tags=["General"])
async def root():
    return {
        "mensaje": "Bienvenido a las APIs de Entrenamiento de TechNova Solutions",
        "version": "1.0.0",
        "apis_disponibles": [
            {"grupo": "CRM", "prefijo": "/crm", "descripcion": "Contactos y pipeline"},
            {"grupo": "Metricas", "prefijo": "/metricas", "descripcion": "KPIs mensuales"},
            {"grupo": "Conocimiento", "prefijo": "/conocimiento", "descripcion": "Documentos internos y busqueda"},
            {"grupo": "Ventas", "prefijo": "/ventas", "descripcion": "Oportunidades de venta"},
        ],
    }

# ===========================================================================
# CRM API
# ===========================================================================

@app.get("/crm/contactos", response_model=List[Contacto], tags=["CRM"])
async def listar_contactos():
    return contactos_db

@app.get("/crm/contactos/{contacto_id}", response_model=Contacto, tags=["CRM"])
async def obtener_contacto(contacto_id: int):
    for c in contactos_db:
        if c["id"] == contacto_id:
            return c
    raise HTTPException(status_code=404, detail=f"Contacto {contacto_id} no encontrado")

@app.post("/crm/contactos", response_model=Contacto, status_code=201, tags=["CRM"])
async def crear_contacto(contacto: ContactoCrear):
    global _contacto_id_counter
    _contacto_id_counter += 1
    new = contacto.model_dump()
    new["id"] = _contacto_id_counter
    contactos_db.append(new)
    return new

@app.put("/crm/contactos/{contacto_id}", response_model=Contacto, tags=["CRM"])
async def actualizar_contacto(contacto_id: int, datos: ContactoActualizar):
    for c in contactos_db:
        if c["id"] == contacto_id:
            for k, v in datos.model_dump(exclude_unset=True).items():
                c[k] = v
            return c
    raise HTTPException(status_code=404, detail=f"Contacto {contacto_id} no encontrado")

# ===========================================================================
# Metricas API
# ===========================================================================

@app.get("/metricas", response_model=List[Metrica], tags=["Metricas"])
async def listar_metricas():
    return metricas_db

@app.get("/metricas/ultima", response_model=Metrica, tags=["Metricas"])
async def obtener_ultima_metrica():
    if not metricas_db:
        raise HTTPException(status_code=404, detail="No hay metricas disponibles")
    return metricas_db[-1]

@app.post("/metricas", response_model=Metrica, status_code=201, tags=["Metricas"])
async def crear_metrica(metrica: MetricaCrear):
    global _metrica_id_counter
    _metrica_id_counter += 1
    new = metrica.model_dump()
    new["id"] = _metrica_id_counter
    metricas_db.append(new)
    return new

# ===========================================================================
# Conocimiento API
# ===========================================================================

@app.get("/conocimiento/documentos", response_model=List[Documento], tags=["Conocimiento"])
async def listar_documentos():
    return conocimiento_db

@app.get("/conocimiento/documentos/{doc_id}", response_model=Documento, tags=["Conocimiento"])
async def obtener_documento(doc_id: int):
    for d in conocimiento_db:
        if d["id"] == doc_id:
            return d
    raise HTTPException(status_code=404, detail=f"Documento {doc_id} no encontrado")

@app.post("/conocimiento/buscar", tags=["Conocimiento"])
async def buscar_documentos(query: BusquedaQuery):
    q = query.consulta.lower()
    results = []
    for d in conocimiento_db:
        searchable = f"{d['titulo']} {d['contenido']} {' '.join(d['etiquetas'])}".lower()
        if q in searchable:
            score = searchable.count(q)
            results.append({"documento": d, "relevancia": score})
    results.sort(key=lambda x: x["relevancia"], reverse=True)
    return {"consulta": query.consulta, "resultados": len(results), "documentos": results}

# ===========================================================================
# Ventas API
# ===========================================================================

@app.get("/ventas", response_model=List[Venta], tags=["Ventas"])
async def listar_ventas():
    return ventas_db

@app.get("/ventas/{venta_id}", response_model=Venta, tags=["Ventas"])
async def obtener_venta(venta_id: int):
    for o in ventas_db:
        if o["id"] == venta_id:
            return o
    raise HTTPException(status_code=404, detail=f"Venta {venta_id} no encontrada")

@app.post("/ventas", response_model=Venta, status_code=201, tags=["Ventas"])
async def crear_venta(venta: VentaCrear):
    global _venta_id_counter
    _venta_id_counter += 1
    new = venta.model_dump()
    new["id"] = _venta_id_counter
    ventas_db.append(new)
    return new

@app.put("/ventas/{venta_id}/estado", response_model=Venta, tags=["Ventas"])
async def actualizar_estado_venta(venta_id: int, datos: VentaActualizarEstado):
    for o in ventas_db:
        if o["id"] == venta_id:
            o["estado"] = datos.estado
            return o
    raise HTTPException(status_code=404, detail=f"Venta {venta_id} no encontrada")

# ===========================================================================
# Webhook Tester
# ===========================================================================

class WebhookPayload(BaseModel):
    webhook_url: str
    monto: float

WEBHOOK_HTML = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Webhook Tester — TechNova Solutions</title>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
         background: #f5f7fa; color: #3b4151; min-height: 100vh;
         display: flex; align-items: center; justify-content: center; }
  .card { background: #fff; border-radius: 12px; box-shadow: 0 4px 24px rgba(0,0,0,.08);
          padding: 40px; width: 100%; max-width: 520px; }
  .card h1 { font-size: 22px; margin-bottom: 4px; }
  .card .subtitle { color: #888; font-size: 14px; margin-bottom: 28px; }
  .back { display: inline-block; margin-bottom: 16px; color: #61affe; text-decoration: none;
          font-size: 13px; }
  .back:hover { text-decoration: underline; }
  label { display: block; font-size: 13px; font-weight: 600; color: #555;
          margin-bottom: 6px; text-transform: uppercase; letter-spacing: .4px; }
  input { width: 100%; padding: 10px 14px; border: 1px solid #ddd; border-radius: 8px;
          font-size: 15px; margin-bottom: 20px; transition: border-color .15s; }
  input:focus { outline: none; border-color: #61affe; box-shadow: 0 0 0 3px rgba(97,175,254,.15); }
  button { width: 100%; padding: 12px; background: #49cc90; color: #fff; border: none;
           border-radius: 8px; font-size: 15px; font-weight: 600; cursor: pointer;
           transition: background .15s; }
  button:hover { background: #3bb97d; }
  button:disabled { background: #ccc; cursor: not-allowed; }
  .result { margin-top: 20px; padding: 16px; border-radius: 8px; font-size: 13px;
            font-family: 'SFMono-Regular', Consolas, monospace; white-space: pre-wrap;
            word-break: break-all; display: none; }
  .result.success { display: block; background: #d1fae5; color: #065f46; border: 1px solid #a7f3d0; }
  .result.error { display: block; background: #fee2e2; color: #991b1b; border: 1px solid #fecaca; }
  .info { margin-top: 24px; padding: 16px; background: #f0f4ff; border-radius: 8px;
          font-size: 13px; color: #555; line-height: 1.6; }
  .info code { background: #e0e7ff; padding: 2px 6px; border-radius: 4px; font-size: 12px; }
</style>
</head>
<body>
<div class="card">
  <a href="/dashboard" class="back">&larr; Volver al Dashboard</a>
  <h1>Webhook Tester</h1>
  <p class="subtitle">Envia un pago de prueba a tu webhook para verificar tu flujo</p>

  <form id="webhook-form">
    <label for="url">Webhook URL</label>
    <input type="url" id="url" name="url" placeholder="https://tu-servicio.com/webhook" required>

    <label for="monto">Monto (USD)</label>
    <input type="number" id="monto" name="monto" step="0.01" min="0.01" value="1500.00" required>

    <button type="submit" id="btn">Enviar Webhook</button>
  </form>

  <div class="result" id="result"></div>

  <div class="info">
    <strong>Payload que se envia (POST JSON):</strong><br><br>
    <code>{<br>
    &nbsp;&nbsp;"evento": "pago.completado",<br>
    &nbsp;&nbsp;"monto": 1500.00,<br>
    &nbsp;&nbsp;"moneda": "USD",<br>
    &nbsp;&nbsp;"referencia": "TN-...",<br>
    &nbsp;&nbsp;"timestamp": "2026-03-18T..."<br>
    }</code>
  </div>
</div>

<script>
const form = document.getElementById('webhook-form');
const btn = document.getElementById('btn');
const result = document.getElementById('result');

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  btn.disabled = true;
  btn.textContent = 'Enviando...';
  result.className = 'result';
  result.style.display = 'none';

  try {
    const res = await fetch('/webhook/enviar', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        webhook_url: document.getElementById('url').value,
        monto: parseFloat(document.getElementById('monto').value)
      })
    });
    const data = await res.json();
    if (res.ok) {
      result.className = 'result success';
      result.textContent = 'OK — Webhook enviado exitosamente\\n\\nRespuesta: ' + JSON.stringify(data, null, 2);
    } else {
      result.className = 'result error';
      result.textContent = 'Error: ' + (data.detail || JSON.stringify(data));
    }
  } catch(err) {
    result.className = 'result error';
    result.textContent = 'Error de red: ' + err.message;
  }
  btn.disabled = false;
  btn.textContent = 'Enviar Webhook';
});
</script>
</body>
</html>"""


@app.get("/webhook", response_class=HTMLResponse, include_in_schema=False)
async def webhook_page():
    return WEBHOOK_HTML


@app.post("/webhook/enviar", tags=["Webhook"])
async def enviar_webhook(payload: WebhookPayload):
    """Envia un payload de prueba (pago simulado) al webhook URL proporcionado."""
    referencia = f"TN-{random.randint(100000, 999999)}"
    webhook_data = {
        "evento": "pago.completado",
        "monto": payload.monto,
        "moneda": "USD",
        "referencia": referencia,
        "timestamp": datetime.utcnow().isoformat(),
    }
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(payload.webhook_url, json=webhook_data)
        return {
            "status": "enviado",
            "webhook_url": payload.webhook_url,
            "payload_enviado": webhook_data,
            "respuesta_status": resp.status_code,
        }
    except httpx.RequestError as e:
        raise HTTPException(status_code=502, detail=f"No se pudo conectar al webhook: {str(e)}")


# ===========================================================================
# Dashboard
# ===========================================================================

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>APIs de Entrenamiento — TechNova Solutions</title>
<style>
  :root {
    --get: #49cc90; --post: #61affe; --put: #fca130; --delete: #f93e3e;
    --bg: #fafafa; --sidebar-bg: #1b1b1b; --sidebar-text: #ccc;
    --card-bg: #fff; --border: #e0e0e0; --text: #3b4151;
    --heading: #3b4151; --accent: #61affe;
  }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
         color: var(--text); background: var(--bg); display: flex; min-height: 100vh; }

  /* Sidebar */
  nav { width: 240px; background: var(--sidebar-bg); color: var(--sidebar-text);
        position: fixed; top: 0; left: 0; bottom: 0; padding: 24px 0;
        overflow-y: auto; z-index: 10; }
  nav .logo { padding: 0 20px 20px; border-bottom: 1px solid #333; margin-bottom: 16px; }
  nav .logo h2 { color: #fff; font-size: 16px; line-height: 1.3; }
  nav .logo .version { display: inline-block; background: var(--accent); color: #fff;
                       font-size: 11px; padding: 2px 8px; border-radius: 10px; margin-top: 6px; }
  nav a { display: block; padding: 10px 20px; color: var(--sidebar-text);
          text-decoration: none; font-size: 14px; transition: background .15s; }
  nav a:hover, nav a.active { background: #2a2a2a; color: #fff; }
  nav a .nav-dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%;
                   margin-right: 10px; }

  /* Main */
  main { margin-left: 240px; flex: 1; padding: 32px 40px; max-width: 1200px; }

  /* Section */
  section { margin-bottom: 48px; }
  section h2 { font-size: 22px; color: var(--heading); margin-bottom: 4px;
               display: flex; align-items: center; gap: 10px; }
  section h2 .dot { width: 12px; height: 12px; border-radius: 50%; flex-shrink: 0; }
  section .subtitle { color: #888; font-size: 14px; margin-bottom: 20px; }

  /* Endpoints reference */
  .endpoints { margin-bottom: 24px; }
  .endpoints h3 { font-size: 14px; color: #888; text-transform: uppercase; letter-spacing: .5px;
                  margin-bottom: 8px; }
  .ep-list { display: flex; flex-direction: column; gap: 6px; }
  .ep-row { display: flex; align-items: center; gap: 10px; padding: 8px 12px;
            background: var(--card-bg); border: 1px solid var(--border); border-radius: 6px;
            font-size: 13px; }
  .method-badge { padding: 3px 10px; border-radius: 4px; font-weight: 700;
                  font-size: 11px; text-transform: uppercase; color: #fff; min-width: 50px;
                  text-align: center; }
  .method-badge.get { background: var(--get); }
  .method-badge.post { background: var(--post); }
  .method-badge.put { background: var(--put); }
  .ep-path { font-family: 'SFMono-Regular', Consolas, monospace; font-weight: 600; }
  .ep-desc { color: #888; margin-left: auto; }

  /* Data tables */
  .data-section h3 { font-size: 14px; color: #888; text-transform: uppercase;
                     letter-spacing: .5px; margin-bottom: 8px; }
  table { width: 100%; border-collapse: collapse; background: var(--card-bg);
          border: 1px solid var(--border); border-radius: 8px; overflow: hidden;
          font-size: 13px; }
  thead { background: #f7f7f7; }
  th { text-align: left; padding: 10px 14px; font-weight: 600; color: #555;
       font-size: 11px; text-transform: uppercase; letter-spacing: .4px;
       border-bottom: 2px solid var(--border); }
  td { padding: 9px 14px; border-bottom: 1px solid #f0f0f0; }
  tbody tr:nth-child(even) { background: #fafafa; }
  tbody tr:hover { background: #f0f4ff; }

  /* Badges */
  .badge { display: inline-block; padding: 3px 10px; border-radius: 12px;
           font-size: 11px; font-weight: 600; text-transform: capitalize; }
  .badge-prospecto, .badge-prospeccion { background: #e8e8e8; color: #555; }
  .badge-calificado, .badge-negociacion { background: #dbeafe; color: #1e40af; }
  .badge-propuesta { background: #fef3c7; color: #92400e; }
  .badge-ganado, .badge-ganada { background: #d1fae5; color: #065f46; }
  .badge-perdido, .badge-perdida { background: #fee2e2; color: #991b1b; }

  .tag { display: inline-block; padding: 2px 8px; border-radius: 10px;
         font-size: 11px; background: #eef2ff; color: #4338ca; margin: 1px 2px; }

  .monto { font-family: 'SFMono-Regular', Consolas, monospace; font-weight: 500; }

  .loading { color: #999; font-style: italic; padding: 20px; }

  /* Responsive */
  @media (max-width: 800px) {
    nav { width: 100%; position: relative; height: auto; display: flex;
          flex-wrap: wrap; padding: 12px; }
    nav .logo { border-bottom: none; padding-bottom: 8px; width: 100%; }
    nav a { padding: 8px 12px; }
    main { margin-left: 0; padding: 20px; }
  }
</style>
</head>
<body>

<nav>
  <div class="logo">
    <h2>APIs de Entrenamiento</h2>
    <span class="version">v1.0.0</span>
  </div>
  <a href="#crm"><span class="nav-dot" style="background:var(--get)"></span>CRM</a>
  <a href="#metricas"><span class="nav-dot" style="background:var(--post)"></span>M&eacute;tricas</a>
  <a href="#conocimiento"><span class="nav-dot" style="background:var(--put)"></span>Conocimiento</a>
  <a href="#ventas"><span class="nav-dot" style="background:var(--accent)"></span>Ventas</a>
  <a href="/webhook" style="margin-top:12px;"><span class="nav-dot" style="background:var(--get)"></span>Webhook Tester</a>
  <a href="/docs" style="margin-top:auto; border-top:1px solid #333; padding-top:16px; margin-top:24px;">
    <span class="nav-dot" style="background:#888"></span>Swagger Docs &rarr;
  </a>
</nav>

<main>
  <h1 style="font-size:28px; margin-bottom:4px;">APIs de Entrenamiento</h1>
  <p style="color:#888; margin-bottom:36px;">TechNova Solutions &mdash; Panel de datos en vivo</p>

  <!-- CRM -->
  <section id="crm">
    <h2><span class="dot" style="background:var(--get)"></span>CRM</h2>
    <p class="subtitle">Contactos y pipeline de ventas</p>
    <div class="endpoints">
      <h3>Endpoints</h3>
      <div class="ep-list">
        <div class="ep-row"><span class="method-badge get">GET</span><span class="ep-path">/crm/contactos</span><span class="ep-desc">Listar todos los contactos</span></div>
        <div class="ep-row"><span class="method-badge get">GET</span><span class="ep-path">/crm/contactos/{id}</span><span class="ep-desc">Obtener contacto por ID</span></div>
        <div class="ep-row"><span class="method-badge post">POST</span><span class="ep-path">/crm/contactos</span><span class="ep-desc">Crear nuevo contacto</span></div>
        <div class="ep-row"><span class="method-badge put">PUT</span><span class="ep-path">/crm/contactos/{id}</span><span class="ep-desc">Actualizar contacto</span></div>
      </div>
    </div>
    <div class="data-section">
      <h3>Datos en vivo</h3>
      <div id="crm-table"><p class="loading">Cargando contactos&hellip;</p></div>
    </div>
  </section>

  <!-- Metricas -->
  <section id="metricas">
    <h2><span class="dot" style="background:var(--post)"></span>M&eacute;tricas</h2>
    <p class="subtitle">KPIs mensuales de la empresa</p>
    <div class="endpoints">
      <h3>Endpoints</h3>
      <div class="ep-list">
        <div class="ep-row"><span class="method-badge get">GET</span><span class="ep-path">/metricas</span><span class="ep-desc">Listar todas las m&eacute;tricas</span></div>
        <div class="ep-row"><span class="method-badge get">GET</span><span class="ep-path">/metricas/ultima</span><span class="ep-desc">&Uacute;ltima m&eacute;trica</span></div>
        <div class="ep-row"><span class="method-badge post">POST</span><span class="ep-path">/metricas</span><span class="ep-desc">Crear nueva m&eacute;trica</span></div>
      </div>
    </div>
    <div class="data-section">
      <h3>Datos en vivo</h3>
      <div id="metricas-table"><p class="loading">Cargando m&eacute;tricas&hellip;</p></div>
    </div>
  </section>

  <!-- Conocimiento -->
  <section id="conocimiento">
    <h2><span class="dot" style="background:var(--put)"></span>Conocimiento</h2>
    <p class="subtitle">Base de conocimiento y documentos internos</p>
    <div class="endpoints">
      <h3>Endpoints</h3>
      <div class="ep-list">
        <div class="ep-row"><span class="method-badge get">GET</span><span class="ep-path">/conocimiento/documentos</span><span class="ep-desc">Listar documentos</span></div>
        <div class="ep-row"><span class="method-badge get">GET</span><span class="ep-path">/conocimiento/documentos/{id}</span><span class="ep-desc">Obtener documento por ID</span></div>
        <div class="ep-row"><span class="method-badge post">POST</span><span class="ep-path">/conocimiento/buscar</span><span class="ep-desc">Buscar documentos</span></div>
      </div>
    </div>
    <div class="data-section">
      <h3>Datos en vivo</h3>
      <div id="conocimiento-table"><p class="loading">Cargando documentos&hellip;</p></div>
    </div>
  </section>

  <!-- Ventas -->
  <section id="ventas">
    <h2><span class="dot" style="background:var(--accent)"></span>Ventas</h2>
    <p class="subtitle">Oportunidades y pipeline de ventas</p>
    <div class="endpoints">
      <h3>Endpoints</h3>
      <div class="ep-list">
        <div class="ep-row"><span class="method-badge get">GET</span><span class="ep-path">/ventas</span><span class="ep-desc">Listar todas las ventas</span></div>
        <div class="ep-row"><span class="method-badge get">GET</span><span class="ep-path">/ventas/{id}</span><span class="ep-desc">Obtener venta por ID</span></div>
        <div class="ep-row"><span class="method-badge post">POST</span><span class="ep-path">/ventas</span><span class="ep-desc">Crear nueva venta</span></div>
        <div class="ep-row"><span class="method-badge put">PUT</span><span class="ep-path">/ventas/{id}/estado</span><span class="ep-desc">Actualizar estado de venta</span></div>
      </div>
    </div>
    <div class="data-section">
      <h3>Datos en vivo</h3>
      <div id="ventas-table"><p class="loading">Cargando ventas&hellip;</p></div>
    </div>
  </section>
</main>

<script>
const fmt = (n) => new Intl.NumberFormat('es-MX',{style:'currency',currency:'USD'}).format(n);
const esc = (s) => {
  const d = document.createElement('div'); d.textContent = s; return d.innerHTML;
};
const badge = (val) => `<span class="badge badge-${val}">${val}</span>`;
const truncate = (s, n) => s.length > n ? esc(s.slice(0, n)) + '&hellip;' : esc(s);

function renderTable(id, headers, rows) {
  const el = document.getElementById(id);
  if (!rows.length) { el.innerHTML = '<p class="loading">Sin datos</p>'; return; }
  let h = '<table><thead><tr>' + headers.map(h => `<th>${h[0]}</th>`).join('') + '</tr></thead><tbody>';
  rows.forEach(r => {
    h += '<tr>' + headers.map(col => `<td>${col[1](r)}</td>`).join('') + '</tr>';
  });
  h += '</tbody></table>';
  el.innerHTML = h;
}

async function load() {
  try {
    const [crm, metricas, docs, ventas] = await Promise.all([
      fetch('/crm/contactos').then(r => r.json()),
      fetch('/metricas').then(r => r.json()),
      fetch('/conocimiento/documentos').then(r => r.json()),
      fetch('/ventas').then(r => r.json()),
    ]);

    renderTable('crm-table',
      [['ID', r=>r.id], ['Nombre', r=>esc(r.nombre)], ['Email', r=>esc(r.email)],
       ['Teléfono', r=>esc(r.telefono)],
       ['Empresa', r=>esc(r.empresa)], ['Monto', r=>`<span class="monto">${fmt(r.monto)}</span>`],
       ['Etapa', r=>badge(r.etapa)]],
      crm);

    renderTable('metricas-table',
      [['ID', r=>r.id], ['Periodo', r=>r.periodo],
       ['MRR', r=>`<span class="monto">${fmt(r.mrr)}</span>`],
       ['Abandono', r=>r.tasa_abandono+'%'], ['Usuarios', r=>r.usuarios_activos.toLocaleString()],
       ['NPS', r=>r.nps]],
      metricas);

    renderTable('conocimiento-table',
      [['ID', r=>r.id], ['T\\u00edtulo', r=>esc(r.titulo)], ['Categor\\u00eda', r=>esc(r.categoria)],
       ['Contenido', r=>truncate(r.contenido, 80)],
       ['Etiquetas', r=>r.etiquetas.map(t=>`<span class="tag">${esc(t)}</span>`).join(' ')]],
      docs);

    renderTable('ventas-table',
      [['ID', r=>r.id], ['Cliente', r=>esc(r.cliente)], ['Producto', r=>esc(r.producto)],
       ['Monto', r=>`<span class="monto">${fmt(r.monto)}</span>`],
       ['Estado', r=>badge(r.estado)], ['Vendedor', r=>esc(r.vendedor)]],
      ventas);

  } catch(e) { console.error('Error loading data:', e); }
}

// Highlight active nav on scroll
const sections = document.querySelectorAll('section');
const navLinks = document.querySelectorAll('nav a[href^="#"]');
window.addEventListener('scroll', () => {
  let current = '';
  sections.forEach(s => { if (window.scrollY >= s.offsetTop - 80) current = s.id; });
  navLinks.forEach(a => {
    a.classList.toggle('active', a.getAttribute('href') === '#' + current);
  });
});

load();
</script>
</body>
</html>"""


@app.get("/dashboard", response_class=HTMLResponse, include_in_schema=False)
async def dashboard():
    return DASHBOARD_HTML


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
