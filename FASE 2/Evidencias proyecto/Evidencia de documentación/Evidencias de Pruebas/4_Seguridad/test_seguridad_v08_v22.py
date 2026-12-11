# Sitio Web Creado por Piña y Jara Transportes y Servicios Ltda.
# Dirección: José Joaquín Prieto #5373 -
# San Miguel - Santiago - Chile
# contacto.pinayjara@gmail.com
# https://www.pinayjara.cl
# Creado, Programado y Diseñado por Piña y Jara
# Transportes y Servicios Ltda.


# -------------------------------------------------------------------------------------------------------
# ----------------------------- INICIO Piña y Jara test_seguridad_v08_v22 .PY ---------------------------
# -------------------------------------------------------------------------------------------------------

"""
test_seguridad_v08_v22.py
-------------------------
Pruebas de las correcciones de la auditoría de seguridad V08 a V22 que se pueden comprobar sin red ni base de datos real:
límite de intentos de inicio de sesión (V08), una sola dirección de correo y TLS (V09), descarga segura de contenido externo contra SSRF (V16),
exportaciones sin fórmulas activas (V17), canal privado de la cuenta (V12) y estado privado por usuario (V13).
La base, la red y los servidores externos se reemplazan por dobles; las comprobaciones contra la base real y el servidor de producción están en el Plan de Pruebas.
"""
import http.server
import socket
import threading
from pathlib import Path

import pytest

from herramientas import correos_temporales, descarga_segura as ds, limite_intentos_acceso as limite
from herramientas_agente.tablas_herramientas import herramientas as tablas

RAIZ = Path(__file__).resolve().parent.parent


# ── V08: límite persistente de intentos de inicio de sesión ──────────────────────────────────────────────

@pytest.fixture
def base_intentos(tmp_path, monkeypatch):
    monkeypatch.setattr(limite, "DIR_DATOS", tmp_path)
    monkeypatch.setattr(limite, "RUTA_DB", tmp_path / "intentos.db")
    monkeypatch.setattr(limite, "_PREPARADA", None)


def test_v08_el_sexto_intento_de_una_cuenta_queda_bloqueado(base_intentos):
    for _ in range(limite.MAX_POR_CUENTA):
        assert limite.comenzar("persona@ejemplo.cl", "1.2.3.4")["bloqueado"] == 0
    assert limite.comenzar("persona@ejemplo.cl", "1.2.3.4")["bloqueado"] > 0


def test_v08_una_cuenta_inexistente_se_bloquea_igual_que_una_real(base_intentos):
    for _ in range(limite.MAX_POR_CUENTA):
        limite.comenzar("no-existe@ejemplo.cl", None)
    assert limite.comenzar("no-existe@ejemplo.cl", None)["bloqueado"] > 0
    assert "Demasiados intentos" in limite.mensaje(840)          # el mismo mensaje para cuentas que existen y que no


def test_v08_un_acceso_correcto_devuelve_el_cupo_y_limpia_los_fallos(base_intentos):
    for _ in range(limite.MAX_POR_CUENTA - 1):
        limite.comenzar("a@ejemplo.cl", None)
    intento = limite.comenzar("a@ejemplo.cl", None)
    limite.exito("a@ejemplo.cl", intento["ids"])
    assert limite.comenzar("a@ejemplo.cl", None)["bloqueado"] == 0


def test_v08_el_tope_por_ip_vale_aunque_cambie_el_correo(base_intentos):
    for i in range(limite.MAX_POR_IP):
        assert limite.comenzar(f"u{i}@ejemplo.cl", "9.9.9.9")["bloqueado"] == 0
    assert limite.comenzar("otro@ejemplo.cl", "9.9.9.9")["bloqueado"] > 0


def test_v08_el_archivo_de_intentos_no_guarda_correos(base_intentos):
    limite.comenzar("secreto@ejemplo.cl", "1.1.1.1")
    assert b"secreto@ejemplo.cl" not in limite.RUTA_DB.read_bytes()


