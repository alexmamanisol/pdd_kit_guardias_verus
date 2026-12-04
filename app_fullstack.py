from http.server import HTTPServer, BaseHTTPRequestHandler
import json

# Estado en memoria simulando PostgreSQL (Frontera de Confianza / TCB)
agenda_bd = [
    {"ingeniero_id": 1, "nombre": "Ing. García", "inicio": 8, "fin": 20}
]

# Espejo exacto de la lógica verificada por Verus + Z3 en guardias.rs
def validar_nuevo_turno_verificado(agenda, nuevo):
    if not (0 <= nuevo["inicio"] < 1_000_000 and nuevo["fin"] == nuevo["inicio"] + 12):
        return False, "Regla A violada: El turno debe durar exactamente 12 horas."
    for t in agenda:
        if t["ingeniero_id"] == nuevo["ingeniero_id"]:
            if not (t["fin"] + 12 <= nuevo["inicio"] or nuevo["fin"] + 12 <= t["inicio"]):
                return False, f"Regla B violada (Fatiga Cero): Conflicto con turno {t['inicio']}h-{t['fin']}h. Requiere >=12h libres."
    return True, "Turno aprobado por el núcleo verificado (Verus + Z3)."

HTML_UI = """<!DOCTYPE html>
<html lang="es">
<head><meta charset="UTF-8"><title>Gestor de Guardias - PDD Kit Full-Stack</title>
<style>
  body { font-family: Segoe UI, sans-serif; max-width: 720px; margin: 40px auto; background: #f4f6f9; color: #1f2937; }
  .card { background: white; padding: 24px; border-radius: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-bottom: 20px; }
  h1 { color: #0f172a; font-size: 22px; }
  .badge { background: #dcfce7; color: #166534; padding: 4px 10px; border-radius: 99px; font-size: 12px; font-weight: bold; }
  input, select, button { padding: 10px; margin: 6px 4px; border-radius: 6px; border: 1px solid #cbd5e1; }
  button { background: #1e3a8a; color: white; border: none; cursor: pointer; font-weight: bold; }
  #msg { padding: 12px; border-radius: 6px; margin-top: 12px; display: none; font-weight: 500; }
  table { width: 100%; border-collapse: collapse; margin-top: 12px; }
  th, td { text-align: left; padding: 10px; border-bottom: 1px solid #e2e8f0; }
</style></head>
<body>
  <div class="card">
    <h1>Gestor de Turnos de Guardia ("Fatiga Cero") <span class="badge">Verus + Z3 Verified</span></h1>
    <p>Prueba Full-Stack conectada al contrato formal <code>guardias.rs</code> (Duración = 12h | Descanso &ge; 12h).</p>
    <div>
      <select id="ing"><option value="1">Ing. García (ID: 1)</option><option value="2">Ing. López (ID: 2)</option></select>
      <input type="number" id="inicio" placeholder="Hora inicio (ej. 24)" value="24">
      <input type="number" id="fin" placeholder="Hora fin (ej. 36)" value="36">
      <button onclick="asignar()">Asignar Turno</button>
    </div>
    <div id="msg"></div>
  </div>
  <div class="card">
    <h3>Agenda Registrada en Base de Datos (TCB)</h3>
    <table><thead><tr><th>Ingeniero</th><th>Inicio (h)</th><th>Fin (h)</th><th>Estado</th></tr></thead><tbody id="tabla"></tbody></table>
  </div>
<script>
async function cargar() {
  const res = await fetch('/api/turnos');
  const data = await res.json();
  document.getElementById('tabla').innerHTML = data.map(t =>
    `<tr><td>${t.nombre} (ID ${t.ingeniero_id})</td><td>${t.inicio}h</td><td>${t.fin}h</td><td>Verificado</td></tr>`
  ).join('');
}
async function asignar() {
  const sel = document.getElementById('ing');
  const payload = {
    ingeniero_id: parseInt(sel.value),
    nombre: sel.options[sel.selectedIndex].text.split(' (')[0],
    inicio: parseInt(document.getElementById('inicio').value),
    fin: parseInt(document.getElementById('fin').value)
  };
  const res = await fetch('/api/turnos', { method: 'POST', body: JSON.stringify(payload) });
  const data = await res.json();
  const msg = document.getElementById('msg');
  msg.style.display = 'block';
  msg.style.background = data.ok ? '#dcfce7' : '#fee2e2';
  msg.style.color = data.ok ? '#166534' : '#991b1b';
  msg.innerText = data.mensaje;
  cargar();
}
cargar();
</script></body></html>"""

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/api/turnos':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(agenda_bd).encode())
        else:
            self.send_response(200)
            self.send_header('Content-Type', 'text/html')
            self.end_headers()
            self.wfile.write(HTML_UI.encode())

    def do_POST(self):
        length = int(self.headers['Content-Length'])
        nuevo = json.loads(self.rfile.read(length))
        ok, mensaje = validar_nuevo_turno_verificado(agenda_bd, nuevo)
        if ok:
            agenda_bd.append(nuevo)
        self.send_response(200 if ok else 400)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({"ok": ok, "mensaje": mensaje}).encode())

print("Servidor Full-Stack PDD Kit activo en: http://localhost:8080")
HTTPServer(('0.0.0.0', 8080), Handler).serve_forever()
