#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Modelo quincenal de asignación de instructores de buceo (MILP/CPLEX), v7.

Revisión v7.7: equidad de ingresos acumulados entre quincenas y mentoría individual.
Dos etapas (cobertura y calidad ponderada), sin desempate.
Presupuesto de optimización por defecto: 1800 s entre ambas etapas (--tiempo-total).
La construcción del modelo y la escritura del informe quedan fuera de ese presupuesto.
CPLEX puede sobrepasar ligeramente el límite durante su finalización.
Brecha de calidad por defecto: 0,5 %. Descanso móvil con historial obligatorio.
Cada instructor declara historial_trabajo: días trabajados de -5 a 0; [] indica libres.
Los resultados históricos de v7 con semanas fijas no corresponden a esta revisión.
Mantiene las reservas individuales, sesiones compartidas, mínimo de ingresos
GLOBAL acumulado, jerarquía flexible de ingresos NUEVOS y compromisos entre quincenas.
Cada instructor puede declarar ingreso_acumulado: saldo reconocido antes de la quincena.
Si falta, se inicia el registro en cero con un aviso; no se reconstruye el pasado.

SIMPLIFICACIONES:
  * Se retiran los parámetros antiguos w, omega, theta y lambda (legado).
  * No se crean binarias diarias z[i,d]: ocupación, descanso semanal y
    descanso tras progresión se expresan directamente con y[i,h].
  * Solo se crean pares instructor-sesión y asignaciones instructor-reserva
    compatibles con trabajo heredado y bloqueos conocidos.
  * Los términos auxiliares de preferencias de coeficiente cero no se modelan.
  * La comparación descriptiva de jornadas SS vs Initial usa días 1 a 14,
    INCLUYENDO trabajo heredado; T sigue contando todas las jornadas nuevas
    comprometidas (incluidas las posteriores al día 14).

No se suprime beta ni kappa: penalizan aspectos diferentes y deben someterse
al estudio de ablación antes de decidir retirar alguno.

Entrada: un JSON con "instructores", "grupos" y opcional "parametros".
se prefiere "ingreso_minimo_general" para un piso flexible común.

Parámetros permitidos dentro de "parametros":
    rho, gamma (por categoría), alpha, beta, eta, kappa,
    lambda_ingresos, mu, meta_mentoria
El campo legado lambda_dias solo admite 0: se retiró la jerarquía de jornadas.

Ejemplos:
    python modelo_buceo_cplex_v7.py --datos reservas.json --validar
    python modelo_buceo_cplex_v7.py --datos reservas.json --modo etapas \
        --tiempo-limite 300 --brecha 0.02 --brecha-abs 200 \
        --sin-desempate --hilos 4 --log

Salida: Plan_Buceo_AAAA-MM-DD_HH-MM-SS.json (hora de Salta) y <datos>_siguiente.json.
Para resolver: python -m pip install docplex cplex
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from pathlib import Path

# ----------------------------------------------------------------------------
# Calendario y datos del problema (secciones 6 y 7 del modelo)
# ----------------------------------------------------------------------------
HORIZONTE = 14
DIAS_INICIO = range(1, HORIZONTE + 1)
DURACIONES = {"BD": 1, "OW": 3, "AOW": 2}
RUTAS_VALIDAS = {
    ("BD",), ("OW",), ("AOW",),
    ("BD", "OW"), ("OW", "AOW"), ("BD", "OW", "AOW"),
}
# La ruta más larga ocupa seis días; el siguiente puede ser descanso obligatorio.
DIAS_EXTENSION = max(sum(DURACIONES[c] for c in ruta) for ruta in RUTAS_VALIDAS)
FIN_MODELO = HORIZONTE + DIAS_EXTENSION + 1  # día 21, margen de calendario
DIAS_MODELO = range(1, FIN_MODELO + 1)
DIAS_HISTORIAL = range(-5, 1)
VENTANAS_DESCANSO = tuple(range(t - 6, t + 1) for t in DIAS_MODELO)
VERSION_MODELO = "v7.7_equidad_acumulada"
ZONA_REPORTE = "America/Argentina/Salta"

CATEGORIAS = ("Senior", "SemiSenior", "Initial")  # orden de prioridad S, SS, I
CAPACIDADES = {"Senior": 4, "SemiSenior": 3, "Initial": 2}
PRECIOS = {"BD": 800, "OW": 2000, "AOW": 2200}
DESCUENTO = 0.10
BONO_TRANSICION = 500

# ----------------------------------------------------------------------------
# Preferencias seleccionadas para la evaluación de cuatro quincenas (03/12/2026).
# Perfil explícito: parametros_evaluacion_final.json. Justificación y límites:
# resultados_revision/analisis_validacion_encadenada_v77/decision_pesos.json.
# ----------------------------------------------------------------------------
RHO = 0.40  # Perfil rho_alto validado: mayor peso a la equidad acumulada.
GAMMA = {"Senior": 200.0, "SemiSenior": 120.0, "Initial": 80.0}
ALPHA = 200.0
BETA_FRAGMENTACION = 1200.0
KAPPA_JORNADAS = 600.0
LAMBDA_DIAS = 0.0  # Legado: la jerarquía de jornadas se retiró.
LAMBDA_INGRESOS = 1.0
ETA = 1.0
META_MENTORIA = 3  # Días por Initial, solo reservas nuevas dentro de los días 1–14.
MU_MENTORIA = 200.0  # Meta flexible: un déficit puede compensarse con mejor equidad.


# ----------------------------------------------------------------------------
# Protocolo del solver (10.9 del modelo; sección 6 del plan de calibración)
# ----------------------------------------------------------------------------
BRECHA_RELATIVA = 0.005        # mip.tolerances.mipgap
BRECHA_ABSOLUTA = 1.0         # mip.tolerances.absmipgap (etapa 2, Q en dinero)
TOLERANCIA_VERIFICACION = 1e-6


class ErrorDeDatos(ValueError):
    """Dato de entrada inválido. La línea de comandos lo informa sin traceback."""


@dataclass
class Opciones:
    """Opciones de resolución (no cambian el modelo, solo cómo se resuelve)."""
    modo: str = "etapas"                 # "etapas" (recomendado) o "unico"
    brecha: float = BRECHA_RELATIVA
    brecha_abs: float = BRECHA_ABSOLUTA
    tiempo_limite: float | None = None   # segundos POR ETAPA; None = sin límite
    tiempo_total: float = 1800.0         # presupuesto conjunto de optimización, segundos
    hilos: int = 4
    semilla: int = 1
    desempate: bool = False  # Campo legado; no se ejecuta desempate.

# ----------------------------------------------------------------------------
# Lectura y validación de datos
# ----------------------------------------------------------------------------
def _dias_validos(dias, descripcion: str) -> set[int]:
    if not isinstance(dias, list) or any(
        type(d) is not int or d not in DIAS_MODELO for d in dias
    ):
        raise ErrorDeDatos(
            f"{descripcion}: usar una lista de días enteros de 1 a {FIN_MODELO}."
        )
    return set(dias)


def _requerir(dato: dict, campo: str, contexto: str):
    if campo not in dato:
        raise ErrorDeDatos(f"{contexto}: falta el campo '{campo}'.")
    return dato[campo]


def _numero(valor, nombre: str, minimo: float = 0.0, estricto: bool = False) -> float:
    if type(valor) not in (int, float) or not math.isfinite(valor):
        raise ErrorDeDatos(f"{nombre}: se espera un número finito.")
    if valor < minimo or (estricto and valor == minimo):
        relacion = "mayor que" if estricto else "mayor o igual que"
        raise ErrorDeDatos(f"{nombre}: debe ser {relacion} {minimo:g}.")
    return float(valor)


def _leer_compromisos_en_instructores(ins: list[dict], I: list[str]) -> tuple[dict, dict, dict]:
    """Lee un ÚNICO JSON; diferencia trabajo heredado, descanso y otros bloqueos.

    'trabajo_previo' acepta números de día o registros con campo 'dia'.
    No se remunera otra vez el trabajo heredado: ese contrato fue procesado
    en la quincena en la que se aceptó la reserva.
    Devuelve p_id (trabajos) y u_id (descansos y bloqueos), como en 7.2.
    """
    trabajos = {i: {} for i in I}
    descansos = {i: set() for i in I}
    bloqueos = {i: set() for i in I}

    for instructor in ins:
        i = str(instructor["id"])
        lista = instructor.get("trabajo_previo", [])
        if not isinstance(lista, list):
            raise ErrorDeDatos(f"trabajo_previo de {i}: se espera una lista.")

        for registro in lista:
            if type(registro) is int:
                detalle = {"dia": registro}
            elif isinstance(registro, dict):
                detalle = dict(registro)
            else:
                raise ErrorDeDatos(
                    f"trabajo_previo de {i}: usar días enteros o registros con dia."
                )
            d = detalle.get("dia")
            if type(d) is not int or d not in DIAS_MODELO:
                raise ErrorDeDatos(
                    f"trabajo_previo de {i}: día inválido {d}, "
                    f"debe estar entre 1 y {FIN_MODELO}."
                )
            if d in trabajos[i]:
                raise ErrorDeDatos(f"{i}: dos trabajos previos en el día {d}.")
            trabajos[i][d] = detalle

        descansos[i] = _dias_validos(
            instructor.get("descanso_obligatorio", []),
            f"descanso_obligatorio de {i}",
        )
        bloqueos[i] = _dias_validos(
            instructor.get("no_disponible", []),
            f"no_disponible de {i}",
        )
        conflicto = set(trabajos[i]) & (descansos[i] | bloqueos[i])
        if conflicto:
            raise ErrorDeDatos(
                f"{i}: trabajo_previo se superpone con descanso_obligatorio "
                f"o no_disponible en días {sorted(conflicto)}. "
                "Separá los campos sin duplicar fechas."
            )
        # Si el descanso también aparece en no_disponible, mantenemos el
        # tipo correcto (descanso obligatorio) sin duplicar el bloqueo.
        bloqueos[i] -= descansos[i]

    return trabajos, descansos, bloqueos


# ----------------------------------------------------------------------------
# Parámetros de preferencia (7.4, 7.5 y plan de calibración 3.2)
# ----------------------------------------------------------------------------
CLAVES_PARAMETROS = {
    "rho", "gamma", "alpha", "beta", "eta", "kappa",
    "lambda_dias", "lambda_ingresos", "mu", "meta_mentoria"
}


def _por_categoria(bloque, nombre: str, defecto: dict) -> dict:
    if bloque is None:
        return dict(defecto)
    if not isinstance(bloque, dict):
        raise ErrorDeDatos(f"parametros.{nombre}: se espera un objeto por categoría.")
    desconocidas = set(bloque) - set(CATEGORIAS)
    if desconocidas:
        raise ErrorDeDatos(f"parametros.{nombre}: categorías desconocidas {sorted(desconocidas)}.")
    return {
        c: _numero(bloque[c], f"parametros.{nombre}.{c}") if c in bloque else defecto[c]
        for c in CATEGORIAS
    }


def resolver_parametros(bloque, p: dict, L_G_dato) -> dict:
    """Valida solo preferencias ACTIVAS, sin pesos de categorías obsoletos."""
    if bloque is None:
        bloque = {}
    if not isinstance(bloque, dict):
        raise ErrorDeDatos("'parametros' debe ser un objeto JSON.")
    sobrantes = set(bloque) - CLAVES_PARAMETROS
    if sobrantes:
        raise ErrorDeDatos(
            f"Parámetros no admitidos en v7: {sorted(sobrantes)}. "
            f"Se retiraron w, omega, theta y lambda; usar únicamente "
            f"{sorted(CLAVES_PARAMETROS)}."
        )
    if "lambda_dias" in bloque and _numero(bloque["lambda_dias"], "parametros.lambda_dias") != 0:
        raise ErrorDeDatos(
            "Se retiró la jerarquía de días: eliminá lambda_dias o usá 0. "
            "La preferencia de ingresos se controla con lambda_ingresos."
        )
    meta = bloque.get("meta_mentoria", META_MENTORIA)
    if type(meta) is not int or not 0 <= meta <= HORIZONTE:
        raise ErrorDeDatos("parametros.meta_mentoria debe ser un entero entre 0 y 14.")
    par = {
        "rho": _numero(bloque["rho"], "parametros.rho") if "rho" in bloque else RHO,
        "gamma": _por_categoria(bloque.get("gamma"), "gamma", GAMMA),
        "alpha": _numero(bloque["alpha"], "parametros.alpha") if "alpha" in bloque else ALPHA,
        "beta": _numero(bloque["beta"], "parametros.beta") if "beta" in bloque else BETA_FRAGMENTACION,
        "kappa": _numero(bloque["kappa"], "parametros.kappa") if "kappa" in bloque else KAPPA_JORNADAS,
        "lambda_dias": 0.0,  # Campo legado en reportes; no interviene en Q.
        "lambda_ingresos": (_numero(bloque["lambda_ingresos"], "parametros.lambda_ingresos")
                            if "lambda_ingresos" in bloque else LAMBDA_INGRESOS),
        "eta": _numero(bloque["eta"], "parametros.eta") if "eta" in bloque else ETA,
        "mu": _numero(bloque["mu"], "parametros.mu") if "mu" in bloque else MU_MENTORIA,
        "meta_mentoria": meta,
    }
    if L_G_dato is not None:
        L = float(L_G_dato)
        tipo = "general"
        protegidos = list(p["I"])
        fuente_piso = "ingreso_minimo_general"
    else:
        L = 0.0
        tipo = "ninguno"
        protegidos = []
        fuente_piso = "sin_piso"

    par.update({
        "L": L, "piso_tipo": tipo, "protegidos": protegidos,
        "fuente": "explicitos" if bloque else "defecto",
        "fuente_piso": fuente_piso,
    })
    par["advertencias"] = []
    return par




