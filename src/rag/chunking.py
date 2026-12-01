"""Etapa 4 · Preparación y segmentación de documentos (chunking).

Pasos, de lo general a lo particular:
1. Limpiar el texto.
2. Cortar por secciones (## Título).
3. Si una sección es más larga que `tamano`, cortarla en ventanas con solapamiento.
4. Anteponer "Título del documento > Sección" a cada fragmento.

Prueba: pytest tests/test_etapa4_segmentacion.py
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class Fragmento:
    id: str
    texto: str
    metadata: dict = field(default_factory=dict)


def limpiar_texto(texto: str) -> str:
    texto = texto.replace("\r\n", "\n").replace("\t", " ")
    texto = re.sub(r"[ ]+", " ", texto)       # espacios repetidos
    texto = re.sub(r" *\n *", "\n", texto)    # espacios al borde de línea
    texto = re.sub(r"\n{3,}", "\n\n", texto)  # más de una línea en blanco
    return texto.strip()


def dividir_por_secciones(texto: str) -> list[tuple[str, str]]:
    """Devuelve [(titulo_seccion, contenido)], cortando en encabezados ## o ###."""
    secciones, titulo, lineas = [], "", []
    for linea in texto.splitlines():
        encabezado = re.match(r"^#{2,3}\s+(.*)", linea)
        if encabezado:
            if "\n".join(lineas).strip():
                secciones.append((titulo, "\n".join(lineas).strip()))
            titulo, lineas = encabezado.group(1).strip(), []
        elif not re.match(r"^#\s+", linea):  # el título principal (#) no es contenido
            lineas.append(linea)
    if "\n".join(lineas).strip():
        secciones.append((titulo, "\n".join(lineas).strip()))
    return secciones


def dividir_por_caracteres(texto: str, tamano: int, solapamiento: int) -> list[str]:
    """Ventanas de `tamano` caracteres que se solapan `solapamiento` caracteres."""
    if tamano <= 0:
        raise ValueError("tamano debe ser positivo")
    if not 0 <= solapamiento < tamano:
        raise ValueError("el solapamiento debe ser >= 0 y menor que el tamaño")
    texto = texto.strip()
    if len(texto) <= tamano:
        return [texto] if texto else []
    trozos, inicio = [], 0
    while inicio < len(texto):
        fin = min(inicio + tamano, len(texto))
        if fin < len(texto):
            corte = texto.rfind(" ", inicio + tamano // 2, fin)  # no partir palabras
            if corte != -1:
                fin = corte
        trozos.append(texto[inicio:fin].strip())
        if fin >= len(texto):
            break
        siguiente = fin - solapamiento
        espacio = texto.find(" ", siguiente, fin)  # empezar en inicio de palabra
        inicio = espacio + 1 if espacio != -1 else siguiente
    return [t for t in trozos if t]


def fragmentar_documento(documento, tamano: int = 600, solapamiento: int = 100) -> list[Fragmento]:
    titulo_doc = documento.metadata.get("titulo", documento.fuente)
    fragmentos = []
    for n_sec, (seccion, contenido) in enumerate(dividir_por_secciones(limpiar_texto(documento.texto))):
        encabezado = f"{titulo_doc} > {seccion}" if seccion else titulo_doc
        espacio_util = max(tamano - len(encabezado) - 1, tamano // 2)
        for n_trozo, trozo in enumerate(
            dividir_por_caracteres(contenido, espacio_util, min(solapamiento, espacio_util - 1))
        ):
            metadata = dict(documento.metadata)
            metadata.update({"seccion": seccion or "(inicio)", "orden": len(fragmentos)})
            fragmentos.append(
                Fragmento(
                    id=f"{documento.fuente}#{n_sec}-{n_trozo}",
                    texto=f"{encabezado}\n{trozo}",
                    metadata=metadata,
                )
            )
    return fragmentos


def fragmentar_documentos(documentos, tamano: int = 600, solapamiento: int = 100) -> list[Fragmento]:
    return [f for d in documentos for f in fragmentar_documento(d, tamano, solapamiento)]