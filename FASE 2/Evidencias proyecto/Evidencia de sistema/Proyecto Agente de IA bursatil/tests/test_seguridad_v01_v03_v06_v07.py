# Sitio Web Creado por Piña y Jara Transportes y Servicios Ltda.
# Dirección: José Joaquín Prieto #5373 -
# San Miguel - Santiago - Chile
# contacto.pinayjara@gmail.com
# https://www.pinayjara.cl
# Creado, Programado y Diseñado por Piña y Jara
# Transportes y Servicios Ltda.


# -------------------------------------------------------------------------------------------------------
# ----------------------- INICIO Piña y Jara test_seguridad_v01_v03_v06_v07 .PY -------------------------
# -------------------------------------------------------------------------------------------------------

"""
test_seguridad_v01_v03_v06_v07.py
---------------------------------
Pruebas de aceptación de la auditoría de seguridad para los hallazgos V01 (propuestas aisladas por usuario y cuenta), V03 (la API de precios exige
sesión incluso en modo legado), V06 (la sesión viaja solo en una cookie HttpOnly emitida por el servidor, canjeando un boleto firmado de un solo uso)
y V07 (cerrar sesión o cambiar la contraseña invalida las peticiones y corta los canales en vivo). No usan red: el bróker, la base y el servidor se
reemplazan por dobles. V05 (idempotencia ante reintentos y reinicios) se prueba en test_idempotencia_v05.py.
"""
import threading
import time
from types import SimpleNamespace

import pytest

from herramientas import almacen_sesiones, boleto_sesion, sesion_persistente
from herramientas.backends import sesiones_capital
from nucleo_agente.ordenes import base_datos, propuestas, tablero
from servidor_precios import manejador as modulo_manejador
from servidor_precios.manejador import Manejador


# ── Fixtures ──────────────────────────────────────────────────────────────────────────

@pytest.fixture
def bd_temporal(tmp_path, monkeypatch):
    monkeypatch.setattr(base_datos, "RUTA_DB", tmp_path / "ordenes.db")
    monkeypatch.setattr(base_datos, "_DB_PREPARADA", None)


@pytest.fixture
def envios(monkeypatch):
    llamadas = []

    def enviar(orden):
        llamadas.append(orden["id"])
        return {"ok": True, "estado": "EJECUTADA", "mensaje": "Orden ejecutada (prueba)", "ticket": 1}
    monkeypatch.setattr(tablero, "_enviar_apertura", enviar)
    monkeypatch.setattr(tablero, "_enviar_cierre", enviar)
    return llamadas


@pytest.fixture
def validacion_ok(monkeypatch):
    monkeypatch.setattr(propuestas, "_chequeos_globales", lambda para_abrir: (SimpleNamespace(currency="USD"), None))
    monkeypatch.setattr(propuestas, "_resolver_simbolo", lambda s: str(s).upper())
    monkeypatch.setattr(propuestas, "_evaluar_apertura", lambda cuenta, simbolo, lado, sl, tp, riesgo: {
        "ok": True, "datos": {"simbolo": str(simbolo).upper(), "lado": lado, "volumen": 0.1, "precio": 2000.0, "sl": float(sl),
                              "tp": float(tp) if tp else None, "riesgo_dinero": 50.0, "riesgo_pct": float(riesgo), "moneda": "USD"}})


@pytest.fixture
def multiusuario(monkeypatch):
    monkeypatch.setattr(sesiones_capital, "MULTIUSUARIO", True)


def _proponer():
    return propuestas.proponer_apertura("XAUUSD", "compra", 1990, 2020, 0.5, "Prueba de aceptación")


@pytest.fixture
def secreto(monkeypatch):
    monkeypatch.setenv("SERVIDOR_SECRETO", "s" * 40)
    boleto_sesion._usados.clear()
    yield
    boleto_sesion._usados.clear()


@pytest.fixture
def sesiones(monkeypatch):
    """Sesiones guardadas simuladas: `sesiones[token] = {...}` es una sesión vigente; `estado["incierto"]` simula la base caída."""
    guardadas, estado = {}, {"incierto": False}

    def consultar(token, memoria_s=0):
        if estado["incierto"]:
            return {"usuario": guardadas.get(token), "incierto": True}
        return {"usuario": guardadas.get(token), "incierto": False}

    monkeypatch.setattr(sesion_persistente, "consultar", consultar)
    guardadas["_estado"] = estado
    return guardadas