# Atributos operativos que DEBEN coincidir para compartir una clase.
# Si se omiten horario/sitio/idioma, el programa asume compatibilidad: quien
# cargue datos reales debe indicar los atributos cuando importan.
CAMPOS_COMPATIBILIDAD = (
    "horario", "franja_horaria", "sitio", "centro", "idioma",
    "compatibilidad", "tipo_clase", "sesion",
)


def _compatibilidad_reserva(reserva: dict, grupo: str, inicio: int, ruta: tuple) -> tuple:
    compartir = reserva.get("compartible", True)
    no_compartir = reserva.get("no_compartir", False)
    if type(compartir) is not bool or type(no_compartir) is not bool:
        raise ErrorDeDatos(f"{grupo}: compartible y no_compartir deben ser booleanos.")
    # JSON canónico: permite atributos anidados, listas, etc.
    atributos = tuple(
        json.dumps(reserva.get(clave), ensure_ascii=False, sort_keys=True)
        for clave in CAMPOS_COMPATIBILIDAD
    )
    # Una reserva excluida de mezcla tiene una sesión propia.
    aislada = grupo if (not compartir or no_compartir) else None
    return (inicio, ruta, atributos, aislada)


# ----------------------------------------------------------------------------
# Preparación de datos
# ----------------------------------------------------------------------------
def preparar(datos: dict, parametros: dict | None = None,
             asumir_historial_libre: bool = False) -> dict:
    if not isinstance(datos, dict):
        raise ErrorDeDatos("El archivo de reservas debe contener un objeto JSON.")
    ins = datos.get("instructores", [])
    reservas = datos.get("grupos", [])
    if not isinstance(ins, list) or not isinstance(reservas, list):
        raise ErrorDeDatos("'instructores' y 'grupos' deben ser listas.")
    if any(not isinstance(p, dict) for p in ins) or any(
        not isinstance(g, dict) for g in reservas
    ):
        raise ErrorDeDatos("Cada instructor y grupo debe ser un objeto JSON.")
    I = [str(_requerir(p, "id", "instructor")) for p in ins]
    G = [str(_requerir(g, "id", "grupo")) for g in reservas]
    if len(set(I)) != len(I) or len(set(G)) != len(G):
        raise ErrorDeDatos("Los identificadores de instructores y grupos deben ser únicos.")
    categoria = {str(p["id"]): _requerir(p, "categoria", f"instructor {p['id']}") for p in ins}
    for i in I:
        if categoria[i] not in CAPACIDADES:
            raise ErrorDeDatos(f"Categoría no válida para {i}: {categoria[i]}")
    conjuntos = {c: [i for i in I if categoria[i] == c] for c in CAPACIDADES}
    activos = {c: integrantes for c, integrantes in conjuntos.items() if integrantes}
    q = {i: CAPACIDADES[categoria[i]] for i in I}
    acumulado = {str(ins_i['id']): _numero(ins_i.get('ingreso_acumulado', 0),
                  f"{ins_i['id']}: ingreso_acumulado") for ins_i in ins}
    inicio_registro = [str(ins_i['id']) for ins_i in ins if 'ingreso_acumulado' not in ins_i]
    dispersion_previa = {c: max(acumulado[i] for i in miembros)-min(acumulado[i] for i in miembros)
                         for c,miembros in activos.items()}

    n, inicio, fin, agenda, rutas, pago = {}, {}, {}, {}, {}, {}
    g_aow = []
    for reserva in reservas:
        g = str(reserva["id"])
        alumnos = _requerir(reserva, "alumnos", f"grupo {g}")
        dia_inicio = _requerir(reserva, "inicio", f"grupo {g}")
        ruta_dato = _requerir(reserva, "ruta", f"grupo {g}")
        if type(alumnos) is not int or alumnos <= 0:
            raise ErrorDeDatos(f"Alumnos inválidos para {g}.")
        if type(dia_inicio) is not int or dia_inicio not in DIAS_INICIO:
            raise ErrorDeDatos(f"Inicio inválido para {g}: debe ser un día entre 1 y 14.")
        if not isinstance(ruta_dato, list):
            raise ErrorDeDatos(f"Ruta inválida para {g}: debe ser una lista.")
        ruta = tuple(ruta_dato)
        if ruta not in RUTAS_VALIDAS:
            raise ErrorDeDatos(f"Ruta no permitida para {g}: {ruta}.")

        calendario = {}
        d = dia_inicio
        for curso in ruta:
            for _ in range(DURACIONES[curso]):
                calendario[d] = curso
                d += 1
        if d > FIN_MODELO:
            raise RuntimeError("Error interno: la extensión temporal es insuficiente.")
        n[g], inicio[g], fin[g], agenda[g], rutas[g] = (
            alumnos, dia_inicio, d - 1, calendario, ruta
        )
        # 7.3: v_g = pago acumulado con descuento + bono por transición y alumno.
        importe = sum(
            PRECIOS[curso] if j == 0
            else round((1 - DESCUENTO) * PRECIOS[curso])
            for j, curso in enumerate(ruta)
        )
        pago[g] = importe + BONO_TRANSICION * (len(ruta) - 1)
        if ruta in {("OW", "AOW"), ("BD", "OW", "AOW")}:
            g_aow.append(g)

    # Sesiones potenciales: mismas fechas y ruta + compatibilidad operativa.
    # Una sesión puede contener varias reservas, y el solver elige qué grupos
    # cubrir y qué alumno de cada reserva atiende cada instructor.
    clases = {}
    for reserva in reservas:
        g = str(reserva["id"])
        clave = _compatibilidad_reserva(reserva, g, inicio[g], rutas[g])
        clases.setdefault(clave, []).append(g)
    H = []
    sesion_de = {}
    grupos_sesion = {}
    agenda_sesion = {}
    for indice, grupos in enumerate(clases.values(), 1):
        h = f"H{indice:03d}"
        H.append(h)
        grupos_sesion[h] = grupos
        agenda_sesion[h] = agenda[grupos[0]]
        for g in grupos:
            sesion_de[g] = h
    sesiones_por_dia = {
        d: [h for h in H if d in agenda_sesion[h]] for d in DIAS_MODELO
    }


    L_G_dato = datos.get("ingreso_minimo_general")
    for nombre, valor in [("ingreso_minimo_general", L_G_dato)]:
        if valor is not None and (
            type(valor) not in (int, float) or not math.isfinite(valor) or valor < 0
        ):
            raise ErrorDeDatos(f"'{nombre}' debe ser un número finito no negativo.")

    prev_work, prev_rest, prev_block = _leer_compromisos_en_instructores(ins, I)
    historial = {}
    supuestos = []
    for instructor in ins:
        i = str(instructor["id"])
        if "historial_trabajo" not in instructor:
            if not asumir_historial_libre:
                raise ErrorDeDatos(
                    f"{i}: falta historial_trabajo (días trabajados entre -5 y 0). "
                    "Usar [] si fueron libres o --asumir-historial-libre para una prueba explícita."
                )
            supuestos.append(f"{i}: se asumieron libres los seis días anteriores.")
        dias = instructor.get("historial_trabajo", [])
        if (not isinstance(dias, list) or any(type(d) is not int or d not in DIAS_HISTORIAL for d in dias)
                or len(dias) != len(set(dias))):
            raise ErrorDeDatos(f"{i}: historial_trabajo debe listar días únicos entre -5 y 0.")
        historial[i] = set(dias)
        fijos = historial[i] | set(prev_work[i])
        for ventana in VENTANAS_DESCANSO:
            if all(d in fijos for d in ventana):
                raise ErrorDeDatos(f"{i}: siete días de trabajo fijo consecutivos "
                                   f"({ventana.start} a {ventana.stop - 1}).")
    # Separamos las causas: los días prev_work son TRABAJO (no descanso),
    # los días prev_rest son DESCANSO y prev_block son bloqueos generales.
    no_disponible = {i: prev_rest[i] | prev_block[i] for i in I}

    largo = {g: len(agenda[g]) for g in G}
    Pi = float(sum(n[g] * pago[g] for g in G))

    p = {
        "I": I, "G": G, "categoria": categoria,
        "conjuntos": conjuntos, "activos": activos, "q": q,
        "n": n, "inicio": inicio, "fin": fin, "agenda": agenda,
        "rutas": rutas, "pago": pago, "g_aow": g_aow, "largo": largo,
        "L_G_dato": L_G_dato, "Pi": Pi, "no_disponible": no_disponible,
        "prev_work": prev_work, "prev_rest": prev_rest,
        "prev_block": prev_block, "historial": historial, "supuestos_historial": supuestos,
        "instructores_originales": ins,
        "ingreso_acumulado": acumulado, "inicio_registro_ingresos": inicio_registro,
        "minimo_acumulado_previo": min(acumulado.values(), default=0),
        "dispersion_acumulada_previa": dispersion_previa,
        "H": H, "sesion_de": sesion_de, "grupos_sesion": grupos_sesion,
        "agenda_sesion": agenda_sesion, "sesiones_por_dia": sesiones_por_dia,
    }
    # El bloque que se usa es el de --parametros (si se indicó) o el del archivo de datos;
    # el JSON de la quincena siguiente conserva ese mismo bloque.
    bloque = parametros if parametros is not None else datos.get("parametros")
    p["parametros_originales"] = bloque
    par = resolver_parametros(bloque, p, L_G_dato)
    par["advertencias"].extend(supuestos)
    if inicio_registro:
        par['advertencias'].append('Se inicia ingreso_acumulado en 0 para: '+', '.join(inicio_registro)
                                   +'. No se reconstruyen ingresos anteriores no informados.')
    p["par"] = par
    p["L"] = par["L"]
    p["B"] = calcular_B(p, par)
    return p


def calcular_B(p: dict, par: dict) -> float:
    """Cota conservadora del rango de Q; también contempla jornadas efectivas T."""
    F_max = sum(
        p["largo"][g] * (p["n"][g] - 1) / p["n"][g] for g in p["G"]
    )
    P_max = sum(par["gamma"][p["categoria"][i]] for i in p["I"])
    # En cada sesión puede haber a lo sumo min(total alumnos, instructores)
    # instructores activos; cada uno ocupa la duración de la sesión.
    T_max = sum(
        len(p["agenda_sesion"][h])
        * min(len(p["I"]), sum(p["n"][g] for g in p["grupos_sesion"][h]))
        for h in p["H"]
    )
    M_max = sum(len(p["agenda_sesion"][h]) for h in p["H"])
    return max(
        1.0,
        (1.0 + par["rho"] * len(p["activos"])) * p["Pi"]
        + par['rho'] * sum(min(v,p['Pi']) for v in p['dispersion_acumulada_previa'].values())
        + P_max + par["alpha"] * M_max + par["beta"] * F_max
        + par["eta"] * par["L"] * len(par["protegidos"])
        + par["kappa"] * T_max
        + par["mu"] * par["meta_mentoria"] * len(p["conjuntos"]["Initial"])
        + par["lambda_ingresos"] * p["Pi"]
          * int(bool(p["conjuntos"]["SemiSenior"] and p["conjuntos"]["Initial"])),
    )


