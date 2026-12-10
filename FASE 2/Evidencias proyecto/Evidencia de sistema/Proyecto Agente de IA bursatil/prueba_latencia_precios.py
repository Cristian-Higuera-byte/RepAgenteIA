"""Prueba de latencia de los precios en vivo (objetivo específico OE4: actualización cada 500 ms o menos).

Se conecta al flujo /stream (Server-Sent Events) del sitio publicado durante unos segundos y mide, desde
el lado del cliente, cada cuánto llega una actualización de precios.

Uso:
    python prueba_latencia_precios.py "<URL del stream>" [segundos]

La URL se copia desde el navegador, con la sesión iniciada en la plataforma y abierto el módulo de trading:
    F12 > pestaña Red (Network) > filtrar por "stream" > clic derecho en la petición > Copiar > Copiar URL.
Tiene la forma  https://<sitio>/t/<token>/stream?s=BTCUSD,EURUSD . Ese token es personal y vence:
no lo compartas ni lo subas al repositorio (el archivo de resultados lo oculta).

Conviene medir un activo que cotice las 24 horas (por ejemplo BTCUSD), porque con el mercado cerrado no hay
precios nuevos que medir. Para comparar activos activos, repite la prueba con otra URL.
Guarda el resultado en resultado_latencia_precios.txt para adjuntarlo como evidencia.
"""
import json
import re
import statistics
import sys
import time
import urllib.request
from datetime import datetime

if len(sys.argv) < 2:
    sys.exit(__doc__)
URL = sys.argv[1]
SEGUNDOS = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0
UMBRAL_MS = 500.0          # indicador de OE4
TOLERANCIA_MS = 600.0      # 500 ms más 100 ms de variación de la red


def percentil(valores, p):
    valores = sorted(valores)
    return valores[min(len(valores) - 1, max(0, int(round(p * len(valores))) - 1))]


def ocultar_token(url):
    return re.sub(r"/t/[^/]+/", "/t/<token-oculto>/", url)


def main():
    peticion = urllib.request.Request(URL, headers={"Accept": "text/event-stream", "Cache-Control": "no-cache"})
    inicio_total = time.perf_counter()
    try:
        respuesta = urllib.request.urlopen(peticion, timeout=15)
    except Exception as e:
        sys.exit(f"No se pudo abrir el flujo ({e}). Si dice 401, el token venció: copia la URL de nuevo.")
    t_primer_byte = time.perf_counter() - inicio_total

    llegadas = []            # instante de llegada de cada mensaje con precios
    por_simbolo = {}         # símbolo -> instantes en que cambió su precio
    ultimo_precio = {}
    retrasos_reloj = []      # reloj local menos hora del tick (resolución de 1 s)
    pings = 0
    limite = time.perf_counter() + SEGUNDOS
    print(f"Midiendo {SEGUNDOS:.0f} s ... (Ctrl+C para cortar antes)")
    try:
        while time.perf_counter() < limite:
            linea = respuesta.readline()
            if not linea:
                print("El servidor cerró el flujo.")
                break
            ahora = time.perf_counter()
            linea = linea.decode("utf-8", "replace").strip()
            if linea.startswith(": ping"):
                pings += 1
                continue
            if not linea.startswith("data:"):
                continue
            try:
                ticks = json.loads(linea[5:]).get("t", {})
            except ValueError:
                continue
            if not ticks:
                continue
            llegadas.append(ahora)
            for simbolo, tk in ticks.items():
                precio = (tk.get("b"), tk.get("a"))
                if ultimo_precio.get(simbolo) != precio:
                    ultimo_precio[simbolo] = precio
                    por_simbolo.setdefault(simbolo, []).append(ahora)
                if isinstance(tk.get("t"), (int, float)):
                    retrasos_reloj.append(time.time() - tk["t"])
    except KeyboardInterrupt:
        pass
    finally:
        respuesta.close()
    duracion = time.perf_counter() - inicio_total

    if len(llegadas) < 3:
        sys.exit("Llegaron muy pocas actualizaciones; revisa que el activo esté cotizando y que la URL sea la del stream.")

    def resumen(titulo, instantes):
        ms = [(b - a) * 1000 for a, b in zip(instantes, instantes[1:])]
        n = len(ms)
        return [
            f"{titulo}: {len(instantes)} actualizaciones, {n} intervalos",
            f"  Media: {statistics.mean(ms):.0f} ms   Mediana: {statistics.median(ms):.0f} ms   "
            f"Percentil 95: {percentil(ms, 0.95):.0f} ms   Máximo: {max(ms):.0f} ms   Mínimo: {min(ms):.0f} ms",
            f"  Intervalos <= {UMBRAL_MS:.0f} ms: {100 * sum(x <= UMBRAL_MS for x in ms) / n:.1f} %   "
            f"<= {TOLERANCIA_MS:.0f} ms: {100 * sum(x <= TOLERANCIA_MS for x in ms) / n:.1f} %   "
            f"<= 1000 ms: {100 * sum(x <= 1000 for x in ms) / n:.1f} %   > 2000 ms: {sum(x > 2000 for x in ms)}",
        ]

    salida = [
        f"Fecha: {datetime.now():%Y-%m-%d %H:%M:%S}",
        f"Flujo medido: {ocultar_token(URL)}",
        f"Duración: {duracion:.1f} s   Primera respuesta del servidor: {t_primer_byte * 1000:.0f} ms   Pings sin cambios: {pings}",
        f"Actualizaciones por segundo (flujo completo): {len(llegadas) / (llegadas[-1] - llegadas[0]):.2f}",
        "",
        *resumen("Mensajes del flujo (cualquier símbolo)", llegadas),
    ]
    for simbolo, instantes in sorted(por_simbolo.items()):
        if len(instantes) >= 3:
            salida += [""] + resumen(f"Cambios de precio de {simbolo}", instantes)
    if retrasos_reloj:
        salida += ["", f"Retraso frente a la hora del tick (reloj local; el tick trae solo segundos enteros): "
                       f"mediana {statistics.median(retrasos_reloj):.1f} s, máximo {max(retrasos_reloj):.1f} s"]
    salida += ["", "Nota: el motor lee los ticks cada 0,5 s (INTERVALO_TICKS) y solo envía un mensaje cuando el precio cambió; "
                   "un intervalo mayor puede deberse a un mercado sin movimiento y no a lentitud del servidor."]
    print("\n".join(salida))
    with open("resultado_latencia_precios.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(salida) + "\n")


main()