def test_v08_la_ip_sale_de_la_ultima_direccion_que_agrego_el_proxy(monkeypatch):
    monkeypatch.setattr(limite, "PROXIES_CONFIABLES", 1)
    monkeypatch.setattr(limite, "_REGISTRADA_IP", True)
    assert limite.ip_cliente({"X-Forwarded-For": "6.6.6.6, 203.0.113.9"}) == "203.0.113.9"      # la primera la puede inventar el cliente
    assert limite.ip_cliente({}) is None


# ── V09: exactamente una dirección de correo ─────────────────────────────────────────────────────────────

@pytest.mark.parametrize("texto", ["a@b.cl, c@d.cl", "a@b.cl;c@d.cl", "Nombre <a@b.cl>", '"a"@b.cl', "a@b.cl\nBcc: x@y.cl", "a@b", "a b@c.cl", "", None, "a@@b.cl"])
def test_v09_se_rechaza_todo_lo_que_no_sea_una_sola_direccion(texto):
    assert correos_temporales.direccion_unica(texto) is None


def test_v09_una_direccion_valida_se_acepta_y_se_normaliza():
    assert correos_temporales.direccion_unica("  Persona@Ejemplo.CL ") == "persona@ejemplo.cl"


def test_v09_el_correo_nunca_desactiva_la_verificacion_del_certificado():
    codigo = (RAIZ / "herramientas" / "correo.py").read_text(encoding="utf-8")
    assert "CERT_NONE" not in codigo and "check_hostname = False" not in codigo


# ── V16: descarga segura de contenido externo (SSRF) ─────────────────────────────────────────────────────

@pytest.mark.parametrize("ip", ["127.0.0.1", "10.0.0.5", "172.16.0.1", "192.168.1.10", "169.254.169.254", "100.64.0.1", "0.0.0.0", "224.0.0.1", "::1",
                                "::ffff:127.0.0.1", "fe80::1", "fc00::1", "64:ff9b::7f00:1", "2002:7f00:1::", "no-es-una-ip", ""])
def test_v16_las_direcciones_internas_no_son_publicas(ip):
    assert ds.ip_publica(ip) is False


@pytest.mark.parametrize("ip", ["8.8.8.8", "93.184.216.34", "2606:4700:4700::1111"])
def test_v16_las_direcciones_publicas_si_lo_son(ip):
    assert ds.ip_publica(ip) is True


@pytest.mark.parametrize("url", ["http://127.0.0.1:28501/", "http://localhost/", "http://169.254.169.254/latest/meta-data/", "http://[::1]/", "http://10.0.0.1/",
                                 "http://2130706433/", "ftp://ejemplo.cl/x", "file:///etc/passwd", "http://usuario:clave@ejemplo.cl/", "http://ejemplo.cl:22/",
                                 "http://ejemplo.cl:6379/", "http://ejemplo.cl/\r\nX: y", "", "http://" + "a" * 3000 + ".cl/"])
def test_v16_los_destinos_internos_o_mal_formados_se_rechazan_sin_conectar(url, monkeypatch):
    monkeypatch.setattr(ds, "_abrir_socket", lambda *a, **k: pytest.fail("no debe intentar ninguna conexión"))
    with pytest.raises(ds.DescargaRechazada):
        ds.abrir(url)


def test_v16_un_nombre_con_una_direccion_interna_se_rechaza(monkeypatch):
    monkeypatch.setattr(ds, "_resolver", lambda host, puerto: ["93.184.216.34", "127.0.0.1"])      # una sola interna basta
    monkeypatch.setattr(ds, "_abrir_socket", lambda *a, **k: pytest.fail("no debe conectar"))
    with pytest.raises(ds.DescargaRechazada):
        ds.abrir("http://mixto.ejemplo.cl/")