def generar_entrada_siguiente(p: dict, asignaciones: dict) -> dict:
    """Siguiente entrada en un SOLO JSON, con una fila por instructor/día.

    Cuando se agrupan reservas, el trabajo heredado lleva 'grupos' y
    'alumnos_por_grupo' en UNA sola entrada diaria, evitando contar dos días.
    Ingresos ya contabilizados no se vuelven a cobrar.
    """
    instructores_siguiente = []
    for original in p["instructores_originales"]:
        i = str(original["id"])
        trabajo = []
        descansos = {d - HORIZONTE for d in p["prev_rest"][i] if d > HORIZONTE}
        bloqueos = {d - HORIZONTE for d in p["prev_block"][i] if d > HORIZONTE}
        for d, reg in p["prev_work"][i].items():
            if d > HORIZONTE:
                nuevo_reg = dict(reg)
                nuevo_reg["dia"] = d - HORIZONTE
                trabajo.append(nuevo_reg)

        # Agrupar asignaciones por sesión potencial, no por reserva.
        por_sesion = {}
        for g, alumnos in asignaciones.get(i, []):
            h = p["sesion_de"][g]
            por_sesion.setdefault(h, {})[g] = alumnos
        for h, distribucion in por_sesion.items():
            grupos = sorted(distribucion)
            for d, curso in p["agenda_sesion"][h].items():
                if d <= HORIZONTE:
                    continue
                reg = {
                    "dia": d - HORIZONTE, "sesion": h, "curso": curso,
                    "alumnos": sum(distribucion.values()),
                }
                if len(grupos) == 1:
                    reg["grupo"] = grupos[0]
                else:
                    reg["grupos"] = grupos
                    reg["alumnos_por_grupo"] = {g: distribucion[g] for g in grupos}
                trabajo.append(reg)
            if any(g in p["g_aow"] for g in grupos):
                ultimo = max(p["fin"][g] for g in grupos if g in p["g_aow"])
                if ultimo + 1 > HORIZONTE:
                    descansos.add(ultimo + 1 - HORIZONTE)

        dias_trabajo = [r["dia"] for r in trabajo]
        if len(dias_trabajo) != len(set(dias_trabajo)):
            raise RuntimeError(f"Conflicto entre trabajos futuros de {i}.")
        if set(dias_trabajo) & (descansos | bloqueos):
            raise RuntimeError(f"Conflicto de trabajo con descanso/bloqueo futuro de {i}.")
        bloqueos -= descansos
        nuevo = dict(original)
        # Reconocimiento completo al aceptar la reserva, sin volver a sumar herencia.
        nuevo['ingreso_acumulado'] = p['ingreso_acumulado'][i] + sum(
            p['pago'][g]*alumnos for g,alumnos in asignaciones.get(i, []))
        dias_actuales = set(p["prev_work"][i])
        for h in por_sesion:
            dias_actuales.update(p["agenda_sesion"][h])
        nuevo["historial_trabajo"] = [d - HORIZONTE for d in range(9, 15) if d in dias_actuales]
        nuevo["trabajo_previo"] = sorted(trabajo, key=lambda r: r["dia"])
        nuevo["descanso_obligatorio"] = sorted(descansos)
        nuevo["no_disponible"] = sorted(bloqueos)
        instructores_siguiente.append(nuevo)

    siguiente = {"instructores": instructores_siguiente, "grupos": []}
    if p["par"]["piso_tipo"] == "general":
        siguiente["ingreso_minimo_general"] = p["par"]["L"]
    if p["parametros_originales"] is not None:
        siguiente["parametros"] = p["parametros_originales"]
    return siguiente


def guardar_json(path: str | Path, contenido: dict) -> None:
    Path(path).write_text(
        json.dumps(contenido, ensure_ascii=False, indent=2), encoding="utf-8"
    )


# ----------------------------------------------------------------------------
# Evaluación independiente de un plan (no usa el MILP)
# ----------------------------------------------------------------------------
def evaluar_plan(p: dict, asignaciones: dict) -> dict:
    """Verificador independiente: las clases compartidas ocupan una sola jornada.

    Se controlan alumnos de cada reserva, alumnos agregados por sesión,
    continuidad de toda la ruta, descanso semanal y descanso postprogresión.
    """
    I, G, H, par = p["I"], p["G"], p["H"], p["par"]
    q, n, agenda, pago, largo = p["q"], p["n"], p["agenda"], p["pago"], p["largo"]
    prev_work, bloqueado = p["prev_work"], p["no_disponible"]
    categoria, conjuntos, activos = p["categoria"], p["conjuntos"], p["activos"]
    errores: list[str] = []
    por_grupo = {g: [] for g in G}
    por_sesion = {h: {} for h in H}  # h -> instructor -> {grupo: alumnos}
    for i in I:
        vistos = set()
        for g, alumnos in asignaciones.get(i, []):
            if g not in por_grupo:
                errores.append(f"{i} asignado a grupo desconocido {g}.")
                continue
            if g in vistos:
                errores.append(f"{i} asignado dos veces a {g}.")
            vistos.add(g)
            if type(alumnos) is not int or not 1 <= alumnos <= q[i]:
                errores.append(f"{i} atiende {alumnos} alumnos de {g} (cupo {q[i]}).")
            por_grupo[g].append((i, alumnos))
            h = p["sesion_de"][g]
            por_sesion[h].setdefault(i, {})[g] = alumnos

    cubiertas = [g for g in G if por_grupo[g]]
    for g in cubiertas:
        total = sum(a for _, a in por_grupo[g])
        if total != n[g]:
            errores.append(f"Reserva {g}: {total} de {n[g]} alumnos asignados.")
        reparto = sorted((categoria[i], alumnos) for i, alumnos in por_grupo[g])
        if n[g] <= 3 and len(por_grupo[g]) != 1:
            errores.append(f"Reserva {g}: hasta tres alumnos requiere instructor único.")
        if n[g] == 4 and reparto not in (
            [("Senior", 4)], [("Initial", 1), ("Senior", 3)]
        ):
            errores.append(f"Reserva {g}: cuatro alumnos exige Senior(4) o Senior(3)+Initial(1).")


    for h, equipo in por_sesion.items():
        for i, distribucion in equipo.items():
            total = sum(distribucion.values())
            if total > q[i]:
                errores.append(
                    f"Capacidad compartida: {i} atiende {total} en {h} (cupo {q[i]}), "
                    f"reservas {list(distribucion)}."
                )

    # Ocupación real: una sesión compartida cuenta UNA vez por instructor/día.
    nuevo = {i: {} for i in I}
    for h, equipo in por_sesion.items():
        for i in equipo:
            for d in p["agenda_sesion"][h]:
                nuevo[i].setdefault(d, set()).add(h)
    for i in I:
        for d, sesiones in sorted(nuevo[i].items()):
            if len(sesiones) > 1:
                errores.append(f"{i} tiene múltiples sesiones {sorted(sesiones)} el día {d}.")
            if d in prev_work[i]:
                errores.append(f"{i} trabaja nuevo y heredado el día {d}.")
            if d in bloqueado[i]:
                errores.append(f"{i} está bloqueado el día {d}.")
        for dias in VENTANAS_DESCANSO:
            if all(d in p["historial"][i] or d in prev_work[i] or d in nuevo[i] for d in dias):
                errores.append(f"{i}: siete días consecutivos de trabajo ({dias.start} a {dias.stop - 1}).")
    for g in p["g_aow"]:
        if g in cubiertas:
            d = p["fin"][g] + 1
            for i, _ in por_grupo[g]:
                if d in prev_work[i] or d in nuevo[i]:
                    errores.append(f"{i} trabaja el día {d}: descanso obligatorio tras {g}.")

    R = {i: sum(pago[g] * a for g, a in asignaciones.get(i, [])) for i in I}
    A = {i: p['ingreso_acumulado'][i] + R[i] for i in I}
    J = {
        i: sum(len(p["agenda_sesion"][h]) for h in H if i in por_sesion[h])
        for i in I
    }
    T = sum(J.values())
    dias_trabajados = {
        i: [d for d in DIAS_INICIO if d in prev_work[i] or d in nuevo[i]] for i in I
    }
    dias_sin_trabajo = {
        i: [d for d in DIAS_INICIO if d not in prev_work[i] and d not in nuevo[i]]
        for i in I
    }
    J_quincena = {i: len(dias_trabajados[i]) for i in I}
    phi = {i: int(bool(asignaciones.get(i))) for i in I}
    R_min = {c: min(A[i] for i in integr) for c, integr in activos.items()}
    R_max = {c: max(A[i] for i in integr) for c, integr in activos.items()}
    E = min(A.values()) if A else 0.0
    V = sum(R_max[c] - R_min[c] for c in activos)
    # Mejoras frente al historial: restar constantes evita que el saldo común
    # acumulado infle el denominador de la brecha relativa del solver.
    mejora_minimo = min((p['ingreso_acumulado'][i]-p['minimo_acumulado_previo']+R[i]
                         for i in I), default=0)
    cambio_dispersion = 0
    for c,miembros in activos.items():
        base_c = min(p['ingreso_acumulado'][i] for i in miembros)
        saldos = [p['ingreso_acumulado'][i]-base_c+R[i] for i in miembros]
        cambio_dispersion += max(saldos)-min(saldos)-p['dispersion_acumulada_previa'][c]
    P = sum(par["gamma"][categoria[i]] * phi[i] for i in I)
    t = {
        h: int(any(categoria[i] == "Senior" for i in por_sesion[h])
               and any(categoria[i] == "Initial" for i in por_sesion[h]))
        for h in H
    }
    M = sum(len(p["agenda_sesion"][h]) * t[h] for h in H)
    mentoria_individual = {}
    for i in conjuntos["Initial"]:
        jornadas = sum(len(set(p["agenda_sesion"][h]) & set(DIAS_INICIO)) for h in H if i in por_sesion[h])
        dias_mentoria = sorted({d for h in H if i in por_sesion[h] and t[h]
                               for d in p["agenda_sesion"][h] if d in DIAS_INICIO})
        mentoria_individual[i] = {
            "dias_mentoria_nueva_quincena": dias_mentoria,
            "jornadas_nuevas_quincena": jornadas,
            "proporcion_mentoria_nueva": len(dias_mentoria) / jornadas if jornadas else None,
            "meta_dias": par["meta_mentoria"],
            "deficit_dias": max(0, par["meta_mentoria"] - len(dias_mentoria)),
            "cumple_meta": len(dias_mentoria) >= par["meta_mentoria"],
        }
    U = sum(v["deficit_dias"] for v in mentoria_individual.values())
    F = sum(largo[g] / n[g] * (len(por_grupo[g]) - 1) for g in cubiertas)
    faltante = {i: max(0.0, par["L"] - R[i]) for i in par["protegidos"]}
    Def = sum(faltante.values())
    # La brecha solo existe cuando están presentes SemiSenior e Initial.
    if conjuntos["SemiSenior"] and conjuntos["Initial"]:
        s_D = max(0, max(J_quincena[i] for i in conjuntos["Initial"])
                     - min(J_quincena[j] for j in conjuntos["SemiSenior"]))
        s_R = max(0, max(R[i] for i in conjuntos["Initial"])
                     - min(R[j] for j in conjuntos["SemiSenior"]))
    else:
        s_D = 0
        s_R = 0.0
    Q = (mejora_minimo - par["rho"] * cambio_dispersion + P + par["alpha"] * M - par["beta"] * F
         - par["eta"] * Def - par["kappa"] * T
         - par["lambda_ingresos"] * s_R - par["mu"] * U)
    N = len(cubiertas)
    sesiones = []
    jornadas_por_reserva = sum(largo[g] * len(por_grupo[g]) for g in cubiertas)
    for h in H:
        equipo = por_sesion[h]
        if not equipo:
            continue
        gs = [g for g in p["grupos_sesion"][h] if por_grupo[g]]
        sesiones.append({
            "id": h, "reservas": gs, "inicio": min(p["agenda_sesion"][h]),
            "fin": max(p["agenda_sesion"][h]),
            "ruta": list(p["rutas"][p["grupos_sesion"][h][0]]),
            "alumnos": sum(n[g] for g in gs),
            "equipo": {i: {"alumnos": sum(dist.values()), "por_reserva": dist}
                       for i, dist in equipo.items()},
            "jornadas_instructores": len(p["agenda_sesion"][h]) * len(equipo),
        })
    return {
        "errores": errores, "cubiertas": cubiertas, "N": N,
        "alumnos_atendidos": sum(n[g] for g in cubiertas),
        "R": R, "A": A, "mejora_minimo": mejora_minimo, "cambio_dispersion": cambio_dispersion,
        "minimo_ingreso_nuevo": min(R.values(), default=0),
        "J": J, "J_quincena": J_quincena, "T": T, "jornadas_ahorradas": jornadas_por_reserva - T,
        "sesiones": sesiones, "sesiones_activas": len(sesiones),
        "sesiones_compartidas": sum(len(s["reservas"]) > 1 for s in sesiones),
        "dias_trabajados": dias_trabajados, "dias_sin_trabajo": dias_sin_trabajo,
        "phi": phi, "t": t, "R_min": R_min, "R_max": R_max,
        "R_min_global": E, "faltante": faltante, "E": E, "V": V,
        "P": P, "M": M, "F": F, "Def": Def, "U": U, "mentoria_individual": mentoria_individual,
        "s_D": s_D, "s_R": s_R, "Q": Q,
        "Z": 2.0 * N + Q / p["B"],
    }


def huella_plan(asignaciones: dict) -> str:
    """Identificador corto y estable del plan (quién atiende cuántos alumnos de qué grupo)."""
    filas = sorted(
        f"{i}|{g}|{alumnos}"
        for i, lista in asignaciones.items() for g, alumnos in lista
    )
    return hashlib.sha1(";".join(filas).encode("utf-8")).hexdigest()[:12]


