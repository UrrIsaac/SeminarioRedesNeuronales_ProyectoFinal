"""
Visualizaciones para enseñar (lógica, sin interfaz).

Los pasos de cada animación los calcula Python de forma determinista, NO el modelo de
lenguaje: así la visualización siempre es correcta. Cada algoritmo devuelve una lista de
"cuadros" que visual_html.py dibuja en el navegador.

Un cuadro es un diccionario con:
    escena   "arreglo" | "cuadricula" | "grafo" | "arbol" | "lista"
    nota     texto que explica el paso
    linea    (opcional) línea del pseudocódigo que se está ejecutando
    estados  {elemento: estado}, por ejemplo {"3": "comparando"}
    vars     (opcional) variables a mostrar
    aux      (opcional) paneles extra, como la cola o la pila
    ...      y los datos propios de cada escena
"""

import heapq
import math
import random
import re
import unicodedata
from collections import deque

MAX_ORDEN = 14
MAX_CUADROS = 600


# ======================================================================
# Utilidades
# ======================================================================

def _txt(v):
    if isinstance(v, float) and v == int(v):
        v = int(v)
    return str(v)


def _cuadro(escena, nota, linea=None, estados=None, vars=None, aux=None, **extra):
    c = {"escena": escena, "nota": nota}
    if linea is not None:
        c["linea"] = linea
    c["estados"] = {str(k): v for k, v in (estados or {}).items()}
    if vars:
        c["vars"] = {str(k): _txt(v) for k, v in vars.items()}
    if aux:
        c["aux"] = aux
    c.update(extra)
    return c


def _panel(nombre, items, tipo="lista", destacar=None):
    return {"nombre": nombre, "tipo": tipo, "items": [_txt(i) for i in items], "destacar": destacar}


def _enteros(texto, minimo, maximo, que="La lista"):
    partes = [p for p in re.split(r"[,\s;]+", str(texto).strip()) if p]
    try:
        vals = [int(p) for p in partes]
    except ValueError:
        raise ValueError(f"{que}: escribe solo números enteros separados por comas o espacios.")
    if not minimo <= len(vals) <= maximo:
        raise ValueError(f"{que}: escribe entre {minimo} y {maximo} números (ahora hay {len(vals)}).")
    if any(abs(v) > 999 for v in vals):
        raise ValueError(f"{que}: usa números entre -999 y 999.")
    return vals


def _entero(texto, que):
    try:
        return int(str(texto).strip())
    except ValueError:
        raise ValueError(f"{que}: escribe un número entero.")


def _arreglo(a, nota, linea, estados=None, punteros=None, aux=None, vars=None):
    estilo = "celdas" if min(a) < 0 else "barras"
    ptr = {k: v for k, v in (punteros or {}).items() if v is not None and 0 <= v < len(a)}
    return _cuadro("arreglo", nota, linea, estados, vars, aux, valores=list(a), punteros=ptr, estilo=estilo)


# ======================================================================
# Ordenamiento
# ======================================================================

PSEUDO_BURBUJA = [
    "para i desde 0 hasta n-2:",
    "    para j desde 0 hasta n-i-2:",
    "        si a[j] > a[j+1]:",
    "            intercambiar a[j] y a[j+1]",
    "    a[n-1-i] ya está en su lugar",
]


def burbuja(p):
    a = _enteros(p["valores"], 2, MAX_ORDEN)
    n, fr, listo = len(a), [], set()

    def cuadro(nota, linea, est=None, ptr=None):
        e = {k: "listo" for k in listo}
        e.update(est or {})
        fr.append(_arreglo(a, nota, linea, e, ptr))

    cuadro("Arreglo inicial. Compararemos pares vecinos y empujaremos el mayor hacia la derecha.", None)
    for i in range(n - 1):
        for j in range(n - i - 1):
            cuadro(f"Comparamos a[{j}] = {a[j]} con a[{j+1}] = {a[j+1]}.", 2,
                   {j: "comparando", j + 1: "comparando"}, {"j": j})
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
                cuadro(f"{a[j+1]} es mayor que {a[j]}, así que los intercambiamos.", 3,
                       {j: "intercambio", j + 1: "intercambio"}, {"j": j})
        listo.add(n - 1 - i)
        cuadro(f"Terminó la pasada {i+1}: {a[n-1-i]} ya está en su lugar definitivo.", 4)
    listo.add(0)
    cuadro("¡Arreglo ordenado!", None)
    return fr, PSEUDO_BURBUJA


PSEUDO_SELECCION = [
    "para i desde 0 hasta n-2:",
    "    m = i      (posición del mínimo)",
    "    para j desde i+1 hasta n-1:",
    "        si a[j] < a[m]:  m = j",
    "    intercambiar a[i] y a[m]",
]


def seleccion(p):
    a = _enteros(p["valores"], 2, MAX_ORDEN)
    n, fr, listo = len(a), [], set()

    def cuadro(nota, linea, est=None, ptr=None):
        e = {k: "listo" for k in listo}
        e.update(est or {})
        fr.append(_arreglo(a, nota, linea, e, ptr))

    cuadro("Arreglo inicial. En cada vuelta buscaremos el menor de la parte sin ordenar.", None)
    for i in range(n - 1):
        m = i
        cuadro(f"Vuelta {i+1}: suponemos que el mínimo es a[{i}] = {a[m]}.", 1, {i: "pivote"}, {"i": i, "m": m})
        for j in range(i + 1, n):
            if a[j] < a[m]:
                m = j
                nota = f"a[{j}] = {a[j]} es menor que el mínimo actual: ¡nuevo mínimo!"
                est = {i: "activo", m: "pivote"}
            else:
                nota = f"a[{j}] = {a[j]} no es menor que {a[m]}."
                est = {i: "activo", m: "pivote", j: "comparando"}
            cuadro(nota, 3, est, {"i": i, "m": m, "j": j})
        if m != i:
            a[i], a[m] = a[m], a[i]
            cuadro(f"Intercambiamos a[{i}] con a[{m}]: el mínimo {a[i]} va a su lugar.", 4,
                   {i: "intercambio", m: "intercambio"}, {"i": i, "m": m})
        else:
            cuadro(f"El mínimo {a[i]} ya estaba en su lugar.", 4, {i: "activo"})
        listo.add(i)
    listo.add(n - 1)
    cuadro("¡Arreglo ordenado!", None)
    return fr, PSEUDO_SELECCION


PSEUDO_INSERCION = [
    "para i desde 1 hasta n-1:",
    "    clave = a[i]",
    "    j = i - 1",
    "    mientras j >= 0 y a[j] > clave:",
    "        a[j+1] = a[j];  j = j - 1",
    "    a[j+1] = clave",
]


def insercion(p):
    a = _enteros(p["valores"], 2, MAX_ORDEN)
    n, fr = len(a), []

    def cuadro(nota, linea, i, hueco, extra=None, ptr=None, clave=None):
        e = {k: "listo" for k in range(i + 1) if k != hueco}
        e[hueco] = "activo"
        e.update(extra or {})
        fr.append(_arreglo(a, nota, linea, e, ptr, vars={"clave": clave} if clave is not None else None))

    fr.append(_arreglo(a, "Arreglo inicial. La parte izquierda irá quedando ordenada.", None, {0: "listo"}))
    for i in range(1, n):
        clave, hueco, j = a[i], i, i - 1
        cuadro(f"Tomamos clave = a[{i}] = {clave}: la insertaremos en la parte ordenada.", 1, i, hueco, ptr={"i": i}, clave=clave)
        while j >= 0 and a[j] > clave:
            cuadro(f"a[{j}] = {a[j]} es mayor que {clave}: hay que correrlo a la derecha.", 3, i, hueco,
                   {j: "comparando"}, {"j": j}, clave)
            a[j + 1] = a[j]
            hueco = j
            cuadro(f"Copiamos {a[j+1]} una posición a la derecha. El hueco queda en la posición {hueco}.", 4, i, hueco,
                   {hueco + 1: "intercambio"}, {"j": j}, clave)
            j -= 1
        if j >= 0:
            cuadro(f"a[{j}] = {a[j]} ya no es mayor que {clave}: dejamos de correr elementos.", 3, i, hueco,
                   {j: "comparando"}, {"j": j}, clave)
        a[hueco] = clave
        cuadro(f"Colocamos la clave {clave} en la posición {hueco}.", 5, i, hueco, clave=clave)
    fr.append(_arreglo(a, "¡Arreglo ordenado!", None, {k: "listo" for k in range(n)}))
    return fr, PSEUDO_INSERCION