@pytest.fixture
def servidor_local():
    """Servidor HTTP local: algunas rutas redirigen (302) hacia una dirección interna, como haría una noticia pública maliciosa."""
    destinos = {"/interno": "http://127.0.0.1:28501/", "/metadatos": "http://169.254.169.254/latest/meta-data/"}

    class Manejador(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path in destinos:
                self.send_response(302)
                self.send_header("Location", destinos[self.path])
                self.send_header("Content-Length", "0")
                self.end_headers()
            else:
                cuerpo = b"hola mundo"
                self.send_response(200)
                self.send_header("Content-Length", str(len(cuerpo)))
                self.end_headers()
                self.wfile.write(cuerpo)

        def log_message(self, *a):
            pass

    servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Manejador)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    yield servidor.server_address[1]
    servidor.shutdown()


def _hacer_publico(monkeypatch, puerto_local):
    """El nombre `noticia.test` parece público, pero la conexión real va al servidor local (el resto de la política sigue intacta)."""
    monkeypatch.setattr(ds, "_resolver", lambda host, puerto: [host] if host.replace(".", "").isdigit() else ["93.184.216.34"])      # una IP literal se resuelve a sí misma
    monkeypatch.setattr(ds, "_abrir_socket", lambda ips, puerto, espera: socket.create_connection(("127.0.0.1", puerto_local), 5))


@pytest.mark.parametrize("ruta", ["/interno", "/metadatos"])
def test_v16_una_redireccion_hacia_el_interior_se_rechaza(servidor_local, monkeypatch, ruta):
    _hacer_publico(monkeypatch, servidor_local)
    with pytest.raises(ds.DescargaRechazada):
        ds.abrir("http://noticia.test" + ruta)


def test_v16_una_respuesta_normal_se_descarga(servidor_local, monkeypatch):
    _hacer_publico(monkeypatch, servidor_local)
    respuesta = ds.abrir("http://noticia.test/pagina")
    assert respuesta.estado == 200 and respuesta.cuerpo == b"hola mundo"


def test_v16_las_redirecciones_y_los_puertos_tienen_limites():
    assert ds.MAXIMO_REDIRECCIONES <= 5 and ds.PUERTOS_PERMITIDOS == (80, 443)


# ── V17: exportaciones sin fórmulas activas ──────────────────────────────────────────────────────────────

@pytest.mark.parametrize("valor", ["=1+1", "+cmd|' /C calc'!A0", "-2+3", "@SUM(A1)", "\t=1", "\n=1", '  =HYPERLINK("http://x")'])
def test_v17_las_celdas_que_parecen_formulas_se_neutralizan(valor):
    assert str(tablas._celda_csv(valor)).startswith("'")


@pytest.mark.parametrize("valor", [-12.5, 3, True, "-12.5", "texto normal"])
def test_v17_los_numeros_y_el_texto_comun_no_se_tocan(valor):
    assert tablas._celda_csv(valor) == valor


def test_v17_una_celda_vacia_queda_vacia():
    assert tablas._celda_csv(None) == ""


# ── V12 y V13: datos de la cuenta por canal privado y estado privado por usuario ─────────────────────────

def test_v12_existe_el_canal_privado_de_la_cuenta():
    assert (RAIZ / "componentes_plataforma" / "canal_cuenta.py").exists()


def test_v13_el_agente_del_chat_no_se_crea_con_un_usuario_fijo():
    codigo = (RAIZ / "componentes_plataforma" / "chat" / "sesion.py").read_text(encoding="utf-8")
    assert 'usuario_id="local"' not in codigo and "usuario_id='local'" not in codigo


# -------------------------------------------------------------------------------------------------------
# ----------------------------- FIN Piña y Jara test_seguridad_v08_v22 .PY ------------------------------
# -------------------------------------------------------------------------------------------------------

# Sitio Web Creado por Piña y Jara Transportes y Servicios Ltda.
# Dirección: José Joaquín Prieto #5373 -
# San Miguel - Santiago - Chile
# contacto.pinayjara@gmail.com
# https://www.pinayjara.cl
# Creado, Programado y Diseñado por Piña y Jara
# Transportes y Servicios Ltda.