# ----------------------------------------------------------------------------
# Modelo MILP (secciones 8 y 9 del modelo)
# ----------------------------------------------------------------------------
def construir_modelo(p: dict, Model) -> dict:
    """MILP reducido sin z; solo parejas instructor-sesión/reserva factibles.

    La comparación de días SS/Initial cuenta las jornadas del horizonte actual,
    INCLUIDO el trabajo previo. El costo T sigue midiendo jornadas NUEVAS
    comprometidas, incluso las que terminan después de la quincena.
    """
    I, G, H = p["I"], p["G"], p["H"]
    q, n, pago = p["q"], p["n"], p["pago"]
    conjuntos, activos = p["conjuntos"], p["activos"]
    par, Pi = p["par"], p["Pi"]
    mdl = Model(name="buceo_14_dias_sesiones_equidad_v7")

    # Sólo creamos una sesión si todos sus días están disponibles y, cuando
    # termina con AOW de una progresión, no choca con trabajo heredado en su
    # descanso obligatorio posterior. Los demás conflictos los controla el MILP.
    pares_sesion = []
    for i in I:
        ocupados = set(p["prev_work"][i]) | p["no_disponible"][i]
        for h in H:
            dias = p["agenda_sesion"][h]
            if any(d in ocupados for d in dias):
                continue
            if any(g in p["g_aow"] for g in p["grupos_sesion"][h]):
                if max(dias) + 1 in p["prev_work"][i]:
                    continue
            pares_sesion.append((i, h))
    validos_sesion = set(pares_sesion)
    pares = [
        (i, g) for i in I for g in G
        if (i, p["sesion_de"][g]) in validos_sesion
    ]
    instr_reserva = {g: [i for i in I if (i, g) in pares] for g in G}
    instr_sesion = {h: [i for i in I if (i, h) in validos_sesion] for h in H}
    sesiones_instr = {i: [h for h in H if (i, h) in validos_sesion] for i in I}

    x = mdl.binary_var_dict(pares, name="x")
    m = mdl.integer_var_dict(pares, lb=0, name="m")
    y = mdl.binary_var_dict(pares_sesion, name="sesion")
    a = mdl.binary_var_dict(G, name="cubierta")
    R = mdl.continuous_var_dict(I, lb=0, name="R")
    R_min_global = mdl.continuous_var(lb=0, ub=Pi, name="R_min_global")

    # Cobertura comercial íntegra y capacidad compartida de una sola sesión.
    for i, g in pares:
        mdl.add_constraint(x[i, g] <= m[i, g], ctname=f"alumno_min_{i}_{g}")
        mdl.add_constraint(m[i, g] <= q[i] * x[i, g], ctname=f"cupo_ind_{i}_{g}")
        mdl.add_constraint(x[i, g] <= y[i, p["sesion_de"][g]],
                           ctname=f"vinculo_sesion_{i}_{g}")
    for g in G:
        mdl.add_constraint(
            mdl.sum(m[i, g] for i in instr_reserva[g]) == n[g] * a[g],
            ctname=f"cobertura_{g}"
        )
    # Integridad de reservas pequeñas; excepción exacta Senior(3)+Initial(1).
    for g in G:
        candidatos = instr_reserva[g]
        if n[g] <= 3:
            mdl.add_constraint(mdl.sum(x[i, g] for i in candidatos) == a[g],
                               ctname=f"reserva_indivisible_{g}")
        elif n[g] == 4:
            seniors = [i for i in candidatos if p["categoria"][i] == "Senior"]
            initials = [i for i in candidatos if p["categoria"][i] == "Initial"]
            mdl.add_constraint(mdl.sum(x[i, g] for i in seniors) == a[g],
                               ctname=f"responsable_senior_{g}")
            mdl.add_constraint(mdl.sum(x[i, g] for i in initials) <= a[g],
                               ctname=f"aprendiz_unico_{g}")
            for i in candidatos:
                if p["categoria"][i] == "Senior":
                    mdl.add_constraint(m[i, g] >= 3 * x[i, g],
                                       ctname=f"senior_tres_o_cuatro_{i}_{g}")
                elif p["categoria"][i] == "Initial":
                    mdl.add_constraint(m[i, g] == x[i, g],
                                       ctname=f"aprendiz_un_alumno_{i}_{g}")
                else:
                    mdl.add_constraint(x[i, g] == 0, ctname=f"sin_ss_cuatro_{i}_{g}")

    for i, h in pares_sesion:
        grupos = p["grupos_sesion"][h]
        mdl.add_constraint(
            mdl.sum(m[i, g] for g in grupos) <= q[i] * y[i, h],
            ctname=f"cupo_compartido_{i}_{h}"
        )
        mdl.add_constraint(
            y[i, h] <= mdl.sum(x[i, g] for g in grupos),
            ctname=f"sesion_si_asignado_{i}_{h}"
        )

    # Ocupación diaria SIN binarias z. La indisponibilidad y los compromisos
    # previos ya se filtraron de pares_sesion.
    for i in I:
        for d in DIAS_MODELO:
            hs = [h for h in p["sesiones_por_dia"][d] if (i, h) in validos_sesion]
            if len(hs) > 1:
                mdl.add_constraint(
                    mdl.sum(y[i, h] for h in hs) <= 1,
                    ctname=f"una_sesion_dia_{i}_{d}"
                )
        for dias in VENTANAS_DESCANSO:
            ventana = set(dias)
            fijos = len(ventana & (p["historial"][i] | set(p["prev_work"][i])))
            mdl.add_constraint(
                fijos + mdl.sum(
                    len(ventana.intersection(p["agenda_sesion"][h])) * y[i, h]
                    for h in sesiones_instr[i]
                    if not ventana.isdisjoint(p["agenda_sesion"][h])
                ) <= 6,
                ctname=f"descanso_movil_{i}_{dias.stop - 1}"
            )

        mdl.add_constraint(
            R[i] == mdl.sum(pago[g] * m[i, g] for g in G if (i, g) in x),
            ctname=f"ingreso_{i}"
        )
        mdl.add_constraint(R_min_global <= p['ingreso_acumulado'][i]
                           - p['minimo_acumulado_previo'] + R[i], ctname=f"min_global_{i}")

    # El descanso postprogresión exige estar libre el día posterior al final
    # de la SESIÓN, no simplemente libre de reservas de esa progresión.
    for h in H:
        if not any(g in p["g_aow"] for g in p["grupos_sesion"][h]):
            continue
        descanso = max(p["agenda_sesion"][h]) + 1
        for i in instr_sesion[h]:
            otras = [k for k in p["sesiones_por_dia"][descanso]
                     if (i, k) in validos_sesion]
            if otras:
                mdl.add_constraint(
                    y[i, h] + mdl.sum(y[i, k] for k in otras) <= 1,
                    ctname=f"descanso_post_{i}_{h}"
                )

    # Jornadas contratadas nuevas, y jornadas trabajadas en los 14 días con
    # herencia. La segunda se conserva para informar jornadas; no impone jerarquía.
    J_nuevas = {
        i: mdl.sum(len(p["agenda_sesion"][h]) * y[i, h] for h in sesiones_instr[i])
        for i in I
    }
    J_quincena = {
        i: sum(d in p["prev_work"][i] for d in DIAS_INICIO)
           + mdl.sum(
               sum(d in DIAS_INICIO for d in p["agenda_sesion"][h]) * y[i, h]
               for h in sesiones_instr[i]
               if any(d in DIAS_INICIO for d in p["agenda_sesion"][h])
           )
        for i in I
    }

    # Crear solo las variables auxiliares ACTIVAS. Los indicadores del reporte
    # se siguen evaluando para todos los casos por separado, incluso con peso 0.
    # Una categoría con un solo instructor tiene dispersión cero por identidad.
    categorias_dispersion = {c: miembros for c, miembros in activos.items() if len(miembros) > 1}
    if par["rho"] > 0 and categorias_dispersion:
        R_min_cat = {c: mdl.continuous_var(lb=0, ub=Pi, name=f"R_min_{c}") for c in categorias_dispersion}
        R_max_cat = {c: mdl.continuous_var(lb=p['dispersion_acumulada_previa'][c],
                         ub=p['dispersion_acumulada_previa'][c]+Pi, name=f"R_max_{c}")
                     for c in categorias_dispersion}
        for c, miembros in categorias_dispersion.items():
            base_c = min(p['ingreso_acumulado'][i] for i in miembros)
            for i in miembros:
                saldo = p['ingreso_acumulado'][i] - base_c + R[i]
                mdl.add_constraint(R_min_cat[c] <= saldo, ctname=f"R_min_{c}_{i}")
                mdl.add_constraint(R_max_cat[c] >= saldo, ctname=f"R_max_{c}_{i}")
        dispersion = mdl.sum(R_max_cat[c] - R_min_cat[c] for c in categorias_dispersion)
    else:
        R_min_cat, R_max_cat, dispersion = {}, {}, 0

    participantes_posibles = [
        i for i in I if par["gamma"][p["categoria"][i]] > 0 and sesiones_instr[i]
    ]
    if participantes_posibles:
        trabaja = mdl.binary_var_dict(participantes_posibles, name="trabaja")
        for i in trabaja:
            mdl.add_constraint(
                trabaja[i] <= mdl.sum(y[i, h] for h in sesiones_instr[i]),
                ctname=f"participa_si_asignado_{i}"
            )
            for h in sesiones_instr[i]:
                mdl.add_constraint(y[i, h] <= trabaja[i], ctname=f"participacion_{i}_{h}")
        participacion = mdl.sum(par["gamma"][p["categoria"][i]] * trabaja[i] for i in trabaja)
    else:
        trabaja, participacion = {}, 0

    if par["alpha"] > 0 and conjuntos["Senior"] and conjuntos["Initial"]:
        # Si no hay candidatos de ambas categorías para una sesión, t nunca
        # puede valer 1 y no se necesita crear esa variable.
        hs_mentoria = [
            h for h in H
            if any(i in conjuntos["Senior"] for i in instr_sesion[h])
            and any(i in conjuntos["Initial"] for i in instr_sesion[h])
        ]
        t = mdl.binary_var_dict(hs_mentoria, name="mentoria_sesion")
        for h in hs_mentoria:
            mdl.add_constraint(
                t[h] <= mdl.sum(y[i, h] for i in instr_sesion[h] if i in conjuntos["Senior"]),
                ctname=f"mentoria_senior_{h}"
            )
            mdl.add_constraint(
                t[h] <= mdl.sum(y[i, h] for i in instr_sesion[h] if i in conjuntos["Initial"]),
                ctname=f"mentoria_initial_{h}"
            )
        mentoria = mdl.sum(len(p["agenda_sesion"][h]) * t[h] for h in hs_mentoria)
    else:
        t, mentoria = {}, 0

    # Meta individual flexible. La conjunción es exacta incluso con alpha=0.
    # Se mantienen estos auxiliares con mu=0 para el control del piloto.
    meta = par["meta_mentoria"]
    senior_presente, acomp, dias_mentoria, faltante_mentoria = {}, {}, {}, {}
    if meta > 0 and conjuntos["Initial"]:
        hs_individual = [h for h in H
                         if any(i in conjuntos["Senior"] for i in instr_sesion[h])
                         and any(i in conjuntos["Initial"] for i in instr_sesion[h])]
        senior_presente = mdl.binary_var_dict(hs_individual, name="senior_presente")
        for h in hs_individual:
            seniors = [j for j in instr_sesion[h] if j in conjuntos["Senior"]]
            mdl.add_constraint(senior_presente[h] <= mdl.sum(y[j, h] for j in seniors),
                               ctname=f"presencia_senior_max_{h}")
            for j in seniors:
                mdl.add_constraint(senior_presente[h] >= y[j, h],
                                   ctname=f"presencia_senior_min_{j}_{h}")
        pares_mentoria = [(i, h) for h in hs_individual for i in instr_sesion[h]
                         if i in conjuntos["Initial"]]
        acomp = mdl.binary_var_dict(pares_mentoria, name="acompanamiento")
        for i, h in pares_mentoria:
            mdl.add_constraint(acomp[i, h] <= y[i, h], ctname=f"acomp_initial_{i}_{h}")
            mdl.add_constraint(acomp[i, h] <= senior_presente[h], ctname=f"acomp_senior_{i}_{h}")
            mdl.add_constraint(acomp[i, h] >= y[i, h] + senior_presente[h] - 1,
                               ctname=f"acomp_conjunto_{i}_{h}")
        dias_mentoria = {i: mdl.sum(
            len(set(p["agenda_sesion"][h]) & set(DIAS_INICIO)) * acomp[i, h]
            for h in hs_individual if (i, h) in acomp) for i in conjuntos["Initial"]}
        faltante_mentoria = mdl.continuous_var_dict(conjuntos["Initial"], lb=0, ub=meta,
                                                   name="faltante_mentoria")
        for i in conjuntos["Initial"]:
            mdl.add_constraint(dias_mentoria[i] + faltante_mentoria[i] >= meta,
                               ctname=f"meta_mentoria_{i}")
    deficit_mentoria = mdl.sum(faltante_mentoria.values())

    protegidos = par["protegidos"] if (par["eta"] > 0 and par["L"] > 0) else []
    faltante = mdl.continuous_var_dict(protegidos, lb=0, ub=par["L"], name="faltante_ingreso")
    for i in protegidos:
        mdl.add_constraint(R[i] + faltante[i] >= par["L"],
                           ctname=f"proteccion_ingreso_{i}")
    deficit_ingreso = mdl.sum(faltante[i] for i in protegidos)

    hay_jerarquia = bool(conjuntos["SemiSenior"] and conjuntos["Initial"])
    s_D = 0  # Sin variable ni restricciones; se recalcula solo como dato descriptivo.
    if hay_jerarquia and par["lambda_ingresos"] > 0:
        s_R = mdl.continuous_var(lb=0, ub=Pi, name="exceso_ingresos_initial")
        for i in conjuntos["Initial"]:
            for j in conjuntos["SemiSenior"]:
                mdl.add_constraint(s_R >= R[i] - R[j],
                                   ctname=f"jerarquia_ingresos_{i}_{j}")
    else:
        s_R = 0

    fragmentacion = (
        mdl.sum(
            (len(p["agenda"][g]) / n[g])
            * (mdl.sum(x[i, g] for i in instr_reserva[g]) - a[g])
            for g in G if n[g] > 1 and len(instr_reserva[g]) > 1
        ) if par["beta"] > 0 else 0
    )
    jornadas_efectivas = mdl.sum(J_nuevas[i] for i in I) if par["kappa"] > 0 else 0
    Q = (R_min_global - par["rho"] * (dispersion-sum(p['dispersion_acumulada_previa'].values()))
         + participacion + par["alpha"] * mentoria - par["beta"] * fragmentacion
         - par["eta"] * deficit_ingreso - par["kappa"] * jornadas_efectivas
         - par["lambda_ingresos"] * s_R - par["mu"] * deficit_mentoria)
    cobertura = mdl.sum(a[g] for g in G)

    return {
        "mdl": mdl, "x": x, "m": m, "y": y, "a": a, "R": R,
        "R_min_global": R_min_global+p['minimo_acumulado_previo'],
        "mejora_minimo": R_min_global, "J_nuevas": J_nuevas, "J_quincena": J_quincena,
        "trabaja": trabaja, "t": t, "faltante": faltante,
        "senior_presente": senior_presente, "acompanamiento": acomp,
        "dias_mentoria_individual": dias_mentoria, "faltante_mentoria": faltante_mentoria,
        "deficit_mentoria": deficit_mentoria,
        "R_min_cat": R_min_cat, "R_max_cat": R_max_cat,
        "dispersion": dispersion, "participacion": participacion,
        "mentoria": mentoria, "fragmentacion": fragmentacion,
        "jornadas_efectivas": jornadas_efectivas,
        "deficit_ingreso": deficit_ingreso, "s_D": s_D, "s_R": s_R,
        "Q": Q, "B": p["B"], "cobertura": cobertura,
        "pares_validos": pares, "pares_sesion_validos": pares_sesion,
    }