PSEUDO_MERGE = [
    "mergesort(l, r):",
    "    si l >= r: devolver",
    "    m = (l + r) / 2",
    "    mergesort(l, m);  mergesort(m+1, r)",
    "    mezclar(l, m, r)",
    "mezclar: mientras queden elementos en las dos mitades,",
    "    copiar el menor de los dos frentes y avanzar en su mitad",
    "    luego copiar lo que sobre de la otra mitad",
]


def merge_sort(p):
    a = _enteros(p["valores"], 2, MAX_ORDEN)
    n, fr = len(a), []

    def rango(l, r):
        return {k: "rango" for k in range(l, r + 1)}

    def cuadro(nota, linea, est=None, aux=None):
        fr.append(_arreglo(a, nota, linea, est, None, aux))

    def mezclar(l, m, r):
        izq, der = a[l:m + 1], a[m + 1:r + 1]
        i = j = 0
        k = l
        cuadro(f"Mezclamos las mitades ordenadas {izq} y {der}.", 4, rango(l, r),
               [_panel("Mitad izquierda", izq, destacar=0), _panel("Mitad derecha", der, destacar=0)])
        while i < len(izq) and j < len(der):
            if izq[i] <= der[j]:
                nota = f"Comparamos {izq[i]} y {der[j]}: gana {izq[i]} (la izquierda)."
                a[k] = izq[i]
                i += 1
            else:
                nota = f"Comparamos {izq[i]} y {der[j]}: gana {der[j]} (la derecha)."
                a[k] = der[j]
                j += 1
            est = rango(l, r)
            est[k] = "activo"
            cuadro(nota + f" Lo escribimos en la posición {k}.", 6, est,
                   [_panel("Mitad izquierda", izq, destacar=i if i < len(izq) else None),
                    _panel("Mitad derecha", der, destacar=j if j < len(der) else None)])
            k += 1
        while i < len(izq) or j < len(der):
            lado, val = ("izquierda", izq[i]) if i < len(izq) else ("derecha", der[j])
            a[k] = val
            i, j = (i + 1, j) if lado == "izquierda" else (i, j + 1)
            est = rango(l, r)
            est[k] = "activo"
            cuadro(f"Solo queda la mitad {lado}: copiamos {val} a la posición {k}.", 7, est,
                   [_panel("Mitad izquierda", izq, destacar=i if i < len(izq) else None),
                    _panel("Mitad derecha", der, destacar=j if j < len(der) else None)])
            k += 1

    def ms(l, r):
        if l >= r:
            return
        m = (l + r) // 2
        cuadro(f"Dividimos la parte [{l}..{r}] en [{l}..{m}] y [{m+1}..{r}].", 2, rango(l, r))
        ms(l, m)
        ms(m + 1, r)
        mezclar(l, m, r)

    cuadro("Arreglo inicial. Dividiremos a la mitad hasta tener un solo elemento y luego mezclaremos.", None)
    ms(0, n - 1)
    fr.append(_arreglo(a, "¡Arreglo ordenado!", None, {k: "listo" for k in range(n)}))
    return fr, PSEUDO_MERGE


PSEUDO_QUICK = [
    "quicksort(lo, hi):",
    "    si lo >= hi: devolver",
    "    pivote = a[hi];   i = lo - 1",
    "    para j desde lo hasta hi-1:",
    "        si a[j] <= pivote:  i = i+1;  intercambiar a[i] y a[j]",
    "    intercambiar a[i+1] y a[hi]    (el pivote queda en su lugar)",
    "    quicksort(lo, i);   quicksort(i+2, hi)",
]


def quick_sort(p):
    a = _enteros(p["valores"], 2, MAX_ORDEN)
    n, fr, fijos = len(a), [], set()

    def cuadro(nota, linea, lo=None, hi=None, est=None, ptr=None):
        e = {k: "listo" for k in fijos}
        if lo is not None:
            for k in range(lo, hi + 1):
                if k not in fijos:
                    e[k] = "rango"
        e.update(est or {})
        fr.append(_arreglo(a, nota, linea, e, ptr))

    def qs(lo, hi):
        if lo > hi:
            return
        if lo == hi:
            fijos.add(lo)
            cuadro(f"La parte [{lo}..{hi}] tiene un solo elemento: {a[lo]} ya está en su lugar.", 1)
            return
        piv, i = a[hi], lo - 1
        cuadro(f"Trabajamos en [{lo}..{hi}]. Elegimos como pivote el último: {piv}.", 2, lo, hi, {hi: "pivote"}, {"lo": lo, "hi": hi})
        for j in range(lo, hi):
            cuadro(f"Comparamos a[{j}] = {a[j]} con el pivote {piv}.", 4, lo, hi,
                   {hi: "pivote", j: "comparando"}, {"i": i, "j": j})
            if a[j] <= piv:
                i += 1
                if i != j:
                    a[i], a[j] = a[j], a[i]
                    cuadro(f"{a[i]} ≤ {piv}: pasa a la zona de los menores (intercambiamos posiciones {i} y {j}).", 4, lo, hi,
                           {hi: "pivote", i: "intercambio", j: "intercambio"}, {"i": i, "j": j})
                else:
                    cuadro(f"{a[j]} ≤ {piv}: ya está en la zona de los menores.", 4, lo, hi,
                           {hi: "pivote", j: "activo"}, {"i": i, "j": j})
        a[i + 1], a[hi] = a[hi], a[i + 1]
        fijos.add(i + 1)
        cuadro(f"Ponemos el pivote {piv} en la posición {i+1}: a su izquierda hay menores o iguales y a su derecha mayores.", 5, lo, hi,
               {i + 1: "listo"}, {"p": i + 1})
        qs(lo, i)
        qs(i + 2, hi)

    cuadro("Arreglo inicial. Elegiremos un pivote y repartiremos los demás a sus lados.", None)
    qs(0, n - 1)
    fr.append(_arreglo(a, "¡Arreglo ordenado!", None, {k: "listo" for k in range(n)}))
    return fr, PSEUDO_QUICK


PSEUDO_BINARIA = [
    "lo = 0;   hi = n - 1",
    "mientras lo <= hi:",
    "    mid = (lo + hi) / 2",
    "    si a[mid] == objetivo: ¡encontrado!",
    "    si a[mid] < objetivo:  lo = mid + 1",
    "    si no:  hi = mid - 1",
    "el objetivo no está en el arreglo",
]


def busqueda_binaria(p):
    a = sorted(_enteros(p["valores"], 2, 16))
    x = _entero(p["objetivo"], "El número a buscar")
    lo, hi, fr = 0, len(a) - 1, []

    def cuadro(nota, linea, mid=None, extra=None):
        e = {k: "descartado" for k in range(len(a)) if k < lo or k > hi}
        if mid is not None:
            e[mid] = "activo"
        e.update(extra or {})
        fr.append(_arreglo(a, nota, linea, e, {"lo": lo, "mid": mid, "hi": hi}, vars={"objetivo": x}))

    fr.append(_arreglo(a, f"La búsqueda binaria necesita el arreglo ordenado (lo ordenamos). Buscamos {x}.", 0,
                       {}, {"lo": lo, "hi": hi}, vars={"objetivo": x}))
    while lo <= hi:
        mid = (lo + hi) // 2
        cuadro(f"Miramos el elemento del medio: a[{mid}] = {a[mid]}.", 2, mid)
        if a[mid] == x:
            cuadro(f"¡{a[mid]} es el objetivo! Lo encontramos en la posición {mid}.", 3, mid, {mid: "listo"})
            return fr, PSEUDO_BINARIA
        if a[mid] < x:
            nota = f"{a[mid]} < {x}: el objetivo está a la derecha. Descartamos la mitad izquierda."
            linea = 4
            lo = mid + 1
        else:
            nota = f"{a[mid]} > {x}: el objetivo está a la izquierda. Descartamos la mitad derecha."
            linea = 5
            hi = mid - 1
        cuadro(nota, linea, None)
    cuadro(f"El rango quedó vacío: {x} no está en el arreglo.", 6)
    return fr, PSEUDO_BINARIA


# ======================================================================
# Grafos
# ======================================================================