class _Peticion:
    """Doble mínimo de la petición HTTP: ejecuta `Manejador._identificar` real sin abrir ningún socket."""
    _identificar = Manejador._identificar

    def __init__(self, ruta, cookie=""):
        self.path = ruta
        self.headers = {"Cookie": cookie} if cookie else {}
        self.respuestas = []

    def _rechazar(self, codigo, mensaje):
        self.respuestas.append((codigo, mensaje))


# ── V01: aislamiento de propuestas por usuario y cuenta ───────────────────────────────

def test_v01_un_usuario_no_ve_las_propuestas_de_otro(bd_temporal, envios, validacion_ok, multiusuario):
    with sesiones_capital.como_usuario(1, True):
        id_a = _proponer()["id"]
        assert [o["id"] for o in tablero.listar_pendientes()] == [id_a]
    with sesiones_capital.como_usuario(2, True):
        assert tablero.listar_pendientes() == []
        assert tablero.listar_historial() == []


def test_v01_un_usuario_no_puede_rechazar_la_propuesta_de_otro(bd_temporal, envios, validacion_ok, multiusuario):
    with sesiones_capital.como_usuario(1, True):
        id_a = _proponer()["id"]
    with sesiones_capital.como_usuario(2, True):
        assert tablero.rechazar_orden(id_a) is False
    with sesiones_capital.como_usuario(1, True):
        assert [o["id"] for o in tablero.listar_pendientes()] == [id_a]   # sigue intacta


def test_v01_un_usuario_no_puede_confirmar_la_propuesta_de_otro_ni_toca_el_broker(bd_temporal, envios, validacion_ok, multiusuario):
    with sesiones_capital.como_usuario(1, True):
        id_a = _proponer()["id"]
    with sesiones_capital.como_usuario(2, True):
        resultado = tablero.confirmar_orden(id_a)
    assert resultado["ok"] is False and "no existe" in resultado["mensaje"]
    assert envios == []
    with sesiones_capital.como_usuario(1, True):
        assert [o["id"] for o in tablero.listar_pendientes()] == [id_a]   # ninguna mutación


def test_v01_una_propuesta_demo_no_se_confirma_desde_la_cuenta_real(bd_temporal, envios, validacion_ok, multiusuario):
    with sesiones_capital.como_usuario(1, True):
        id_demo = _proponer()["id"]
    with sesiones_capital.como_usuario(1, False):
        assert tablero.listar_pendientes() == []
        resultado = tablero.confirmar_orden(id_demo)
    assert resultado["ok"] is False
    assert envios == []


def test_v01_el_dueno_si_puede_confirmar_su_propuesta(bd_temporal, envios, validacion_ok, multiusuario):
    with sesiones_capital.como_usuario(1, True):
        id_a = _proponer()["id"]
        assert tablero.confirmar_orden(id_a)["ok"] is True
    assert envios == [id_a]