def _fijar_parametro(mdl, ruta: str, valor) -> None:
    """Fija un parámetro de CPLEX por su ruta ('mip.tolerances.mipgap'); avisa si falla."""
    try:
        objeto = mdl.parameters
        partes = ruta.split(".")
        for parte in partes[:-1]:
            objeto = getattr(objeto, parte)
        setattr(objeto, partes[-1], valor)
    except Exception as exc:  # el nombre depende de la versión instalada (B.3 del plan)
        print(f"AVISO: no se pudo fijar '{ruta}' = {valor}: {exc}. "
              "Verificar el nombre del parámetro en la versión instalada de DOcplex.")


def _configurar(mdl, opc: Opciones, brecha: float | None, brecha_abs: float | None) -> None:
    if brecha is not None:
        _fijar_parametro(mdl, "mip.tolerances.mipgap", brecha)
    if brecha_abs is not None:
        _fijar_parametro(mdl, "mip.tolerances.absmipgap", brecha_abs)
    if opc.tiempo_limite is not None:
        # Estos parámetros son obligatorios: no continuar si CPLEX los rechaza.
        mdl.parameters.clocktype = 2  # tiempo de pared, no CPU
        mdl.parameters.timelimit = float(opc.tiempo_limite)
    _fijar_parametro(mdl, "threads", int(opc.hilos))
    _fijar_parametro(mdl, "randomseed", int(opc.semilla))


def _es_optimo(mdl) -> bool:
    estado = str(getattr(mdl.solve_details, "status", "")).lower()
    return "optimal" in estado and "infeasible" not in estado


def _finito(valor) -> float | None:
    try:
        valor = float(valor)
    except (TypeError, ValueError):
        return None
    return valor if math.isfinite(valor) else None


def _detalle_etapa(mdl, nombre: str, solucion, tiempo_monotono_s=None) -> dict:
    detalles = mdl.solve_details
    estado = str(getattr(detalles, "status", ""))
    brecha = _finito(getattr(detalles, "mip_relative_gap", None))
    cplex_s = _finito(getattr(detalles, "time", None))
    medido_s = _finito(tiempo_monotono_s)
    aceptado = solucion is not None and _es_optimo(mdl)
    # Criterio conservador: nunca inferir exactitud del texto "optimal, tolerance".
    exacto = (aceptado and "tolerance" not in estado.lower()
              and brecha == 0.0)
    diferencia = cplex_s - medido_s if cplex_s is not None and medido_s is not None else None
    return {
        "etapa": nombre, "estado": estado,
        "factible": solucion is not None,
        "optimo": aceptado,  # Legado: incluye optimalidad dentro de tolerancia.
        "tolerancia_alcanzada": aceptado,
        "optimo_exacto_segun_solver": exacto,
        "brecha_relativa": brecha,
        "tiempo_s": cplex_s,  # Legado: conservar la fuente, sin corregirla.
        "tiempo_cplex_s": cplex_s,
        "tiempo_monotono_s": medido_s,
        "diferencia_tiempos_s": diferencia,
        "revision_tiempo_recomendada": (
            abs(diferencia) > max(1.0, 0.05 * medido_s)
            if diferencia is not None else False
        ),
        "objetivo": _finito(solucion.objective_value) if solucion is not None else None,
    }


def _resolver_etapa(mdl, nombre: str, log: bool):
    """Medir exactamente la llamada solve, sin alterar parámetros ni objetivos."""
    inicio = time.perf_counter()
    solucion = mdl.solve(log_output=log)
    transcurrido = time.perf_counter() - inicio
    return solucion, _detalle_etapa(mdl, nombre, solucion, transcurrido)


def _extraer_plan(p: dict, mod: dict, solucion) -> dict:
    """Pasa de la solución del solver a {instructor: [(grupo, alumnos)]}."""
    I, G = p["I"], p["G"]
    cubiertas = [g for g in G if solucion.get_value(mod["a"][g]) > 0.5]
    asignaciones = {
        i: [
            (g, int(round(solucion.get_value(mod["m"][i, g]))))
            for g in cubiertas if (i, g) in mod["x"]
            and solucion.get_value(mod["x"][i, g]) > 0.5
        ]
        for i in I
    }
    return {"cubiertas": cubiertas, "asignaciones": asignaciones}


def _opciones_con_presupuesto(opc: Opciones, inicio: float) -> Opciones | None:
    restante = opc.tiempo_total - (time.perf_counter() - inicio)
    if restante <= 0:
        return None
    limite = min(restante, opc.tiempo_limite) if opc.tiempo_limite is not None else restante
    return replace(opc, tiempo_limite=limite)


def resolver_en_etapas(p: dict, mod: dict, opc: Opciones, log: bool) -> dict:
    """Dos etapas: cobertura y calidad en dinero; sin desempate."""
    inicio = time.perf_counter()
    mdl, I, G = mod["mdl"], p["I"], p["G"]
    etapas = []
    salida = {"etapas": etapas, "plan": None, "plan_etapa2": None, "N_max": None,
              "Q_estrella": None, "cobertura_probada": False, "calidad_probada": False,
              "desempate": False}

    # Etapa 1: maximizar suma de a_g -> N_max.
    print("\n[ETAPA 1/2] Maximizando reservas cubiertas...", flush=True)
    mdl.maximize(mod["cobertura"])
    opc1 = _opciones_con_presupuesto(opc, inicio)
    if opc1 is None:
        return salida
    _configurar(mdl, opc1, brecha=0.0, brecha_abs=0.0)
    sol1, det1 = _resolver_etapa(mdl, "1_cobertura", log)
    etapas.append(det1)
    print(f"[ETAPA 1] {det1['estado']} | cobertura encontrada: "
          f"{int(round(sol1.objective_value)) if sol1 is not None else 'sin solución'}",
          flush=True)
    if sol1 is None:
        return salida
    N_max = int(round(sol1.objective_value))
    salida["N_max"] = N_max
    salida["cobertura_probada"] = det1["optimo"]
    salida["plan"] = _extraer_plan(p, mod, sol1)

    # Etapa 2: suma de a_g >= N_max y maximizar Q en unidades monetarias (sin dividir
    # por B). No depende del tamaño de B, que es lo que fragiliza al modelo único.
    opc2 = _opciones_con_presupuesto(opc, inicio)
    if opc2 is None:
        print("Presupuesto total agotado. Se conserva el plan factible de cobertura.", flush=True)
        return salida
    mdl.add_constraint(mod["cobertura"] >= N_max, ctname="cobertura_minima_etapa2")
    from docplex.mp.constants import WriteLevel
    mdl.add_mip_start(sol1, write_level=WriteLevel.AllVars, complete_vars=True)

    print("[ETAPA 2/2] Optimizando Q con mínimo GLOBAL y jerarquía flexible de ingresos SS/Initial...", flush=True)
    mdl.maximize(mod["Q"])
    _configurar(mdl, opc2, brecha=opc.brecha, brecha_abs=opc.brecha_abs)
    sol2, det2 = _resolver_etapa(mdl, "2_calidad", log)
    etapas.append(det2)
    print(f"[ETAPA 2] {det2['estado']} | Q encontrado: "
          f"{sol2.objective_value:,.2f}" if sol2 is not None else
          f"[ETAPA 2] {det2['estado']} | sin solución", flush=True)
    if sol2 is None:
        return salida  # plan factible de la etapa 1, con la calidad sin optimizar
    salida["Q_estrella"] = sol2.objective_value
    salida["calidad_probada"] = det2["optimo"]
    salida["plan_etapa2"] = _extraer_plan(p, mod, sol2)
    salida["plan"] = salida["plan_etapa2"]

    return salida


def _objetivo_z(p: dict, mod: dict):
    """Z = 2 * suma(a) + Q / B (10.8)."""
    return 2.0 * mod["cobertura"] + mod["Q"] / p["B"]


def resolver_modelo_unico(p: dict, mod: dict, opc: Opciones, log: bool) -> dict:
    """Un solo problema: Z = 2 * suma(a) + Q / B (10.8), como el programa anterior."""
    mdl = mod["mdl"]
    mdl.maximize(_objetivo_z(p, mod))
    _configurar(mdl, replace(opc, tiempo_limite=min(opc.tiempo_total, opc.tiempo_limite)
                if opc.tiempo_limite is not None else opc.tiempo_total),
                brecha=opc.brecha, brecha_abs=None)
    sol, det = _resolver_etapa(mdl, "unica_Z", log)
    salida = {"etapas": [det], "plan": None, "plan_etapa2": None, "N_max": None,
              "Q_estrella": None, "cobertura_probada": False, "calidad_probada": False,
              "desempate": False}
    if sol is None:
        return salida
    salida["plan"] = _extraer_plan(p, mod, sol)
    salida["Z_solver"] = sol.objective_value
    salida["Q_solver"] = sol.get_value(mod["Q"])
    salida["cobertura_probada"] = det["optimo"]
    salida["calidad_probada"] = det["optimo"]
    return salida


def verificar_resultado(p: dict, res: dict, opc: Opciones) -> dict:
    """Compara el plan del solver con la evaluación independiente v7."""
    ev = evaluar_plan(p, res["plan"]["asignaciones"])
    ver = {"ok": True, "errores": list(ev["errores"]),
           "coincide_con_solver": True, "detalle": {}}
    tol = TOLERANCIA_VERIFICACION
    if opc.modo == "unico":
        Z_solver = res.get("Z_solver")
        if Z_solver is not None:
            dif = ev["Z"] - Z_solver
            coincide = abs(dif) <= tol * max(1.0, abs(ev["Z"]))
            ver["detalle"] = {"Z_solver": Z_solver, "Z_recalculado": ev["Z"],
                              "diferencia": dif}
            if not coincide:
                ver["coincide_con_solver"] = False
                ver["errores"].append(
                    f"El valor de Z informado por el solver ({Z_solver:.9g}) no coincide con el "
                    f"recalculado ({ev['Z']:.9g}); usar --modo etapas."
                )
    else:
        if res["N_max"] is not None and ev["N"] < res["N_max"]:
            ver["errores"].append(
                f"La cobertura del plan ({ev['N']}) es menor que N_max ({res['N_max']})."
            )
        if res["plan_etapa2"] is not None:
            ev2 = evaluar_plan(p, res["plan_etapa2"]["asignaciones"])
            Qs = res["Q_estrella"]
            dif = ev2["Q"] - Qs
            # R_min y R_max pueden quedar sin ajustar dentro de la brecha absoluta.
            coincide = abs(dif) <= max(tol * max(1.0, abs(ev2["Q"])), opc.brecha_abs)
            ver["detalle"] = {"Q_solver_etapa2": Qs, "Q_recalculado_etapa2": ev2["Q"],
                              "diferencia": dif}
            ver["errores"].extend(f"(plan de la etapa 2) {e}" for e in ev2["errores"])
            if not coincide:
                ver["coincide_con_solver"] = False
                ver["errores"].append(
                    f"Q de la etapa 2 según el solver ({Qs:.9g}) y recalculado ({ev2['Q']:.9g}) "
                    "difieren más que la tolerancia."
                )
    ver["ok"] = not ver["errores"]
    return {"ver": ver, "ev": ev}