def _leer_grafo(texto, dirigido, pesos):
    nodos, aristas, vistos = [], [], set()
    for tok in re.split(r"[,;\n]+", str(texto)):
        tok = tok.strip()
        if not tok:
            continue
        m = re.fullmatch(r"([^\s:\-]+)\s*-\s*([^\s:\-]+)(?:\s*:\s*(\d+))?", tok)
        if not m:
            raise ValueError(f"No entendí la arista «{tok}». Usa el formato A-B (o A-B:5 si tiene peso).")
        u, v, w = m.group(1), m.group(2), m.group(3)
        if u == v:
            raise ValueError("Una arista no puede unir un nodo consigo mismo.")
        for x in (u, v):
            if x not in nodos:
                nodos.append(x)
        clave = (u, v) if dirigido else tuple(sorted((u, v), key=nodos.index))
        if clave in vistos:
            continue
        vistos.add(clave)
        aristas.append((u, v, int(w) if w is not None else (1 if pesos else None)))
    if not aristas:
        raise ValueError("Escribe al menos una arista, por ejemplo A-B.")
    if len(nodos) > 12:
        raise ValueError("Usa como máximo 12 nodos.")
    return nodos, aristas


class _G:
    """Un grafo listo para animar: listas de adyacencia y geometría circular."""

    def __init__(self, texto, dirigido, pesos):
        self.nodos, self.aristas = _leer_grafo(texto, dirigido, pesos)
        self.dir = dirigido
        self.idx = {n: i for i, n in enumerate(self.nodos)}
        self.ady = {n: [] for n in self.nodos}
        for u, v, w in self.aristas:
            self.ady[u].append((v, w))
            if not dirigido:
                self.ady[v].append((u, w))
        for n in self.ady:
            self.ady[n].sort(key=lambda t: self.idx[t[0]])
        k = len(self.nodos)
        self.geom = {
            "nodos": [
                {"id": n, "x": round(300 + 130 * math.cos(2 * math.pi * i / k - math.pi / 2)),
                 "y": round(160 + 105 * math.sin(2 * math.pi * i / k - math.pi / 2))}
                for i, n in enumerate(self.nodos)
            ],
            "aristas": [{"k": self.clave(u, v), "a": u, "b": v, "peso": w} for u, v, w in self.aristas],
            "dirigido": dirigido,
        }

    def clave(self, u, v):
        if self.dir:
            return f"{u}>{v}"
        a, b = sorted((u, v), key=self.idx.get)
        return f"{a}|{b}"

    def nodo(self, texto):
        n = str(texto).strip()
        if n not in self.idx:
            raise ValueError(f"El nodo de inicio «{n}» no está en el grafo (nodos: {', '.join(self.nodos)}).")
        return n

    def cuadro(self, nota, linea, est_n, est_a, etiquetas=None, aux=None, vars=None):
        return _cuadro("grafo", nota, linea, est_n, vars, aux, grafo=self.geom,
                       estados_aristas=est_a, etiquetas={k: _txt(v) for k, v in (etiquetas or {}).items()})


PSEUDO_BFS = [
    "cola = [inicio];   visitado[inicio] = verdadero;   dist[inicio] = 0",
    "mientras la cola no esté vacía:",
    "    u = sacar el primero de la cola",
    "    para cada vecino v de u:",
    "        si v no está visitado:",
    "            visitado[v] = verdadero;  dist[v] = dist[u] + 1",
    "            meter v al final de la cola",
]