def test_v01_dos_confirmaciones_simultaneas_del_dueno_envian_una_sola_orden(bd_temporal, envios, validacion_ok, multiusuario):
    with sesiones_capital.como_usuario(1, True):
        id_a = _proponer()["id"]
    resultados = []

    def confirmar():
        with sesiones_capital.como_usuario(1, True):
            resultados.append(tablero.confirmar_orden(id_a))
    hilos = [threading.Thread(target=confirmar) for _ in range(6)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()
    assert envios.count(id_a) == 1
    assert sum(1 for r in resultados if r["ok"]) == 1


def test_v01_sin_usuario_no_se_pueden_crear_propuestas(bd_temporal, validacion_ok, multiusuario):
    with pytest.raises(base_datos.SinSesionError):
        _proponer()


# ── V03: la API exige sesión también en modo legado ───────────────────────────────────

def test_v03_en_multiusuario_sin_cookie_responde_401(secreto, multiusuario):
    peticion = _Peticion("/t/demo/ticks?s=XAUUSD")
    assert peticion._identificar() is None
    assert peticion.respuestas[0][0] == 401


def test_v03_en_multiusuario_una_cookie_falsificada_responde_401(secreto, multiusuario, sesiones):
    for falsa in ("pj_sesion=basura", "pj_sesion=", "otra=1"):
        peticion = _Peticion("/t/demo/ticks", falsa)
        assert peticion._identificar() is None
        assert peticion.respuestas[0][0] == 401


def test_v03_en_multiusuario_una_direccion_sin_cuenta_responde_401(secreto, multiusuario, sesiones):
    sesiones["tok"] = {"id": 5, "nombre": "A", "email": "a@x"}
    peticion = _Peticion("/ticks?s=XAUUSD", "pj_sesion=tok")
    assert peticion._identificar() is None
    assert peticion.respuestas[0][0] == 401


def test_v03_en_modo_legado_una_mutacion_sin_cookie_responde_401(secreto, monkeypatch):
    monkeypatch.setattr(sesiones_capital, "MULTIUSUARIO", False)
    peticion = _Peticion("/orden")
    assert peticion._identificar(mutacion=True) is None
    assert peticion.respuestas[0][0] == 401


def test_v03_en_modo_legado_una_mutacion_con_cookie_falsificada_responde_401(secreto, monkeypatch, sesiones):
    monkeypatch.setattr(sesiones_capital, "MULTIUSUARIO", False)
    peticion = _Peticion("/orden", "pj_sesion=falsa")
    assert peticion._identificar(mutacion=True) is None
    assert peticion.respuestas[0][0] == 401


def test_v03_con_cookie_valida_pasa_y_la_ruta_queda_sin_la_cuenta(secreto, multiusuario, sesiones):
    sesiones["tok"] = {"id": 5, "nombre": "A", "email": "a@x"}
    peticion = _Peticion("/t/real/ticks?s=XAUUSD", "pj_sesion=tok")
    assert peticion._identificar() == (5, False)
    assert peticion.path == "/ticks?s=XAUUSD"
    assert peticion.respuestas == []
    peticion = _Peticion("/t/demo/ticks", "pj_sesion=tok")
    assert peticion._identificar() == (5, True)


def test_v03_la_ruta_de_salud_es_publica(multiusuario):
    peticion = _Peticion("/salud")
    assert peticion._identificar() == ("anonimo",)
    assert peticion.respuestas == []


def test_v03_un_origen_ajeno_no_esta_autorizado():
    manejador = SimpleNamespace(headers={"Origin": "https://sitio-malicioso.example"})
    assert Manejador._origen_local(manejador) is False
    manejador.headers = {}
    assert Manejador._origen_local(manejador) is False


# ── V06: la sesión no viaja en la dirección; la cookie la emite el servidor ─────────────

def test_v06_la_sesion_ya_no_usa_el_parametro_s_de_la_direccion():
    ruta = modulo_manejador.__file__.replace("servidor_precios/manejador.py", "componentes_plataforma/acceso/sesion.py")
    codigo = open(ruta, encoding="utf-8").read()
    assert "st.query_params[\"s\"] =" not in codigo           # nunca se vuelve a escribir la sesión en la dirección


def test_v06_el_boleto_se_canjea_una_sola_vez(secreto):
    boleto = boleto_sesion.emitir("token-de-sesion", True)
    assert boleto_sesion.canjear(boleto) == ("token-de-sesion", True)
    assert boleto_sesion.canjear(boleto) is None


def test_v06_un_boleto_alterado_o_vencido_no_se_acepta(secreto, monkeypatch):
    boleto = boleto_sesion.emitir("tok", False)
    carga, firma = boleto.split(".")
    for falso in (f"{carga}.{'0' * len(firma)}", "basura", f"{carga}x.{firma}", ""):
        assert boleto_sesion.canjear(falso) is None
    boleto = boleto_sesion.emitir("tok", False)
    ahora = time.time()
    monkeypatch.setattr(boleto_sesion.time, "time", lambda: ahora + boleto_sesion.VIDA_BOLETO_S + 5)
    assert boleto_sesion.canjear(boleto) is None


def test_v06_sin_secreto_no_se_emite_ningun_boleto(monkeypatch):
    monkeypatch.delenv("SERVIDOR_SECRETO", raising=False)
    assert boleto_sesion.emitir("tok", True) == ""


def test_v06_la_cookie_sale_httponly_samesite_y_secure_sin_domain():
    texto = boleto_sesion.cabecera_set_cookie("tok", 3600, True)
    assert "HttpOnly" in texto and "SameSite=Lax" in texto and "Secure" in texto and "Path=/" in texto
    assert "Domain" not in texto and "Max-Age=3600" in texto
    assert "Max-Age" not in boleto_sesion.cabecera_set_cookie("tok", None, False)      # cookie de sesión del navegador
    assert "Secure" not in boleto_sesion.cabecera_set_cookie("tok", 3600, False)       # sin HTTPS (desarrollo)
    assert "Max-Age=0" in boleto_sesion.cabecera_set_cookie("", 0, True)               # así se borra


def test_v06_se_lee_la_cookie_de_sesion_dentro_de_una_cabecera():
    assert boleto_sesion.leer_cookie("otra=1; pj_sesion=abc; x=2") == "abc"
    assert boleto_sesion.leer_cookie("otra=1") == "" and boleto_sesion.leer_cookie("\x00\xff;;") == ""


def test_v06_cerrar_en_todos_borra_las_sesiones_del_usuario_y_anota_el_instante():
    almacen_sesiones._sesiones.clear()
    a = almacen_sesiones.crear({"id": 9, "nombre": "A", "email": "a@x"})
    b = almacen_sesiones.crear({"id": 9, "nombre": "A", "email": "a@x"})
    otro = almacen_sesiones.crear({"id": 10, "nombre": "B", "email": "b@x"})
    antes = time.time()
    almacen_sesiones.revocar_usuario(9)
    assert almacen_sesiones.obtener(a) is None and almacen_sesiones.obtener(b) is None
    assert almacen_sesiones.obtener(otro) is not None
    assert almacen_sesiones.revocada_desde(9) >= antes
    almacen_sesiones._sesiones.clear()


# ── V07: con la sesión cerrada las peticiones se rechazan y los canales en vivo se cortan ──

def test_v07_con_la_sesion_revocada_la_peticion_siguiente_se_rechaza(secreto, multiusuario, sesiones):
    sesiones["tok"] = {"id": 4, "nombre": "A", "email": "a@x"}
    assert _Peticion("/t/demo/ticks", "pj_sesion=tok")._identificar() == (4, True)
    del sesiones["tok"]                                          # la persona cerró sesión (o cambió la contraseña)
    peticion = _Peticion("/t/demo/ticks", "pj_sesion=tok")
    assert peticion._identificar() is None
    assert peticion.respuestas[0] == (401, "sesión cerrada")


def test_v07_si_no_se_puede_comprobar_una_orden_se_rechaza_con_503(secreto, multiusuario, sesiones):
    sesiones["tok"] = {"id": 4, "nombre": "A", "email": "a@x"}
    sesiones["_estado"]["incierto"] = True
    peticion = _Peticion("/t/demo/orden", "pj_sesion=tok")
    assert peticion._identificar(mutacion=True) is None
    assert peticion.respuestas[0][0] == 503
    assert _Peticion("/t/demo/ticks", "pj_sesion=tok")._identificar() == (4, True)       # las lecturas siguen con el último resultado conocido


def test_v07_una_sesion_nunca_vista_con_la_base_caida_responde_503(secreto, multiusuario, sesiones):
    sesiones["_estado"]["incierto"] = True
    peticion = _Peticion("/t/demo/ticks", "pj_sesion=desconocida")
    assert peticion._identificar() is None
    assert peticion.respuestas[0][0] == 503


def test_v07_el_stream_se_revisa_con_una_frecuencia_definida():
    assert 1 <= modulo_manejador.REVISION_STREAM_S <= 10
    assert modulo_manejador.MEMORIA_SESION_S <= 10


def test_v07_ya_no_existe_el_token_de_datos_en_la_direccion():
    ruta = modulo_manejador.__file__
    assert "token_datos" not in open(ruta, encoding="utf-8").read()


# -------------------------------------------------------------------------------------------------------
# -------------------------------------------------------------------------------------------------------
# ------------------------- FIN Piña y Jara test_seguridad_v01_v03_v06_v07 .PY --------------------------
# -------------------------------------------------------------------------------------------------------

# Sitio Web Creado por Piña y Jara Transportes y Servicios Ltda.
# Dirección: José Joaquín Prieto #5373 -
# San Miguel - Santiago - Chile
# contacto.pinayjara@gmail.com
# https://www.pinayjara.cl
# Creado, Programado y Diseñado por Piña y Jara
# Transportes y Servicios Ltda.