# ----------------------------------------------------------------------------
# Reporte
# ----------------------------------------------------------------------------
def _reporte_equidad_acumulada(p: dict, ev: dict) -> dict:
    return {
        'criterio_equidad': 'ingresos_acumulados',
        'ingreso_minimo_global': ev['E'],
        'ingreso_minimo_nuevas_reservas': ev['minimo_ingreso_nuevo'],
        'equidad_acumulada': {
            'alcance': 'Todas las quincenas desde el inicio del registro, sin ventana móvil.',
            'reconocimiento': 'Importe completo de cada reserva nueva al aceptarla; la herencia no se suma otra vez.',
            'inicio_registro_en_cero': list(p['inicio_registro_ingresos']),
            'minimo_anterior': p['minimo_acumulado_previo'],
            'dispersion_anterior': sum(p['dispersion_acumulada_previa'].values()),
            'mejora_minimo': ev['mejora_minimo'],
            'cambio_dispersion': ev['cambio_dispersion'],
            'calidad_centrada_en_historial': True,
            'piso_y_jerarquia': 'ingresos_nuevos',
        },
        'por_categoria_acumulado': {
            c: {'minimo': min(ev['A'][i] for i in miembros),
                'maximo': max(ev['A'][i] for i in miembros),
                'promedio': sum(ev['A'][i] for i in miembros)/len(miembros),
                'dispersion': max(ev['A'][i] for i in miembros)-min(ev['A'][i] for i in miembros)}
            for c,miembros in p['activos'].items()
        },
    }


def _imprimir_acumulados(p: dict, ev: dict) -> None:
    print('\nINGRESOS ACUMULADOS ENTRE QUINCENAS')
    for i in p['I']:
        print(f"  {i}: anterior={p['ingreso_acumulado'][i]:,.2f}; "
              f"nuevo={ev['R'][i]:,.2f}; acumulado siguiente={ev['A'][i]:,.2f}")
    print(f"Mínimo acumulado: {ev['E']:,.2f}; mínimo de ingresos nuevos: {ev['minimo_ingreso_nuevo']:,.2f}")


def _dias_libres_por_instructor(p: dict, asignaciones: dict) -> dict:
    """Días resultantes del plan; no confundir bloqueos con francos asignados."""
    dias = set(DIAS_INICIO)
    resultado = {}
    for i in p["I"]:
        trabajo = set(p["prev_work"][i])
        obligatorios = set(p["prev_rest"][i])
        for g, alumnos in asignaciones.get(i, []):
            if alumnos <= 0:
                continue
            trabajo.update(p["agenda"][g])
            if g in p["g_aow"]:
                obligatorios.add(p["fin"][g] + 1)
        sin_trabajo = dias - trabajo
        bloqueados = dias & p["prev_block"][i]
        libres = sin_trabajo - bloqueados
        resultado[i] = {
            "dias_sin_trabajo_quincena": sorted(sin_trabajo),
            "dias_libres_quincena": sorted(libres),
            "descansos_obligatorios_quincena": sorted(obligatorios & sin_trabajo),
            "otras_indisponibilidades_quincena": sorted(bloqueados),
        }
    return resultado


def _imprimir_dias_libres(instructores: dict) -> None:
    print("\nDÍAS LIBRES POR INSTRUCTOR (días 1 a 14 de la quincena)")
    print("Días libres resultantes del plan; los bloqueos se muestran por separado.")
    for i, info in instructores.items():
        def lista(campo):
            return ", ".join(map(str, info[campo])) or "ninguno"
        print(f"  {i} ({info['categoria']}): días libres: {lista('dias_libres_quincena')}")
        print(f"    Descansos obligatorios incluidos: {lista('descansos_obligatorios_quincena')}")
        print(f"    Otras indisponibilidades: {lista('otras_indisponibilidades_quincena')}")


def _fecha_reporte(timestamp_corrida: str) -> dict:
    local = datetime.fromisoformat(timestamp_corrida).astimezone(ZoneInfo(ZONA_REPORTE))
    return {"fecha_hora_local": local.isoformat(timespec="seconds"),
            "zona_horaria_reporte": ZONA_REPORTE}


def _nombre_reporte(inicio_corrida: datetime, carpeta: Path = Path('.')) -> str:
    local = inicio_corrida.astimezone(ZoneInfo(ZONA_REPORTE))
    base = f"Plan_Buceo_{local:%Y-%m-%d_%H-%M-%S}"
    destino = carpeta / f"{base}.json"
    numero = 2
    while destino.exists():
        destino = carpeta / f"{base}_{numero:02d}.json"
        numero += 1
    return str(destino)


def _construir_reporte(p: dict, res: dict, ver: dict, ev: dict, opc: Opciones) -> dict:
    I, G, n, par = p["I"], p["G"], p["n"], p["par"]
    asignaciones = res["plan"]["asignaciones"]
    dias_libres = _dias_libres_por_instructor(p, asignaciones)
    cubiertas = ev["cubiertas"]
    pendientes = [g for g in G if g not in cubiertas]
    etapas = res["etapas"]
    optimo = (
        res["cobertura_probada"] and res["calidad_probada"]
        and all(e["optimo"] for e in etapas)
    )
    confiable = optimo and ver["ok"]

    por_categoria = {}
    for c, integrantes in p["activos"].items():
        valores = [ev["R"][i] for i in integrantes]
        por_categoria[c] = {
            "integrantes": len(integrantes),
            "minimo": round(min(valores), 2),
            "maximo": round(max(valores), 2),
            "promedio": round(sum(valores) / len(valores), 2),
            "dispersion": round(max(valores) - min(valores), 2),
            "con_reservas_nuevas": sum(ev["phi"][i] for i in integrantes),
        }

    return {
        "estado": " | ".join(f"{e['etapa']}: {e['estado']}" for e in etapas),
        "optimo": optimo,  # Legado: tolerancias alcanzadas, no necesariamente exacto.
        "factibilidad_verificada": ver["ok"],
        "tolerancias_alcanzadas": optimo,
        "optimo_exacto_segun_solver": bool(etapas) and all(
            e["optimo_exacto_segun_solver"] for e in etapas
        ),
        "confiable": confiable,
        "cobertura_probada": res["cobertura_probada"],
        "reservas_totales": len(G),
        "reservas_cubiertas": cubiertas,
        "reservas_pendientes": pendientes,
        "alumnos_atendidos": ev["alumnos_atendidos"],
        "alumnos_sin_atender": sum(n[g] for g in pendientes),
        "pendientes_detalle": [
            {"id": g, "alumnos": n[g], "inicio": p["inicio"][g],
             "ruta": list(p["rutas"][g])}
            for g in pendientes
        ],
        "instructores": {
            i: {
                "categoria": p["categoria"][i],
                "ingresos_nuevos": round(ev["R"][i], 2),
                "ingreso_acumulado_anterior": p['ingreso_acumulado'][i],
                "ingreso_acumulado": ev['A'][i],
                "dias_nuevos_totales": ev["J"][i],
                "jornadas_efectivas_sesiones": ev["J"][i],
                "dias_trabajados_quincena": ev["dias_trabajados"][i],
                "jornadas_trabajadas_quincena": ev["J_quincena"][i],
                "dias_trabajo_heredado_en_quincena": sorted(
                    d for d in p["prev_work"][i] if d <= HORIZONTE
                ),
                "descansos_quincena": ev["dias_sin_trabajo"][i],  # Campo legado.
                **dias_libres[i],
                "asignaciones": [
                    {"grupo": g, "alumnos": alumnos} for g, alumnos in asignaciones[i]
                ],
                **({"faltante_ingreso": round(ev["faltante"][i], 2)}
                   if i in ev["faltante"] else {}),
            } for i in I
        },
        "por_categoria": por_categoria,
        **_reporte_equidad_acumulada(p, ev),
        "sesiones": ev["sesiones"],
        "sesiones_activas": ev["sesiones_activas"],
        "sesiones_compartidas": ev["sesiones_compartidas"],
        "jornadas_efectivas": ev["T"],
        "jornadas_ahorradas_por_compartir": ev["jornadas_ahorradas"],
        "jerarquia_semisenior_initial": {
            "activa": bool(par["lambda_ingresos"] > 0 and p["conjuntos"]["SemiSenior"] and p["conjuntos"]["Initial"]),
            "criterio": "ingresos_nuevos",
            "tipo": "preferencia_flexible",
            "jerarquia_dias_activa": False,
            "exceso_dias_solo_descriptivo": True,
            "exceso_dias_initial": ev["s_D"],
            "exceso_ingresos_initial": round(ev["s_R"], 2),
            "max_dias_initial_quincena": max((ev["J_quincena"][i] for i in p["conjuntos"]["Initial"]), default=0),
            "min_dias_semisenior_quincena": min((ev["J_quincena"][j] for j in p["conjuntos"]["SemiSenior"]), default=0),
            "max_ingreso_initial": max((ev["R"][i] for i in p["conjuntos"]["Initial"]), default=0),
            "min_ingreso_semisenior": min((ev["R"][j] for j in p["conjuntos"]["SemiSenior"]), default=0),
        },
        "indicadores": {
            "N": ev["N"], "R_min_global": round(ev["R_min_global"], 4),
            "E": round(ev["E"], 4), "V": round(ev["V"], 4),
            "mejora_minimo": round(ev['mejora_minimo'],4),
            "cambio_dispersion": round(ev['cambio_dispersion'],4),
            "P": round(ev["P"], 4), "M": round(ev["M"], 4), "F": round(ev["F"], 6),
            "Def": round(ev["Def"], 4), "T": ev["T"], "U": ev["U"],
            "s_D": ev["s_D"], "s_R": round(ev["s_R"], 4),
            "Q": round(ev["Q"], 4),
            "Z": round(ev["Z"], 9), "B": round(p["B"], 4), "Pi": round(p["Pi"], 2),
        },
        "version_modelo": VERSION_MODELO,
        "mentoria_individual": ev["mentoria_individual"],
        "deficit_mentoria": ev["U"],
        "historial_trabajo": {i: sorted(p["historial"][i]) for i in I},
        "dias_mentoria": round(ev["M"], 2),
        "fragmentacion": round(ev["F"], 3),
        "instructores_con_reservas_nuevas": sum(ev["phi"].values()),
        "instructores_con_reservas_nuevas_por_categoria": {
            c: v["con_reservas_nuevas"] for c, v in por_categoria.items()
        },
        "valor_calidad": round(ev["Q"], 4),
        "deficit_ingreso": round(ev["Def"], 2),
        "pago_total_nuevas_reservas": round(sum(ev["R"].values()), 2),
        "parametros": {
            "fuente": par["fuente"],
            "rho": par["rho"], "gamma": par["gamma"],
            "alpha": par["alpha"], "beta": par["beta"], "eta": par["eta"],
            "kappa": par["kappa"],
            "mu": par["mu"], "meta_mentoria": par["meta_mentoria"],
            "lambda_dias": par["lambda_dias"], "lambda_ingresos": par["lambda_ingresos"],
            "L": par["L"], "piso_tipo": par["piso_tipo"], "fuente_piso": par["fuente_piso"],
        },
        "resolucion": {
            "modo": opc.modo,
            "N_max": res["N_max"],
            "Q_estrella": _finito(res["Q_estrella"]),
            "cobertura_probada": res["cobertura_probada"],
            "calidad_probada": res["calidad_probada"],
            "desempate_aplicado": res["desempate"],
            "huella_plan": huella_plan(asignaciones),
            "etapas": etapas,
            "solver": {"brecha_relativa": opc.brecha, "brecha_absoluta": opc.brecha_abs,
                       "tiempo_limite_s": opc.tiempo_limite, "tiempo_total_s": opc.tiempo_total,
                       "reloj": "pared", "hilos": opc.hilos,
                       "semilla": opc.semilla},
        },
        "verificacion": ver,
        "advertencias": list(par["advertencias"]) + [
            f"{e['etapa']}: diferencia entre tiempo CPLEX y reloj monotónico; revisar medición."
            for e in etapas if e["revision_tiempo_recomendada"]
        ],
    }


