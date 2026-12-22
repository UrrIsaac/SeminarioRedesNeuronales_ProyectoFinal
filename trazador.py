"""
Trazador de ejecución (estilo Python Tutor).

Ejecuta un programa de Python y registra, línea por línea, las variables, la pila de
llamadas y la salida. Devuelve todo como texto JSON.

IMPORTANTE: este archivo NO se ejecuta en el servidor. visual_html.py lo manda al
navegador del estudiante, donde corre dentro de Pyodide (Python compilado a WebAssembly)
en un Web Worker. Así el código del estudiante nunca se ejecuta en tu computador ni en el
servidor de la app. Solo usa la biblioteca estándar.
"""

import builtins
import io
import json
import sys
import types

ARCHIVO = "<programa>"


class _Limite(BaseException):
    """Se lanza al llegar al máximo de pasos. Hereda de BaseException para que un
    'except Exception' del estudiante no la atrape."""


class _Captura:
    """Reemplaza a sys.stdout para guardar lo que imprime el programa."""

    def __init__(self, destino, contador):
        self.destino = destino
        self.contador = contador

    def write(self, s):
        s = str(s)
        self.destino.append(s)
        self.contador["n"] += len(s)
        return len(s)

    def flush(self):
        pass


def trazar(codigo, entrada="", max_pasos=1500, max_bytes=3_000_000):
    pasos = []
    objetos = []  # los mantiene vivos para que id() no se reuse
    etiquetas = {}  # id(objeto) -> número corto (#1, #2, ...)
    salida = []
    cont = {"n": 0}
    estado = {"bytes": 0, "motivo": None, "exc": None}

    # ------------------------------------------------------------------
    # Convertir valores de Python a algo que el navegador pueda dibujar
    # ------------------------------------------------------------------
    def etq(v):
        k = id(v)
        if k not in etiquetas:
            etiquetas[k] = len(etiquetas) + 1
            objetos.append(v)
        return etiquetas[k]

    def repr_seguro(v):
        try:
            r = repr(v)
        except BaseException:
            return "<" + type(v).__name__ + ">"
        return r if len(r) <= 60 else r[:60] + "…"

    def valor(v, prof=0, camino=()):
        t = type(v)
        if v is None:
            return {"t": "none"}
        if t is bool:
            return {"t": "bool", "v": v}
        if t is int:
            return {"t": "int", "v": v} if -(10**15) < v < 10**15 else {"t": "int", "v": str(v)[:18] + "…"}
        if t is float:
            return {"t": "float", "v": v} if v == v and abs(v) != float("inf") else {"t": "float", "v": str(v)}
        if t is str:
            return {"t": "str", "v": v[:60] + ("…" if len(v) > 60 else "")}
        if isinstance(v, types.ModuleType):
            return {"t": "txt", "v": "módulo " + getattr(v, "__name__", "?")}
        if isinstance(v, (types.FunctionType, types.BuiltinFunctionType, types.MethodType)):
            return {"t": "func", "v": getattr(v, "__name__", "?")}
        if isinstance(v, type):
            return {"t": "clase", "v": v.__name__}
        es_deque = t.__name__ == "deque"
        if t in (list, tuple, set, frozenset) or es_deque:
            if id(v) in camino:
                return {"t": "ref", "id": etq(v)}
            if prof >= 4:
                return {"t": "txt", "v": "…"}
            nombre = "deque" if es_deque else ("list" if t is list else "tuple" if t is tuple else "set")
            items = list(v)[:40]
            return {
                "t": nombre,
                "id": etq(v),
                "items": [valor(x, prof + 1, camino + (id(v),)) for x in items],
                "mas": max(0, len(v) - 40),
            }
        if t is dict:
            if id(v) in camino:
                return {"t": "ref", "id": etq(v)}
            if prof >= 4:
                return {"t": "txt", "v": "…"}
            pares = list(v.items())[:25]
            return {
                "t": "dict",
                "id": etq(v),
                "items": [[valor(k, prof + 1), valor(x, prof + 1, camino + (id(v),))] for k, x in pares],
                "mas": max(0, len(v) - 25),
            }
        d = getattr(v, "__dict__", None)
        if isinstance(d, dict) and getattr(t, "__module__", "") == "__main__":
            if id(v) in camino or prof >= 4:
                return {"t": "ref", "id": etq(v)}
            return {
                "t": "obj",
                "clase": t.__name__,
                "id": etq(v),
                "attrs": [[k, valor(x, prof + 1, camino + (id(v),))] for k, x in list(d.items())[:20]],
            }
        return {"t": "txt", "v": repr_seguro(v)}

    def marcos(frame):
        cadena = []
        f = frame
        while f is not None:
            if f.f_code.co_filename == ARCHIVO:
                cadena.append(f)
            f = f.f_back
        cadena.reverse()
        res = []
        for f in cadena:
            es_modulo = f.f_code.co_name == "<module>"
            loc = f.f_globals if es_modulo else f.f_locals
            vs = {}
            for k, x in list(loc.items()):
                if k.startswith("__") or k.startswith("."):
                    continue
                if isinstance(x, types.ModuleType):
                    continue
                vs[k] = valor(x)
            res.append({"f": "(global)" if es_modulo else f.f_code.co_name, "l": f.f_lineno, "vars": vs})
        return res

    # ------------------------------------------------------------------
    # Registrar pasos
    # ------------------------------------------------------------------
    def paso(tipo, frame, extra=None):
        if len(pasos) >= max_pasos:
            estado["motivo"] = "pasos"
            raise _Limite()
        p = {"k": tipo, "l": frame.f_lineno, "pila": marcos(frame), "s": cont["n"]}
        if extra:
            p.update(extra)
        estado["bytes"] += len(json.dumps(p))
        if estado["bytes"] > max_bytes:
            estado["motivo"] = "tam"
            raise _Limite()
        pasos.append(p)

    def local(frame, evento, arg):
        if evento == "line":
            estado["exc"] = None
            paso("linea", frame)
        elif evento == "exception":
            estado["exc"] = arg[1]
        elif evento == "return":
            if frame.f_code.co_name == "<module>":
                if estado["exc"] is None:
                    paso("fin", frame)
            elif estado["exc"] is None:
                paso("retorno", frame, {"ret": valor(arg)})
        return local

    def global_(frame, evento, arg):
        if frame.f_code.co_filename != ARCHIVO:
            return None
        return local

    # ------------------------------------------------------------------
    # Preparar entorno: salida capturada y input() que lee el cuadro "Entrada"
    # ------------------------------------------------------------------
    def entrada_falsa(indicacion=""):
        sys.stdout.write(str(indicacion))
        linea = sys.stdin.readline()
        if linea == "":
            raise EOFError("No hay más datos de entrada (escríbelos en el cuadro «Entrada»).")
        return linea.rstrip("\n")

    error = None
    try:
        compilado = compile(codigo, ARCHIVO, "exec")
    except SyntaxError as e:
        return json.dumps(
            {
                "pasos": [],
                "salida": "",
                "truncado": None,
                "error": {"tipo": "SyntaxError", "msg": str(e.msg), "linea": e.lineno or 1},
            },
            ensure_ascii=False,
        )

    viejo = (sys.stdout, sys.stdin, builtins.input)
    sys.stdout = _Captura(salida, cont)
    sys.stdin = io.StringIO(entrada)
    builtins.input = entrada_falsa
    entorno = {"__name__": "__main__", "__builtins__": builtins}
    sys.settrace(global_)
    try:
        exec(compilado, entorno)
    except _Limite:
        pass
    except BaseException as e:  # el error del estudiante: lo mostramos, no lo propagamos
        linea = None
        tb = e.__traceback__
        while tb is not None:
            if tb.tb_frame.f_code.co_filename == ARCHIVO:
                linea = tb.tb_lineno
            tb = tb.tb_next
        error = {"tipo": type(e).__name__, "msg": str(e), "linea": linea}
    finally:
        sys.settrace(None)
        sys.stdout, sys.stdin, builtins.input = viejo

    if error and error["linea"] and pasos:
        ultimo = pasos[-1]
        pasos.append({"k": "error", "l": error["linea"], "pila": ultimo["pila"], "s": cont["n"]})
    return json.dumps(
        {"pasos": pasos, "salida": "".join(salida), "truncado": estado["motivo"], "error": error},
        ensure_ascii=False,
    )