def bfs_grafo(p):
    g = _G(p["aristas"], p["tipo"] == "Dirigido", False)
    ini = g.nodo(p["inicio"])
    dist, cola, listo, tree, orden, fr = {ini: 0}, deque([ini]), set(), set(), [ini], []

    def cuadro(nota, linea, actual=None, arista=None, vars=None):
        est = {n: "cola" for n in dist}
        est.update({n: "listo" for n in listo})
        if actual is not None:
            est[actual] = "activo"
        ea = {k: "camino" for k in tree}
        if arista:
            ea[g.clave(*arista)] = "activo"
        fr.append(g.cuadro(nota, linea, est, ea, dist,
                           [_panel("Cola", cola, "cola"), _panel("Orden de visita", orden)], vars))

    cuadro(f"Empezamos en {ini}: lo marcamos como visitado (distancia 0) y lo metemos a la cola.", 0)
    while cola:
        u = cola.popleft()
        cuadro(f"Sacamos {u} del frente de la cola (distancia {dist[u]}). Revisamos sus vecinos.", 2, u, vars={"u": u})
        for v, _ in g.ady[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                cola.append(v)
                orden.append(v)
                tree.add(g.clave(u, v))
                cuadro(f"{v} no estaba visitado: su distancia es {dist[u]} + 1 = {dist[v]}. Lo metemos al final de la cola.", 5,
                       u, (u, v), {"u": u, "v": v})
            else:
                cuadro(f"{v} ya fue descubierto antes: lo ignoramos.", 4, u, (u, v), {"u": u, "v": v})
        listo.add(u)
    cuadro(f"La cola quedó vacía: BFS terminó. Cada número es la distancia mínima (en aristas) desde {ini}. "
           "Los nodos sin número no son alcanzables.", 1)
    return fr, PSEUDO_BFS


PSEUDO_DFS = [
    "dfs(u):",
    "    visitado[u] = verdadero",
    "    para cada vecino v de u:",
    "        si v ya está visitado: ignorarlo",
    "        si no: dfs(v)",
    "    u quedó completamente explorado",
]


def dfs_grafo(p):
    g = _G(p["aristas"], p["tipo"] == "Dirigido", False)
    ini = g.nodo(p["inicio"])
    visit, listo, camino, tree, orden, fr = set(), set(), [], set(), [], []

    def cuadro(nota, linea, actual=None, arista=None):
        est = {n: "visitado" for n in visit}
        est.update({n: "listo" for n in listo})
        if actual is not None:
            est[actual] = "activo"
        ea = {k: "camino" for k in tree}
        if arista:
            ea[g.clave(*arista)] = "activo"
        etq = {n: i + 1 for i, n in enumerate(orden)}
        fr.append(g.cuadro(nota, linea, est, ea, etq,
                           [_panel("Pila de llamadas", camino, "pila"), _panel("Orden de visita", orden)]))

    def dfs(u):
        visit.add(u)
        camino.append(u)
        orden.append(u)
        cuadro(f"Entramos a dfs({u}): lo marcamos como visitado (lugar {len(orden)}).", 1, u)
        for v, _ in g.ady[u]:
            if v not in visit:
                tree.add(g.clave(u, v))
                cuadro(f"{v} no ha sido visitado: bajamos a dfs({v}).", 4, u, (u, v))
                dfs(v)
                cuadro(f"Regresamos a dfs({u}) porque dfs({v}) terminó.", 2, u)
            else:
                cuadro(f"{v} ya fue visitado: no volvemos a entrar.", 3, u, (u, v))
        camino.pop()
        listo.add(u)
        cuadro(f"dfs({u}) terminó: {u} quedó completamente explorado.", 5, camino[-1] if camino else None)

    dfs(ini)
    cuadro("DFS terminó. Los números indican el orden en que se visitó cada nodo.", None)
    return fr, PSEUDO_DFS


PSEUDO_DIJKSTRA = [
    "dist[todos] = ∞;   dist[inicio] = 0;   cola = [(0, inicio)]",
    "mientras la cola de prioridad no esté vacía:",
    "    (d, u) = sacar el de menor distancia",
    "    si d > dist[u]: continuar     (entrada vieja)",
    "    para cada vecino v con peso w:",
    "        si dist[u] + w < dist[v]:",
    "            dist[v] = dist[u] + w;  meter (dist[v], v) en la cola",
]


def dijkstra(p):
    g = _G(p["aristas"], p["tipo"] == "Dirigido", True)
    ini = g.nodo(p["inicio"])
    INF = math.inf
    dist = {n: INF for n in g.nodos}
    dist[ini] = 0
    prev, hecho, pq, fr = {}, set(), [(0, g.idx[ini], ini)], []

    def cuadro(nota, linea, actual=None, arista=None, vars=None):
        est = {n: "cola" for _, _, n in pq}
        est.update({n: "listo" for n in hecho})
        if actual is not None:
            est[actual] = "activo"
        ea = {g.clave(prev[n], n): "camino" for n in hecho if n in prev}
        if arista:
            ea[g.clave(*arista)] = "activo"
        etq = {n: ("∞" if d == INF else d) for n, d in dist.items()}
        fr.append(g.cuadro(nota, linea, est, ea, etq,
                           [_panel("Cola de prioridad (nodo:dist)", [f"{n}:{d}" for d, _, n in sorted(pq)], "cola")], vars))

    cuadro(f"La distancia a {ini} es 0 y al resto ∞. Metemos ({ini}, 0) a la cola de prioridad.", 0)
    while pq:
        d, _, u = heapq.heappop(pq)
        if d > dist[u]:
            cuadro(f"Sacamos ({u}, {d}), pero ya conocemos una distancia mejor ({dist[u]}): entrada vieja, la descartamos.", 3)
            continue
        hecho.add(u)
        cuadro(f"Sacamos {u}: {d} es la menor distancia pendiente, así que ya es definitiva.", 2, u, vars={"u": u, "d": d})
        for v, w in g.ady[u]:
            if v in hecho:
                cuadro(f"{v} ya tiene distancia definitiva: lo saltamos.", 4, u, (u, v), {"u": u, "v": v})
                continue
            nuevo = dist[u] + w
            if nuevo < dist[v]:
                antes = "∞" if dist[v] == INF else dist[v]
                dist[v], prev[v] = nuevo, u
                heapq.heappush(pq, (nuevo, g.idx[v], v))
                cuadro(f"Por {u} llegamos a {v} con {dist[u]} + {w} = {nuevo}, mejor que {antes}: actualizamos.", 6,
                       u, (u, v), {"u": u, "v": v, "w": w})
            else:
                cuadro(f"Por {u} llegaríamos a {v} con {dist[u]} + {w} = {nuevo}, que no mejora {dist[v]}.", 5,
                       u, (u, v), {"u": u, "v": v, "w": w})
    cuadro("Terminó: cada número es la distancia mínima desde el inicio. Las aristas verdes forman el árbol de caminos mínimos.", 1)
    return fr, PSEUDO_DIJKSTRA


# ======================================================================
# Cuadrículas
# ======================================================================

DIRS = [(-1, 0, "arriba"), (0, 1, "derecha"), (1, 0, "abajo"), (0, -1, "izquierda")]


def _leer_cuadricula(texto, validos):
    filas = [l.strip() for l in str(texto).splitlines() if l.strip()]
    if not filas:
        raise ValueError("Escribe la cuadrícula: una fila por línea.")
    if len(filas) > 12 or len(filas[0]) > 16:
        raise ValueError("La cuadrícula puede tener hasta 12 filas y 16 columnas.")
    if any(len(f) != len(filas[0]) for f in filas):
        raise ValueError("Todas las filas deben medir lo mismo.")
    malos = sorted({c for f in filas for c in f if c not in validos})
    if malos:
        raise ValueError(f"Caracteres no válidos: {' '.join(malos)}. Usa solo: {' '.join(validos)}")
    return [list(f) for f in filas]


PSEUDO_CUADRICULA = [
    "cola = [S];   dist[S] = 0",
    "mientras la cola no esté vacía:",
    "    (r, c) = sacar el primero de la cola",
    "    para cada vecino (arriba, derecha, abajo, izquierda):",
    "        si está dentro, no es muro y no se ha visitado:",
    "            dist[vecino] = dist[r][c] + 1;  meterlo a la cola",
    "al llegar a T, seguir los 'padres' hacia atrás para sacar el camino",
]


def bfs_cuadricula(p):
    g = _leer_cuadricula(p["cuadricula"], ".#ST")
    R, C = len(g), len(g[0])
    s = [(r, c) for r in range(R) for c in range(C) if g[r][c] == "S"]
    t = [(r, c) for r in range(R) for c in range(C) if g[r][c] == "T"]
    if len(s) != 1 or len(t) != 1:
        raise ValueError("Debe haber exactamente una S (inicio) y una T (destino).")
    s, t = s[0], t[0]
    dist, pred, cola, listo, fr = {s: 0}, {}, deque([s]), set(), []

    def cuadro(nota, linea, actual=None, camino=(), vars=None):
        celdas, est = [], {}
        for r in range(R):
            fila = []
            for c in range(C):
                k, ch = f"{r},{c}", g[r][c]
                if ch == "#":
                    est[k] = "obstaculo"
                    fila.append("")
                    continue
                if (r, c) in dist:
                    est[k] = "listo" if (r, c) in listo else "cola"
                fila.append(str(dist[(r, c)]) if (r, c) in dist else ("T" if ch == "T" else ""))
                if ch == "S":
                    est[k], fila[-1] = "fuente", "S"
                if ch == "T":
                    est[k] = "destino"
                    fila[-1] = "T" if (r, c) not in dist else f"T={dist[(r, c)]}"
            celdas.append(fila)
        for cel in camino:
            est[f"{cel[0]},{cel[1]}"] = "camino"
        if actual is not None:
            est[f"{actual[0]},{actual[1]}"] = "activo"
        fr.append(_cuadro("cuadricula", nota, linea, est, vars, [_panel("Cola", [f"({r},{c})" for r, c in cola], "cola")],
                          celdas=celdas))

    cuadro("S es el inicio y T el destino. Los números serán la distancia mínima desde S.", 0)
    encontrado = False
    while cola and not encontrado:
        r, c = cola.popleft()
        nuevas = []
        for dr, dc, nombre in DIRS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < R and 0 <= nc < C and g[nr][nc] != "#" and (nr, nc) not in dist:
                dist[(nr, nc)] = dist[(r, c)] + 1
                pred[(nr, nc)] = (r, c)
                cola.append((nr, nc))
                nuevas.append(f"{nombre} ({nr},{nc})")
                if (nr, nc) == t:
                    encontrado = True
        listo.add((r, c))
        desc = ", ".join(nuevas) if nuevas else "ninguna celda nueva"
        cuadro(f"Sacamos ({r},{c}) con distancia {dist[(r, c)]}. Descubrimos: {desc}.", 2, (r, c), vars={"celda": f"({r},{c})"})
    if not encontrado:
        cuadro("La cola se vació sin llegar a T: no hay camino posible.", 1)
        return fr, PSEUDO_CUADRICULA
    camino, cur = [], pred[t]
    while cur != s:
        camino.append(cur)
        cur = pred[cur]
    cuadro(f"¡Llegamos a T! La distancia mínima es {dist[t]} pasos. Reconstruimos el camino con el 'padre' de cada celda.", 6,
           camino=camino, vars={"distancia": dist[t]})
    return fr, PSEUDO_CUADRICULA


PSEUDO_PROPAGACION = [
    "cola = [todas las fuentes F];   nivel[F] = 0",
    "mientras la cola no esté vacía:",
    "    procesar TODO el nivel actual (las celdas que hay ahora en la cola):",
    "        para cada celda y cada vecino libre sin visitar:",
    "            nivel[vecino] = nivel[celda] + 1",
    "            meter vecino a la cola",
    "tiempo total = el mayor nivel alcanzado",
]


def propagacion(p):
    g = _leer_cuadricula(p["cuadricula"], ".#F")
    R, C = len(g), len(g[0])
    fuentes = [(r, c) for r in range(R) for c in range(C) if g[r][c] == "F"]
    if not fuentes:
        raise ValueError("Pon al menos una F (fuente) en la cuadrícula.")
    nivel, cola, listo, fr = {f: 0 for f in fuentes}, deque(fuentes), set(), []

    def cuadro(nota, linea, activos=(), vars=None):
        celdas, est = [], {}
        for r in range(R):
            fila = []
            for c in range(C):
                k = f"{r},{c}"
                if g[r][c] == "#":
                    est[k] = "obstaculo"
                    fila.append("")
                    continue
                if (r, c) in nivel:
                    est[k] = "listo" if (r, c) in listo else "cola"
                    fila.append("F" if g[r][c] == "F" else str(nivel[(r, c)]))
                else:
                    fila.append("")
                if g[r][c] == "F":
                    est[k] = "fuente"
            celdas.append(fila)
        for cel in activos:
            if g[cel[0]][cel[1]] != "F":
                est[f"{cel[0]},{cel[1]}"] = "activo"
        fr.append(_cuadro("cuadricula", nota, linea, est, vars,
                          [_panel("Cola", [f"({r},{c})" for r, c in cola], "cola")], celdas=celdas))

    cuadro("Todas las fuentes F entran juntas a la cola con tiempo 0: es un BFS que empieza en varios puntos a la vez.", 0)
    t = 0
    while cola:
        lote = [cola.popleft() for _ in range(len(cola))]
        cuadro(f"Minuto {t}: sacamos de la cola las {len(lote)} celdas de este nivel.", 2, lote, {"minuto": t})
        nuevas = []
        for r, c in lote:
            for dr, dc, _ in DIRS:
                nr, nc = r + dr, c + dc
                if 0 <= nr < R and 0 <= nc < C and g[nr][nc] == "." and (nr, nc) not in nivel:
                    nivel[(nr, nc)] = nivel[(r, c)] + 1
                    cola.append((nr, nc))
                    nuevas.append((nr, nc))
        listo.update(lote)
        if nuevas:
            t += 1
            cuadro(f"Minuto {t}: la propagación llega a {len(nuevas)} celda(s) nueva(s) y las metemos a la cola.", 5, nuevas, {"minuto": t})
    sin = sum(1 for r in range(R) for c in range(C) if g[r][c] == "." and (r, c) not in nivel)
    cuadro(f"La cola se vació. Tiempo total: {t} minuto(s). Celdas libres que nunca se alcanzaron: {sin}.", 6,
           vars={"tiempo total": t, "sin alcanzar": sin})
    return fr, PSEUDO_PROPAGACION


# ======================================================================
# Árboles
# ======================================================================

class _Nodo:
    __slots__ = ("id", "txt", "v", "l", "r", "x", "y")

    def __init__(self, id_, txt, v=None):
        self.id, self.txt, self.v, self.l, self.r, self.x, self.y = id_, txt, v, None, None, 0, 0


def _layout(raiz):
    """Posición de cada nodo: x = orden inorden, y = profundidad."""
    cont = [0]

    def asignar(n, d):
        if n is None:
            return
        asignar(n.l, d + 1)
        n.x, n.y = cont[0], d
        cont[0] += 1
        asignar(n.r, d + 1)

    asignar(raiz, 0)
    nodos = []

    def reunir(n, padre):
        if n is None:
            return
        nodos.append({"id": n.id, "txt": n.txt, "x": n.x, "y": n.y, "p": padre})
        reunir(n.l, n.id)
        reunir(n.r, n.id)

    reunir(raiz, None)
    return nodos


def _cuadro_arbol(raiz, nota, linea, est=None, est_a=None, aux=None, vars=None):
    return _cuadro("arbol", nota, linea, est, vars, aux, arbol={"nodos": _layout(raiz)}, estados_aristas=est_a or {})


def _insertar_bst(raiz, v, nuevo_id):
    """Inserta sin animar. Devuelve la raíz."""
    if raiz is None:
        return _Nodo(nuevo_id, str(v), v)
    n = raiz
    while True:
        if v == n.v:
            return raiz
        lado = "l" if v < n.v else "r"
        hijo = getattr(n, lado)
        if hijo is None:
            setattr(n, lado, _Nodo(nuevo_id, str(v), v))
            return raiz
        n = hijo


PSEUDO_BST = [
    "insertar(v):",
    "    si el árbol está vacío: v es la raíz",
    "    n = raíz",
    "    repetir:",
    "        si v < n.valor: ir a la izquierda",
    "        si v > n.valor: ir a la derecha",
    "    cuando no haya hijo en ese lado: colgar v ahí",
]


def bst_insertar(p):
    vals = _enteros(p["valores"], 1, 12)
    raiz, fr, sid = None, [], 0
    for v in vals:
        if raiz is None:
            raiz = _Nodo(str(sid), str(v), v)
            sid += 1
            fr.append(_cuadro_arbol(raiz, f"El árbol está vacío: {v} es la raíz.", 1, {raiz.id: "activo"}))
            continue
        n, camino = raiz, []
        fr.append(_cuadro_arbol(raiz, f"Insertamos {v}: empezamos comparando con la raíz.", 2, {raiz.id: "comparando"}))
        while True:
            camino.append(n)
            prev = {x.id: "visitado" for x in camino[:-1]}
            if v == n.v:
                fr.append(_cuadro_arbol(raiz, f"{v} ya está en el árbol: no se repite.", 3, {**prev, n.id: "comparando"}))
                break
            izq = v < n.v
            hijo = n.l if izq else n.r
            fr.append(_cuadro_arbol(raiz, f"{v} {'<' if izq else '>'} {n.v}: vamos a la {'izquierda' if izq else 'derecha'}.",
                                    4 if izq else 5, {**prev, n.id: "comparando"}))
            if hijo is None:
                nuevo = _Nodo(str(sid), str(v), v)
                sid += 1
                setattr(n, "l" if izq else "r", nuevo)
                fr.append(_cuadro_arbol(raiz, f"No hay hijo {'izquierdo' if izq else 'derecho'}: {v} queda ahí, colgando de {n.v}.", 6,
                                        {**prev, n.id: "visitado", nuevo.id: "activo"}))
                break
            n = hijo
    fr.append(_cuadro_arbol(raiz, "Listo. Fíjate que, con este orden de inserción, el árbol quedó con esta forma.", None))
    return fr, PSEUDO_BST


RECORRIDOS = {
    "Inorden": (["inorden(n):", "    si n es vacío: volver", "    inorden(n.izquierdo)",
                 "    visitar n   (añadirlo al resultado)", "    inorden(n.derecho)"], 3),
    "Preorden": (["preorden(n):", "    si n es vacío: volver", "    visitar n   (añadirlo al resultado)",
                  "    preorden(n.izquierdo)", "    preorden(n.derecho)"], 2),
    "Postorden": (["postorden(n):", "    si n es vacío: volver", "    postorden(n.izquierdo)",
                   "    postorden(n.derecho)", "    visitar n   (añadirlo al resultado)"], 4),
    "Por niveles": (["cola = [raíz]", "mientras la cola no esté vacía:", "    n = sacar el primero de la cola",
                     "    visitar n   (añadirlo al resultado)", "    meter n.izquierdo y n.derecho a la cola"], 3),
}


def arbol_recorridos(p):
    vals = _enteros(p["valores"], 1, 12)
    tipo = str(p["orden"]).split(" ")[0] if not str(p["orden"]).startswith("Por niveles") else "Por niveles"
    pseudo, linea_visita = RECORRIDOS[tipo]
    raiz = None
    for i, v in enumerate(vals):
        raiz = _insertar_bst(raiz, v, str(i))
    fr, camino, listo, resultado = [], [], set(), []

    def cuadro(nota, linea, actual=None, extra=None, aux_extra=None):
        est = {n.id: "visitado" for n in camino}
        est.update({i: "listo" for i in listo})
        est.update(extra or {})
        if actual is not None:
            est[actual.id] = "activo"
        aux = ([_panel("Pila de llamadas", [n.txt for n in camino], "pila")] if tipo != "Por niveles" else []) + (aux_extra or [])
        aux.append(_panel("Resultado", resultado))
        fr.append(_cuadro_arbol(raiz, nota, linea, est, aux=aux))

    cuadro(f"Recorrido {tipo.lower()} del árbol. Vamos a ir anotando los valores en el resultado.", None)
    if tipo == "Por niveles":
        cola = deque([raiz])
        while cola:
            n = cola.popleft()
            resultado.append(n.txt)
            hijos = [h for h in (n.l, n.r) if h is not None]
            cola.extend(hijos)
            cuadro(f"Sacamos {n.txt} de la cola y lo visitamos. Metemos sus hijos: {', '.join(h.txt for h in hijos) or 'ninguno'}.",
                   linea_visita, n, {h.id: "cola" for h in hijos} | {c.id: "cola" for c in cola},
                   [_panel("Cola", [c.txt for c in cola], "cola")])
            listo.add(n.id)
    else:
        def rec(n):
            if n is None:
                return
            camino.append(n)
            cuadro(f"Entramos a {n.txt}.", 0, n)

            def visitar():
                resultado.append(n.txt)
                cuadro(f"Visitamos {n.txt}: lo añadimos al resultado.", linea_visita, n)
                listo.add(n.id)

            if tipo == "Preorden":
                visitar()
            rec(n.l)
            if tipo == "Inorden":
                visitar()
            rec(n.r)
            if tipo == "Postorden":
                visitar()
            camino.pop()

        rec(raiz)
    cuadro(f"Resultado del recorrido {tipo.lower()}: {', '.join(resultado)}.", None)
    return fr, pseudo


# ======================================================================
# Pila y cola
# ======================================================================

PSEUDO_PILA = [
    "push(x):   pila.agregar_al_tope(x)",
    "pop():     si la pila está vacía → error;  si no, quitar y devolver el tope",
]
PSEUDO_COLA = [
    "enqueue(x):   cola.agregar_al_final(x)",
    "dequeue():    si la cola está vacía → error;  si no, quitar y devolver el frente",
]
_ENTRA = {"push", "apilar", "enqueue", "encolar", "meter", "agregar", "add"}
_SALE = {"pop", "desapilar", "dequeue", "desencolar", "sacar", "quitar", "remove"}


def pila_cola(p):
    es_pila = str(p["estructura"]).startswith("Pila")
    nombre = "pila" if es_pila else "cola"
    ops = [o.strip() for o in re.split(r"[,;\n]+", str(p["operaciones"])) if o.strip()]
    if not 1 <= len(ops) <= 20:
        raise ValueError("Escribe entre 1 y 20 operaciones.")
    items, fr = [], []

    def cuadro(nota, linea, est=None, vars=None):
        fr.append(_cuadro("lista", nota, linea, est, vars, items=list(items), tipo=nombre))

    cuadro(f"Estructura vacía. Es una {nombre.upper()}: " + ("el último en entrar es el primero en salir (LIFO)." if es_pila
                                                         else "el primero en entrar es el primero en salir (FIFO)."), None)
    for o in ops:
        partes = o.split()
        verbo = partes[0].lower()
        if verbo in _ENTRA:
            if len(partes) != 2:
                raise ValueError(f"«{o}»: falta el valor, por ejemplo «push 5».")
            items.append(partes[1][:6])
            cuadro(f"{o}: el {partes[1][:6]} entra por {'el tope' if es_pila else 'el final'}.", 0, {len(items) - 1: "activo"})
        elif verbo in _SALE:
            if not items:
                cuadro(f"{o}: la {nombre} está vacía, no hay nada que sacar (error de «underflow»).", 1)
                continue
            pos = len(items) - 1 if es_pila else 0
            cuadro(f"{o}: va a salir {items[pos]} ({'el tope' if es_pila else 'el frente'}).", 1, {pos: "intercambio"})
            x = items.pop(pos)
            cuadro(f"Salió {x}. La {nombre} se reduce.", 1, vars={"salió": x})
        else:
            raise ValueError(f"No conozco la operación «{o}». Usa push/pop (o apilar/desapilar, encolar/desencolar).")
    return fr, (PSEUDO_PILA if es_pila else PSEUDO_COLA)


# ======================================================================
# Programación dinámica y recursión
# ======================================================================

PSEUDO_LCS = [
    "T[i][0] = 0   y   T[0][j] = 0",
    "para i desde 1 hasta m:",
    "    para j desde 1 hasta n:",
    "        si A[i] == B[j]:  T[i][j] = T[i-1][j-1] + 1",
    "        si no:            T[i][j] = max(T[i-1][j], T[i][j-1])",
    "reconstruir: desde T[m][n], seguir las celdas que dieron cada valor",
]


def lcs(p):
    A, B = str(p["a"]).strip(), str(p["b"]).strip()
    for nombre, s in (("La primera cadena", A), ("La segunda cadena", B)):
        if not 1 <= len(s) <= 8 or " " in s:
            raise ValueError(f"{nombre} debe tener entre 1 y 8 caracteres, sin espacios.")
    m, n = len(A), len(B)
    T = [[0] * (n + 1) for _ in range(m + 1)]
    hechas = {(i, 0) for i in range(m + 1)} | {(0, j) for j in range(n + 1)}
    fr = []

    def cuadro(nota, linea, est=None, vars=None):
        celdas = [[str(T[i][j]) if (i, j) in hechas else "" for j in range(n + 1)] for i in range(m + 1)]
        fr.append(_cuadro("cuadricula", nota, linea, est, vars, celdas=celdas,
                          filas_etq=[""] + list(A), cols_etq=[""] + list(B)))

    cuadro("Tabla de la subsecuencia común más larga (LCS). La fila 0 y la columna 0 valen 0.", 0)
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if A[i - 1] == B[j - 1]:
                T[i][j] = T[i - 1][j - 1] + 1
                nota = f"A[{i}] = «{A[i-1]}» y B[{j}] = «{B[j-1]}» son iguales: T[{i}][{j}] = T[{i-1}][{j-1}] + 1 = {T[i][j]}."
                est = {f"{i},{j}": "activo", f"{i-1},{j-1}": "comparando"}
                linea = 3
            else:
                T[i][j] = max(T[i - 1][j], T[i][j - 1])
                nota = (f"«{A[i-1]}» ≠ «{B[j-1]}»: T[{i}][{j}] = máx(T[{i-1}][{j}], T[{i}][{j-1}]) = "
                        f"máx({T[i-1][j]}, {T[i][j-1]}) = {T[i][j]}.")
                est = {f"{i},{j}": "activo", f"{i-1},{j}": "comparando", f"{i},{j-1}": "comparando"}
                linea = 4
            hechas.add((i, j))
            cuadro(nota, linea, est)
    i, j, res, ruta = m, n, [], []
    cuadro(f"Tabla completa: la LCS mide {T[m][n]}. Ahora reconstruimos la subsecuencia desde la esquina inferior derecha.", 5,
           {f"{m},{n}": "activo"})
    while i > 0 and j > 0:
        ruta.append(f"{i},{j}")
        if A[i - 1] == B[j - 1]:
            res.append(A[i - 1])
            nota = f"«{A[i-1]}» = «{B[j-1]}»: este carácter está en la LCS. Subimos en diagonal."
            i, j = i - 1, j - 1
        elif T[i - 1][j] >= T[i][j - 1]:
            nota = "Los caracteres difieren y el valor vino de arriba: subimos."
            i -= 1
        else:
            nota = "Los caracteres difieren y el valor vino de la izquierda: vamos a la izquierda."
            j -= 1
        cuadro(nota, 5, {c: "camino" for c in ruta}, {"LCS (al revés)": "".join(res)})
    cuadro(f"La subsecuencia común más larga es «{''.join(reversed(res))}» (longitud {len(res)}).", 5,
           {c: "camino" for c in ruta}, {"LCS": "".join(reversed(res)), "longitud": len(res)})
    return fr, PSEUDO_LCS


PSEUDO_FIB = [
    "fib(n):",
    "    si n <= 1: devolver n",
    "    (con memoria) si n está en memo: devolver memo[n]",
    "    r = fib(n-1) + fib(n-2)",
    "    (con memoria) memo[n] = r",
    "    devolver r",
]


def fib_recursion(p):
    n0 = _entero(p["n"], "n")
    if not 0 <= n0 <= 6:
        raise ValueError("Usa un n entre 0 y 6 (con más, el árbol de llamadas no cabe en pantalla).")
    memo_on = str(p["memoria"]).startswith("Con")
    memo, fr = {}, []
    st = {"cid": 0, "llamadas": 0}
    camino, listo, hits = [], set(), set()
    raiz = {"n": None}

    def cuadro(nota, linea, actual=None, vars=None):
        est = {n.id: "visitado" for n in camino}
        est.update({i: "listo" for i in listo})
        est.update({i: "camino" for i in hits})
        if actual is not None:
            est[actual.id] = "activo"
        v = {"llamadas": st["llamadas"]}
        v.update(vars or {})
        fr.append(_cuadro_arbol(raiz["n"], nota, linea, est, aux=[_panel("Pila de llamadas", [n.txt.split("=")[0] for n in camino], "pila")],
                                vars=v))

    def llamar(n, padre, lado):
        nodo = _Nodo(str(st["cid"]), f"fib({n})", n)
        st["cid"] += 1
        st["llamadas"] += 1
        if padre is None:
            raiz["n"] = nodo
        else:
            setattr(padre, lado, nodo)
        camino.append(nodo)
        cuadro(f"Llamamos fib({n}).", 0, nodo)
        if n <= 1:
            r = n
            nodo.txt = f"fib({n})={r}"
            cuadro(f"Caso base: fib({n}) = {n}.", 1, nodo)
        elif memo_on and n in memo:
            r = memo[n]
            nodo.txt = f"fib({n})={r}"
            hits.add(nodo.id)
            cuadro(f"fib({n}) ya estaba en la memoria: devolvemos {r} sin volver a calcularlo.", 2, nodo)
        else:
            a = llamar(n - 1, nodo, "l")
            b = llamar(n - 2, nodo, "r")
            r = a + b
            nodo.txt = f"fib({n})={r}"
            if memo_on:
                memo[n] = r
            cuadro(f"fib({n}) = fib({n-1}) + fib({n-2}) = {a} + {b} = {r}." + (" Lo guardamos en la memoria." if memo_on else ""),
                   4 if memo_on else 3, nodo)
        camino.pop()
        listo.add(nodo.id)
        return r

    resultado = llamar(n0, None, None)
    cuadro(f"fib({n0}) = {resultado}. En total se hicieron {st['llamadas']} llamadas"
           + (" (con memoria se evitan las repetidas)." if memo_on else ". Prueba la versión con memoria y compara."), 5,
           vars={"resultado": resultado})
    return fr, PSEUDO_FIB


# ======================================================================
# Catálogo
# ======================================================================

def _lista(defecto, etiqueta="Lista de números", ayuda="Enteros separados por comas o espacios (entre 2 y 14)."):
    return {"clave": "valores", "etiqueta": etiqueta, "tipo": "lista", "defecto": defecto, "ayuda": ayuda}


def _params_grafo(defecto, con_peso=False):
    ayuda = "Una por línea o separadas por comas. Formato A-B" + (" o A-B:5 (con peso)." if con_peso else ".")
    return [
        {"clave": "aristas", "etiqueta": "Aristas", "tipo": "area", "defecto": defecto, "ayuda": ayuda},
        {"clave": "inicio", "etiqueta": "Nodo de inicio", "tipo": "texto", "defecto": "A"},
        {"clave": "tipo", "etiqueta": "Tipo de grafo", "tipo": "opcion", "opciones": ["No dirigido", "Dirigido"],
         "defecto": "No dirigido"},
    ]


GRAFO_DEFECTO = "A-B, A-C, B-D, C-D, C-E, D-F, E-F"
GRAFO_PESOS = "A-B:4, A-C:2, B-C:1, B-D:5, C-D:8, C-E:10, D-E:2, D-F:6, E-F:3"
CUADRICULA_CAMINO = "S..#....\n.#.#.##.\n.#...#..\n.####.#.\n......#T"
CUADRICULA_PROP = "F..#....\n.#...##.\n...#F..#\n.##..#.#\n..#.##.."

CATALOGO = {
    "sort_burbuja": {
        "titulo": "Ordenamiento burbuja", "categoria": "Ordenamiento", "gen": burbuja,
        "complejidad": "Tiempo O(n²), espacio O(1). Simple, pero lento con muchos datos.",
        "params": [_lista("5, 2, 9, 1, 7, 3, 8")],
        "palabras": ["burbuja", "bubble"], "genericas": ["ordenamiento", "ordenar", "sorting"],
    },
    "sort_seleccion": {
        "titulo": "Ordenamiento por selección", "categoria": "Ordenamiento", "gen": seleccion,
        "complejidad": "Tiempo O(n²), espacio O(1). Hace pocos intercambios (a lo más n-1).",
        "params": [_lista("29, 10, 14, 37, 13, 5")],
        "palabras": ["seleccion", "selection sort"], "genericas": [],
    },
    "sort_insercion": {
        "titulo": "Ordenamiento por inserción", "categoria": "Ordenamiento", "gen": insercion,
        "complejidad": "Tiempo O(n²) (O(n) si ya está casi ordenado), espacio O(1).",
        "params": [_lista("12, 11, 13, 5, 6, 7")],
        "palabras": ["insercion", "insertion sort"], "genericas": [],
    },
    "sort_merge": {
        "titulo": "Merge sort (ordenamiento por mezcla)", "categoria": "Ordenamiento", "gen": merge_sort,
        "complejidad": "Tiempo O(n log n) siempre, espacio O(n). Divide y vencerás.",
        "params": [_lista("38, 27, 43, 3, 9, 82, 10")],
        "palabras": ["merge", "mezcla", "divide y venceras"], "genericas": ["ordenamiento", "sorting"],
    },
    "sort_quick": {
        "titulo": "Quicksort", "categoria": "Ordenamiento", "gen": quick_sort,
        "complejidad": "Tiempo O(n log n) en promedio, O(n²) en el peor caso; espacio O(log n).",
        "params": [_lista("10, 80, 30, 90, 40, 50, 70")],
        "palabras": ["quicksort", "quick sort", "pivote", "particion"], "genericas": ["ordenamiento", "sorting"],
    },
    "busqueda_binaria": {
        "titulo": "Búsqueda binaria", "categoria": "Búsqueda", "gen": busqueda_binaria,
        "complejidad": "Tiempo O(log n). Requiere el arreglo ordenado.",
        "params": [_lista("3, 8, 12, 15, 21, 27, 34, 40", ayuda="Enteros (entre 2 y 16). Se ordenan solos."),
                   {"clave": "objetivo", "etiqueta": "Número a buscar", "tipo": "texto", "defecto": "27"}],
        "palabras": ["busqueda binaria", "binary search", "bisect"], "genericas": [],
    },
    "bfs_grafo": {
        "titulo": "BFS en un grafo (búsqueda en anchura)", "categoria": "Grafos", "gen": bfs_grafo,
        "complejidad": "Tiempo O(V + E). Encuentra distancias mínimas en grafos sin pesos.",
        "params": _params_grafo(GRAFO_DEFECTO),
        "palabras": ["bfs", "busqueda en anchura", "breadth first", "anchura"], "genericas": ["grafo", "grafos"],
    },
    "dfs_grafo": {
        "titulo": "DFS en un grafo (búsqueda en profundidad)", "categoria": "Grafos", "gen": dfs_grafo,
        "complejidad": "Tiempo O(V + E). Explora cada rama hasta el fondo antes de retroceder.",
        "params": _params_grafo(GRAFO_DEFECTO),
        "palabras": ["dfs", "busqueda en profundidad", "depth first", "profundidad", "backtracking"], "genericas": ["grafo", "grafos"],
    },
    "dijkstra": {
        "titulo": "Dijkstra (caminos mínimos con pesos)", "categoria": "Grafos", "gen": dijkstra,
        "complejidad": "Tiempo O((V + E) log V) con cola de prioridad. Pesos no negativos.",
        "params": _params_grafo(GRAFO_PESOS, con_peso=True),
        "palabras": ["dijkstra", "camino minimo", "caminos minimos", "shortest path", "cola de prioridad", "priority queue"],
        "genericas": [],
    },
    "bfs_cuadricula": {
        "titulo": "BFS en una cuadrícula (camino más corto)", "categoria": "Cuadrículas", "gen": bfs_cuadricula,
        "complejidad": "Tiempo O(filas × columnas). El camino más corto en pasos, esquivando muros.",
        "params": [{"clave": "cuadricula", "etiqueta": "Cuadrícula", "tipo": "area", "defecto": CUADRICULA_CAMINO,
                    "ayuda": "S inicio, T destino, # muro, . libre. Una fila por línea."}],
        "palabras": ["laberinto", "cuadricula", "matriz", "grid", "maze", "camino mas corto"], "genericas": ["bfs", "anchura"],
    },
    "bfs_propagacion": {
        "titulo": "BFS multifuente (propagación por niveles)", "categoria": "Cuadrículas", "gen": propagacion,
        "complejidad": "Tiempo O(filas × columnas). Todas las fuentes avanzan al mismo tiempo, un nivel por minuto.",
        "params": [{"clave": "cuadricula", "etiqueta": "Cuadrícula", "tipo": "area", "defecto": CUADRICULA_PROP,
                    "ayuda": "F fuente, # muro, . libre. Una fila por línea."}],
        "palabras": ["multifuente", "multi-source", "multi source", "varias fuentes", "propagacion", "contagio", "incendio", "se esparce"],
        "genericas": [],
    },
    "bst_insertar": {
        "titulo": "Insertar en un árbol binario de búsqueda", "categoria": "Árboles", "gen": bst_insertar,
        "complejidad": "Tiempo O(altura) por inserción: O(log n) si está balanceado, O(n) si queda como lista.",
        "params": [_lista("50, 30, 70, 20, 40, 60, 80, 35", ayuda="Enteros (entre 1 y 12), se insertan en este orden.")],
        "palabras": ["bst", "arbol binario de busqueda", "arbol de busqueda", "insertar en un arbol"], "genericas": ["arbol", "arboles"],
    },
    "arbol_recorridos": {
        "titulo": "Recorridos de un árbol binario", "categoria": "Árboles", "gen": arbol_recorridos,
        "complejidad": "Tiempo O(n): cada nodo se visita una vez.",
        "params": [_lista("50, 30, 70, 20, 40, 60, 80", ayuda="Valores con los que se arma un árbol de búsqueda (entre 1 y 12)."),
                   {"clave": "orden", "etiqueta": "Recorrido", "tipo": "opcion",
                    "opciones": ["Inorden", "Preorden", "Postorden", "Por niveles"], "defecto": "Inorden"}],
        "palabras": ["inorden", "preorden", "postorden", "in-order", "preorder", "postorder", "traversal", "recorrido de arbol",
                     "recorridos de arbol", "recorrido por niveles"], "genericas": ["arbol", "arboles"],
    },
    "pila_cola": {
        "titulo": "Pila y cola", "categoria": "Estructuras de datos", "gen": pila_cola,
        "complejidad": "Insertar y sacar son O(1) en ambas.",
        "params": [{"clave": "estructura", "etiqueta": "Estructura", "tipo": "opcion", "opciones": ["Pila (LIFO)", "Cola (FIFO)"],
                    "defecto": "Pila (LIFO)"},
                   {"clave": "operaciones", "etiqueta": "Operaciones", "tipo": "area",
                    "defecto": "push 4, push 7, push 1, pop, push 9, pop, pop",
                    "ayuda": "Separadas por comas. Entran: push, apilar, enqueue, encolar. Salen: pop, desapilar, dequeue, desencolar."}],
        "palabras": ["pila", "stack", "lifo", "fifo", "queue", "estructura lineal"], "genericas": ["cola"],
    },
    "lcs": {
        "titulo": "Subsecuencia común más larga (programación dinámica)", "categoria": "Programación dinámica", "gen": lcs,
        "complejidad": "Tiempo y espacio O(m × n).",
        "params": [{"clave": "a", "etiqueta": "Primera cadena", "tipo": "texto", "defecto": "ABCBDAB"},
                   {"clave": "b", "etiqueta": "Segunda cadena", "tipo": "texto", "defecto": "BDCABA"}],
        "palabras": ["lcs", "subsecuencia comun", "subcadena comun", "programacion dinamica", "dp", "tabla de dp"], "genericas": [],
    },
    "fib_recursion": {
        "titulo": "Recursión: árbol de llamadas de Fibonacci", "categoria": "Programación dinámica", "gen": fib_recursion,
        "complejidad": "Sin memoria O(2ⁿ) llamadas; con memoria O(n).",
        "params": [{"clave": "n", "etiqueta": "n (0 a 6)", "tipo": "texto", "defecto": "5"},
                   {"clave": "memoria", "etiqueta": "Memoización", "tipo": "opcion",
                    "opciones": ["Sin memoria", "Con memoria"], "defecto": "Sin memoria"}],
        "palabras": ["recursion", "recursivo", "recursiva", "fibonacci", "memoizacion", "memorizacion", "memoization", "arbol de llamadas"],
        "genericas": [],
    },
}


def valores_por_defecto(clave):
    return {p["clave"]: p["defecto"] for p in CATALOGO[clave]["params"]}


def aleatorio_lista():
    return ", ".join(str(random.randint(1, 99)) for _ in range(random.randint(6, 10)))


def generar(clave, valores=None):
    """Calcula la animación completa. Lanza ValueError con un mensaje claro si los datos no sirven."""
    entrada = CATALOGO[clave]
    p = valores_por_defecto(clave)
    p.update(valores or {})
    frames, pseudo = entrada["gen"](p)
    if len(frames) > MAX_CUADROS:
        raise ValueError("La animación sería demasiado larga: usa datos más pequeños.")
    return {"titulo": entrada["titulo"], "pseudo": pseudo, "frames": frames, "complejidad": entrada["complejidad"]}


# ======================================================================
# Sugerencias a partir de lo que pregunta el estudiante
# ======================================================================

def _norm(s):
    s = unicodedata.normalize("NFD", str(s).lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _aparece(palabra, texto):
    return re.search(r"(?<![a-z0-9])" + re.escape(palabra) + r"(?![a-z0-9])", texto) is not None


def sugerir(texto, maximo=2):
    """Devuelve las claves de las visualizaciones relacionadas con el texto (las más relevantes primero)."""
    t = _norm(texto)
    puntos = []
    for orden, (clave, e) in enumerate(CATALOGO.items()):
        s = sum(1.0 for w in e["palabras"] if _aparece(_norm(w), t))
        s += sum(0.5 for w in e["genericas"] if _aparece(_norm(w), t))
        if s > 0:
            puntos.append((-s, orden, clave))
    return [c for _, _, c in sorted(puntos)[:maximo]]


# ======================================================================
# Código del estudiante
# ======================================================================

def adivinar_lenguaje(codigo):
    if re.search(r"#include|\bint\s+main\s*\(|std::|\bcout\b|\bcin\b|\bprintf\s*\(|\bscanf\s*\(", codigo):
        return "c/c++"
    if re.search(r"public\s+static\s+void|System\.out|public\s+class", codigo):
        return "java"
    lineas = [l for l in codigo.splitlines() if l.strip()]
    if lineas and sum(1 for l in lineas if re.search(r"[;{}]\s*$", l)) > 0.5 * len(lineas):
        return "c/c++"
    return "python"


def extraer_codigo(texto):
    """Busca código en un mensaje: primero bloques ```...```, luego texto que parezca código.
    Devuelve (codigo, lenguaje) o (None, None)."""
    bloques = re.findall(r"```([A-Za-z+#]*)[ \t]*\n(.*?)```", texto, re.S)
    for lang, cod in bloques:
        if lang.lower() in ("python", "py"):
            return cod.strip("\n"), "python"
    if bloques:
        lang, cod = bloques[0]
        lang = lang.lower()
        if lang in ("c", "cpp", "c++", "cc"):
            lang = "c/c++"
        return cod.strip("\n"), (lang or adivinar_lenguaje(cod))
    lineas = [l for l in texto.splitlines() if l.strip()]
    patron = r"^\s{2,}\S|^\s*(def|for|while|if|elif|else|class|import|from|return|print|int|void|#include)\b|[;{}]\s*$|\w\s*=\s*\S"
    if len(lineas) >= 2 and sum(1 for l in lineas if re.search(patron, l)) >= 0.6 * len(lineas):
        return texto.strip("\n"), adivinar_lenguaje(texto)
    return None, None


EJEMPLOS_CODIGO = {
    "Factorial recursivo": "def factorial(n):\n    if n <= 1:\n        return 1\n    return n * factorial(n - 1)\n\nresultado = factorial(4)\nprint(resultado)\n",
    "Listas y referencias (aliasing)": "a = [1, 2, 3]\nb = a            # b apunta a la MISMA lista\nb.append(4)\nc = list(a)      # c es una copia\nc[0] = 99\nprint(a, b, c)\n",
    "Ordenamiento burbuja": "datos = [5, 2, 9, 1, 7]\nn = len(datos)\nfor i in range(n - 1):\n    for j in range(n - i - 1):\n        if datos[j] > datos[j + 1]:\n            datos[j], datos[j + 1] = datos[j + 1], datos[j]\nprint(datos)\n",
    "BFS con deque": "from collections import deque\n\ngrafo = {'A': ['B', 'C'], 'B': ['D'], 'C': ['D'], 'D': []}\nvisitado = {'A'}\ncola = deque(['A'])\norden = []\nwhile cola:\n    u = cola.popleft()\n    orden.append(u)\n    for v in grafo[u]:\n        if v not in visitado:\n            visitado.add(v)\n            cola.append(v)\nprint(orden)\n",
    "Fibonacci con memoria": "memo = {}\n\ndef fib(n):\n    if n <= 1:\n        return n\n    if n in memo:\n        return memo[n]\n    memo[n] = fib(n - 1) + fib(n - 2)\n    return memo[n]\n\nprint(fib(6))\n",
    "Programa con error (para depurar)": "numeros = [10, 20, 30]\ntotal = 0\nfor i in range(4):\n    total += numeros[i]\nprint(total)\n",
}