def _imprimir_mentoria_individual(ev: dict) -> None:
    print("\nMENTORÍA INDIVIDUAL (reservas nuevas, días 1–14)")
    if not ev["mentoria_individual"]:
        print("  No aplica: no hay Initial.")
    for i, v in ev["mentoria_individual"].items():
        dias = v["dias_mentoria_nueva_quincena"]
        print(f"  {i}: {len(dias)} días; meta={v['meta_dias']}; "
              f"faltan={v['deficit_dias']}; días={dias}")
    print(f"  Déficit total de mentoría: {ev['U']} días (preferencia flexible).")


def _imprimir_parametros(p: dict) -> None:
    par = p["par"]
    print("\nPARÁMETROS DE PREFERENCIA (7.4)  [fuente: " + par["fuente"] + "]")
    print("  gamma : " + ", ".join(f"{c}={par['gamma'][c]:g}" for c in p["activos"]))
    print(f"  rho={par['rho']:g}  alpha={par['alpha']:g}  beta={par['beta']:g}  "
          f"eta={par['eta']:g}  kappa={par['kappa']:g}  L={par['L']:,.2f}")
    print(f"  jerarquía SS/Initial SOLO ingresos: "
          f"lambda_ingresos={par['lambda_ingresos']:g} "
          f"(preferencia FLEXIBLE sobre ingresos de reservas nuevas)")
    print(f"  Pi={p['Pi']:,.2f}  B={p['B']:,.2f}")
    print(f"  Mentoría individual FLEXIBLE: meta={par['meta_mentoria']} días por Initial "
          f"(nuevas reservas, días 1–14); mu={par['mu']:g} por día faltante.")
    print(f"  Equidad: mínimo GLOBAL y dispersión de ingresos ACUMULADOS; piso y jerarquía sobre ingresos NUEVOS.")
    print("  Agrupación de reservas: mismo inicio/ruta y atributos operativos compatibles")
    print(f"  Piso flexible: {par['piso_tipo']} | L={par['L']:,.2f} "
          f"| protegidos={len(par['protegidos'])}")
    for aviso in par["advertencias"]:
        print("  ADVERTENCIA " + aviso)


def _imprimir_reporte(p: dict, res: dict, ver: dict, ev: dict, resultado: dict,
                      siguiente_entrada: dict | None, salida_siguiente: str,
                      salida_reporte: str, opc: Opciones) -> None:
    I, G, n, pago = p["I"], p["G"], p["n"], p["pago"]
    asignaciones = res["plan"]["asignaciones"]
    dias_libres = _dias_libres_por_instructor(p, asignaciones)
    cubiertas = ev["cubiertas"]
    pendientes = [g for g in G if g not in cubiertas]

    print("\nSOLVER")
    for e in res["etapas"]:
        brecha = "" if e["brecha_relativa"] is None else f", brecha={e['brecha_relativa']:.2e}"
        tiempo = (f", medido={e['tiempo_monotono_s']:.2f} s" if e.get("tiempo_monotono_s") is not None else "")
        if e.get("tiempo_cplex_s") is not None:
            tiempo += f", CPLEX={e['tiempo_cplex_s']:.2f} s"
        objetivo = "" if e["objetivo"] is None else f", objetivo={e['objetivo']:,.6f}"
        print(f"  Etapa {e['etapa']}: {e['estado']}{brecha}{tiempo}{objetivo}")
    if not resultado["cobertura_probada"]:
        print("AVISO: solución factible; cobertura máxima aún no demostrada.")
    elif not resultado["optimo"]:
        print("AVISO: la cobertura es óptima, pero la calidad no se probó óptima.")
    if resultado.get("tolerancias_alcanzadas") and not resultado.get("optimo_exacto_segun_solver"):
        print("  Calidad dentro de tolerancia; no se declara óptimo exacto.")
    for e in res["etapas"]:
        if e.get("revision_tiempo_recomendada"):
            print(f"  AVISO: revisar medición de tiempo de {e['etapa']}.")
    if ver["ok"]:
        print("  Verificación independiente: correcta (restricciones duras y Q recalculados).")
    else:
        print("  VERIFICACIÓN INDEPENDIENTE FALLIDA:")
        for error in ver["errores"]:
            print("    - " + error)

    print("\nCOBERTURA")
    print(f"  Reservas cubiertas: {len(cubiertas)} / {len(G)}")
    print(f"  Reservas sin cubrir: {len(pendientes)}")
    print(f"  Alumnos atendidos: {resultado['alumnos_atendidos']}")
    print(f"  Alumnos no atendidos: {resultado['alumnos_sin_atender']}")
    print("\nRESERVAS SIN CUBRIR")
    if not pendientes:
        print("  Ninguna")
    for g in pendientes:
        print(f"  {g}: {n[g]} alumnos, día {p['inicio'][g]}, "
              f"ruta {' -> '.join(p['rutas'][g])}")

    print("\nASIGNACIONES")
    for g in cubiertas:
        equipo = [f"{i}({alumnos})" for i in I
                  for gg, alumnos in asignaciones[i] if gg == g]
        ruta = " -> ".join(p["rutas"][g])
        print(f"  {g}: días {p['inicio'][g]}-{p['fin'][g]}, "
              f"{ruta}, {n[g]} alumnos: {', '.join(equipo)}; "
              f"pago/alumno={pago[g]:,.2f}")
    print("\nSESIONES DE ENSEÑANZA REALES")
    for sesion in ev["sesiones"]:
        miembros = ", ".join(
            f"{i}({datos['alumnos']} alumnos; {', '.join(datos['por_reserva'])})"
            for i, datos in sesion["equipo"].items()
        )
        compartida = " [COMPARTIDA]" if len(sesion["reservas"]) > 1 else ""
        print(
            f"  {sesion['id']}: días {sesion['inicio']}-{sesion['fin']}, "
            f"{' -> '.join(sesion['ruta'])}; reservas "
            f"{', '.join(sesion['reservas'])}{compartida}; "
            f"{sesion['alumnos']} alumnos; {miembros}"
        )
    print(
        f"Sesiones activas: {ev['sesiones_activas']} | "
        f"Sesiones con varias reservas: {ev['sesiones_compartidas']} | "
        f"Jornadas efectivas: {ev['T']} | "
        f"Jornadas ahorradas por compartir: {ev['jornadas_ahorradas']}"
    )
    print("\nINGRESOS Y TRABAJO (nuevas reservas)")
    for i in I:
        print(f"  {i:>4s} ({p['categoria'][i]:>10s}): "
              f"ingreso={ev['R'][i]:>10,.2f}, "
              f"jornadas efectivas={ev['J'][i]}, "
              f"días trabajados esta quincena={ev['dias_trabajados'][i]}")
    _imprimir_dias_libres(resultado["instructores"])
    _imprimir_acumulados(p, ev)
    print("\nINGRESOS NUEVOS POR CATEGORÍA")
    for c, datos_c in resultado["por_categoria"].items():
        print(f"  {c}: mínimo={datos_c['minimo']:,.2f}, máximo={datos_c['maximo']:,.2f}, "
              f"promedio={datos_c['promedio']:,.2f}, "
              f"con reservas nuevas={datos_c['con_reservas_nuevas']} / {datos_c['integrantes']}")
    par = p["par"]
    print("\nJERARQUÍA FLEXIBLE SEMISENIOR / INITIAL: SOLO INGRESOS")
    if p["conjuntos"]["SemiSenior"] and p["conjuntos"]["Initial"]:
        print(f"  Mínimo de jornadas trabajadas en la quincena SemiSenior: "
              f"{min(ev['J_quincena'][j] for j in p['conjuntos']['SemiSenior'])}")
        print(f"  Máximo de jornadas trabajadas en la quincena Initial: "
              f"{max(ev['J_quincena'][i] for i in p['conjuntos']['Initial'])}")
        print(f"  Diferencia positiva de jornadas Initial (s_D, sin penalización): {ev['s_D']}")
        print(f"  Mínimo ingreso SemiSenior: "
              f"{min(ev['R'][j] for j in p['conjuntos']['SemiSenior']):,.2f}")
        print(f"  Máximo ingreso Initial: "
              f"{max(ev['R'][i] for i in p['conjuntos']['Initial']):,.2f}")
        print(f"  Exceso de ingreso Initial (s_R): {ev['s_R']:,.2f}")
    else:
        print("  No aplica: falta SemiSenior o Initial.")
    print("  Un Initial puede trabajar más días que un SemiSenior; no se penaliza esa diferencia.\n"
          "  La preferencia de ingresos es flexible, no una garantía de orden salarial.\n"
          "  Nota: la comparación de días incluye trabajo nuevo y heredado SOLO días 1-14.\n"
          "        Los ingresos se reconocen al aceptar reservas nuevas; T incluye días futuros.")
    print("\nFUNCIÓN DE CALIDAD (v7)")
    print(f"  E   (mínimo acumulado)           = {ev['E']:>14,.2f}; mejora={ev['mejora_minimo']:,.2f}")
    print(f"  V   (dispersión acumulada)       = {ev['V']:>14,.2f}; cambio={ev['cambio_dispersion']:,.2f}")
    print('  Q usa la mejora del mínimo y el cambio de dispersión respecto del historial.')
    print(f"  P   (participación)              = {ev['P']:>14,.2f}")
    print(f"  M   (días-sesión de mentoría)     = {ev['M']:>14,.2f}   +alpha*M = {par['alpha'] * ev['M']:>12,.2f}")
    print(f"  U   (días de mentoría faltantes)  = {ev['U']:>14,.2f}   -mu*U    = {-par['mu'] * ev['U']:>12,.2f}")
    print(f"  F   (fragmentación ponderada)    = {ev['F']:>14,.4f}   -beta*F  = {-par['beta'] * ev['F']:>12,.2f}")
    print(f"  Def (déficit de ingreso)            = {ev['Def']:>14,.2f}   -eta*Def = {-par['eta'] * ev['Def']:>12,.2f}")
    print(f"  T   (jornadas efectivas)          = {ev['T']:>14,.2f}   -kappa*T = {-par['kappa'] * ev['T']:>12,.2f}")
    print(f"  s_R (exceso ingreso Initial)      = {ev['s_R']:>14,.2f}   -lambda_ingresos*s_R = {-par['lambda_ingresos'] * ev['s_R']:>12,.2f}")
    print(f"  Q                                = {ev['Q']:>14,.2f}")
    print(f"  Z = 2*N + Q/B                    = {ev['Z']:>14.6f}   (N={ev['N']}, B={p['B']:,.2f})")
    _imprimir_mentoria_individual(ev)

    # ========================================================
    # COMPROMISOS PARA LA SIGUIENTE QUINCENA (11.3 del modelo)
    # ========================================================
    print("\nCOMPROMISOS PARA LA SIGUIENTE QUINCENA")
    if siguiente_entrada is None:
        print("  No se generó el archivo de la siguiente quincena (verificación fallida).")
    else:
        print("Solo se muestran actividades posteriores al día 14.")
        hay_compromisos = False
        for detalle in siguiente_entrada["instructores"]:
            trabajos = detalle["trabajo_previo"]
            descansos = detalle["descanso_obligatorio"]
            bloqueos = detalle["no_disponible"]
            if not (trabajos or descansos or bloqueos):
                continue
            hay_compromisos = True
            print(f"\n  {detalle['id']} ({detalle['categoria']})")
            if trabajos:
                print("    Trabajo pendiente:")
                for trabajo in trabajos:
                    dia_relativo = trabajo["dia"]
                    print(
                        f"      Día absoluto {HORIZONTE + dia_relativo} "
                        f"(próxima quincena: día {dia_relativo}) "
                        f"| Grupo(s) {', '.join(trabajo['grupos']) if trabajo.get('grupos') else trabajo.get('grupo', 'Sin especificar')} "
                        f"| {trabajo.get('curso', 'Sin especificar')}"
                    )
            if descansos:
                print("    Descanso obligatorio:")
                for dia_relativo in descansos:
                    print(f"      Día absoluto {HORIZONTE + dia_relativo} "
                          f"(próxima quincena: día {dia_relativo})")
            if bloqueos:
                print("    Otras indisponibilidades:")
                for dia_relativo in bloqueos:
                    print(f"      Día absoluto {HORIZONTE + dia_relativo} "
                          f"(próxima quincena: día {dia_relativo})")
        if not hay_compromisos:
            print("  No existen trabajos, descansos ni bloqueos pendientes para "
                  "la siguiente quincena.")
        print(f"Próximo JSON de entrada: {salida_siguiente}")
    print(f"Archivo reporte: {salida_reporte}")


def _resultado_sin_milp(p: dict, estado: str, salida_siguiente: str,
                        salida_reporte: str, timestamp_corrida: str) -> dict:
    """Casos sin instructores o sin reservas: no requieren crear un MILP."""
    I, G, n = p["I"], p["G"], p["n"]
    par = p["par"]
    ev = evaluar_plan(p, {i: [] for i in I})
    dias_libres = _dias_libres_por_instructor(p, {})
    resultado = {
        "timestamp_corrida": timestamp_corrida,
        **_fecha_reporte(timestamp_corrida),
        "version_modelo": VERSION_MODELO,
        "historial_trabajo": {i: sorted(p["historial"][i]) for i in I},
        "estado": estado,
        "optimo": True, "confiable": True, "cobertura_probada": True,
        "factibilidad_verificada": not ev["errores"],
        "verificacion": {"ok": not ev["errores"], "errores": ev["errores"]},
        "mentoria_individual": ev["mentoria_individual"],
        "deficit_mentoria": ev["U"],
        "valor_calidad": ev["Q"],
        "indicadores": {k: ev[k] for k in ("N", "E", "V", "P", "M", "F", "Def", "T", "s_D", "s_R", "U", "Q", "Z")},
        "reservas_totales": len(G),
        "reservas_cubiertas": [],
        "reservas_pendientes": list(G),
        "alumnos_atendidos": 0,
        "alumnos_sin_atender": sum(n[g] for g in G),
        "instructores": {i: {
            "categoria": p["categoria"][i], "ingresos_nuevos": 0,
            "ingreso_acumulado_anterior": p['ingreso_acumulado'][i],
            "ingreso_acumulado": ev['A'][i],
            "dias_nuevos_totales": 0,
            "dias_trabajo_heredado_en_quincena": sorted(
                d for d in p["prev_work"][i] if d <= HORIZONTE
            ), "asignaciones": [],
            **dias_libres[i],
            "descansos_quincena": dias_libres[i]["dias_sin_trabajo_quincena"],
        } for i in I},
        **_reporte_equidad_acumulada(p, ev),
        "pendientes_detalle": [
            {"id": g, "alumnos": n[g], "inicio": p["inicio"][g],
             "ruta": list(p["rutas"][g])} for g in G
        ],
        "parametros": {
            "fuente": par["fuente"], "rho": par["rho"],
            "gamma": par["gamma"], "alpha": par["alpha"], "beta": par["beta"],
            "eta": par["eta"], "kappa": par["kappa"],
            "mu": par["mu"], "meta_mentoria": par["meta_mentoria"],
            "lambda_dias": par["lambda_dias"], "lambda_ingresos": par["lambda_ingresos"],
            "L": par["L"], "piso_tipo": par["piso_tipo"], "fuente_piso": par["fuente_piso"],
        },
        "advertencias": list(par["advertencias"]),
    }
    guardar_json(salida_reporte, resultado)
    guardar_json(salida_siguiente, generar_entrada_siguiente(p, {}))
    print("\nRESUMEN DE COBERTURA")
    print(f"Reservas cubiertas: 0 / {len(G)}")
    for g in G:
        print(f"  SIN CUBRIR {g}: {n[g]} alumnos, día {p['inicio'][g]}")
    _imprimir_dias_libres(resultado["instructores"])
    _imprimir_acumulados(p, ev)
    _imprimir_mentoria_individual(ev)
    print(f"Entrada próxima quincena: {salida_siguiente}\nReporte: {salida_reporte}")
    return resultado


def resolver(
    datos: dict,
    guardar_lp: str | None = None,
    log: bool = False,
    salida_siguiente: str = "entrada_siguiente_quincena.json",
    salida_reporte: str | None = None,
    opciones: Opciones | None = None,
    parametros: dict | None = None,
    asumir_historial_libre: bool = False,
) -> dict:
    inicio_corrida = datetime.now(timezone.utc)
    timestamp_corrida = inicio_corrida.isoformat(timespec="microseconds")
    if salida_reporte is None:
        salida_reporte = _nombre_reporte(inicio_corrida)
    opc = opciones or Opciones()
    if opc.modo not in ("etapas", "unico"):
        raise ErrorDeDatos("modo debe ser 'etapas' o 'unico'.")
    for nombre, valor in (("tiempo_total", opc.tiempo_total), ("tiempo_limite", opc.tiempo_limite)):
        if valor is None and nombre == "tiempo_limite":
            continue
        if _finito(valor) is None or valor <= 0:
            raise ErrorDeDatos(f"{nombre} debe ser un número finito mayor que cero.")
    print(f"Presupuesto de optimización: {opc.tiempo_total:g} s en total "
          f"({opc.tiempo_total / 60:g} minutos).", flush=True)
    p = preparar(datos, parametros, asumir_historial_libre)
    I, G = p["I"], p["G"]

    # Los casos sin instructores o sin reservas no requieren crear un MILP.
    if not I or not G:
        return _resultado_sin_milp(
            p, "sin_instructores" if not I else "sin_reservas",
            salida_siguiente, salida_reporte, timestamp_corrida,
        )

    try:
        from docplex.mp.model import Model
    except ImportError as exc:
        raise RuntimeError(
            "Falta DOcplex o CPLEX. Instalá ambas bibliotecas con: "
            "python -m pip install docplex cplex"
        ) from exc

    _imprimir_parametros(p)
    mod = construir_modelo(p, Model)
    mdl = mod["mdl"]

    if guardar_lp:
        # El archivo LP lleva el objetivo Z de 10.8. En modo etapas, cada etapa lo
        # reemplaza luego (primero la cobertura, después Q), pero las restricciones son las mismas.
        mdl.maximize(_objetivo_z(p, mod))
        mdl.export_as_lp(path=guardar_lp)
        print(f"Modelo LP exportado: {guardar_lp}")
    print(
        f"Instructores: {len(I)} | Reservas: {len(G)} | "
        f"Sesiones potenciales: {len(p['H'])} | "
        f"Variables: {mdl.number_of_variables} | "
        f"Restricciones: {mdl.number_of_constraints} | Modo: {opc.modo} | "
        f"Hilos configurados: {opc.hilos}"
    )

    print(
        f"Pares instructor-reserva factibles: {len(mod['pares_validos'])} "
        f"de {len(I) * len(G)} | "
        f"Pares instructor-sesión factibles: {len(mod['pares_sesion_validos'])} "
        f"de {len(I) * len(p['H'])}"
    )

    if opc.modo == "etapas":
        res = resolver_en_etapas(p, mod, opc, log)
    else:
        res = resolver_modelo_unico(p, mod, opc, log)

    if res["plan"] is None:
        estado = " | ".join(e["estado"] for e in res["etapas"])
        print("No se encontró solución. Verificá el estado y los datos del solver.")
        print("Estado:", estado)
        return {"estado": estado, "optimo": False, "confiable": False}

    comprobacion = verificar_resultado(p, res, opc)
    ver, ev = comprobacion["ver"], comprobacion["ev"]
    asignaciones = res["plan"]["asignaciones"]
    resultado = {
        "timestamp_corrida": timestamp_corrida,
        **_fecha_reporte(timestamp_corrida),
        **_construir_reporte(p, res, ver, ev, opc),
    }

    # Un plan que no pasa la verificación no debe propagar compromisos a la
    # quincena siguiente: se informa el problema y no se escribe ese archivo.
    siguiente_entrada = None
    if ver["ok"]:
        siguiente_entrada = generar_entrada_siguiente(p, asignaciones)
        guardar_json(salida_siguiente, siguiente_entrada)
    guardar_json(salida_reporte, resultado)

    _imprimir_reporte(p, res, ver, ev, resultado, siguiente_entrada,
                      salida_siguiente, salida_reporte, opc)
    return resultado


def _crear_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--datos", type=Path, help="Reservas e instructores (JSON)")
    parser.add_argument("--salida-siguiente", default=None,
                        help="Ruta opcional de la plantilla de la siguiente quincena")
    parser.add_argument("--asumir-historial-libre", action="store_true",
                        help="Asumir libres los seis días anteriores si falta historial; registra el supuesto")
    parser.add_argument("--validar", action="store_true",
                        help="Validar el JSON sin necesidad de CPLEX")
    parser.add_argument("--salida-reporte",
                        help="Ruta del reporte JSON (por defecto, Plan_Buceo_AAAA-MM-DD_HH-MM-SS.json, hora de Salta)")
    parser.add_argument("--ejemplo-progresiones", action="store_true")
    parser.add_argument("--ejemplo-anexo-a", action="store_true",
                        help="Usar la instancia del Anexo A del modelo (prueba 14)")
    parser.add_argument("--guardar-lp",
                        help="Exportar el modelo en formato LP (con el objetivo Z de 10.8) y resolver")
    parser.add_argument("--log", action="store_true", help="Mostrar log CPLEX")
    parser.add_argument("--parametros", type=Path,
                        help="JSON con el bloque 'parametros'; reemplaza al del archivo de datos")
    parser.add_argument("--modo", choices=("etapas", "unico"), default="etapas",
                        help="etapas: cobertura y calidad, sin desempate (recomendado); "
                             "unico: un solo problema Z = 2*suma(a) + Q/B")
    parser.add_argument("--brecha", type=float, default=BRECHA_RELATIVA,
                        help="Brecha relativa de optimalidad (mip.tolerances.mipgap)")
    parser.add_argument("--brecha-abs", type=float, default=BRECHA_ABSOLUTA,
                        help="Brecha absoluta en la etapa 2, en unidades de dinero")
    parser.add_argument("--tiempo-limite", type=float, default=None,
                        help="Límite adicional en segundos por etapa; siempre rige el presupuesto total")
    parser.add_argument("--tiempo-total", type=float, default=1800.0,
                        help="Segundos para ambas etapas juntas (por defecto: 1800 = 30 minutos)")
    parser.add_argument("--hilos", type=int, default=Opciones().hilos,
                        help="Cantidad de hilos de CPLEX (por defecto: %(default)s)")
    parser.add_argument("--semilla", type=int, default=1)
    parser.add_argument("--sin-desempate", action="store_true",
                        help="Compatibilidad: el desempate ya está eliminado")
    return parser


def _ejecutar(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    if args.datos:
        datos = json.loads(args.datos.read_text(encoding="utf-8-sig"))
    else:
        print("No hay datos de entrada.")
        return 1
    parametros = (json.loads(args.parametros.read_text(encoding="utf-8-sig"))
                  if args.parametros else None)

    if args.validar:
        p = preparar(datos, parametros, args.asumir_historial_libre)
        print(f"JSON válido: {len(p['I'])} instructores, {len(p['G'])} reservas, "
              f"{len(p['H'])} sesiones potenciales.")
        for i in p["I"]:
            print(f"  {i}: trabajo previo={sorted(p['prev_work'][i])}, "
                  f"descanso obligatorio={sorted(p['prev_rest'][i])}, "
                  f"otras indisponibilidades={sorted(p['prev_block'][i])}")
        _imprimir_parametros(p)
        return 0

    # Por defecto, guardar al lado del JSON de entrada con un nombre nuevo.
    # Así se evita sobrescribir la entrada cuando se planifican períodos sucesivos.
    if args.salida_siguiente is not None:
        salida_siguiente = Path(args.salida_siguiente)
    elif args.datos:
        salida_siguiente = args.datos.with_name(f"{args.datos.stem}_siguiente.json")
    else:
        salida_siguiente = Path("entrada_siguiente_quincena.json")

    if args.datos and salida_siguiente.resolve() == args.datos.resolve():
        parser.error("La salida siguiente no puede sobrescribir el JSON de entrada.")
    if args.salida_reporte is not None:
        salida_reporte = Path(args.salida_reporte)
        if args.datos and salida_reporte.resolve() == args.datos.resolve():
            parser.error("El reporte no puede sobrescribir el JSON de entrada.")
        if salida_reporte.resolve() == salida_siguiente.resolve():
            parser.error("El reporte y la entrada siguiente deben tener rutas diferentes.")

    opciones = Opciones(
        modo=args.modo, brecha=args.brecha, brecha_abs=args.brecha_abs,
        tiempo_limite=args.tiempo_limite, tiempo_total=args.tiempo_total, hilos=args.hilos, semilla=args.semilla,
        desempate=False,
    )
    resultado = resolver(
        datos, guardar_lp=args.guardar_lp,
        log=args.log, salida_siguiente=str(salida_siguiente),
        salida_reporte=args.salida_reporte, opciones=opciones, parametros=parametros,
        asumir_historial_libre=args.asumir_historial_libre,
    )
    return 0 if resultado.get("confiable", False) else 2


def main(argv: list[str] | None = None) -> int:
    """Salida: 0 verificado y tolerancia alcanzada; 2 sin acreditar calidad; 1 error."""
    parser = _crear_parser()
    args = parser.parse_args(argv)
    try:
        return _ejecutar(args, parser)
    except (ErrorDeDatos, json.JSONDecodeError, OSError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        # Errores propios de DOcplex/CPLEX (licencia, tamaño del modelo): mensaje claro.
        # Cualquier otro error es un defecto del programa y conserva su traceback.
        if type(exc).__module__.split(".")[0] not in ("docplex", "cplex"):
            raise
        print(f"ERROR del solver ({type(exc).__name__}): {exc}", file=sys.stderr)
        if any(palabra in str(exc).lower() for palabra in ("limit", "community", "1016")):
            print("Pista: la edición Community de CPLEX admite como máximo 1.000 variables y "
                  "1.000 restricciones. Para instancias más grandes hace falta una licencia "
                  "completa o académica.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
