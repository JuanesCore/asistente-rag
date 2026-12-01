"""Etapa 5 · Caso organizacional: asistentes para Andina Logística.

Con un solo índice se publican dos asistentes: uno interno para colaboradores
y uno para clientes que nunca recupera información interna.

Regla de seguridad: el permiso se aplica como filtro DENTRO de la búsqueda,
nunca pidiéndole al modelo que "no diga" algo que ya recibió en el contexto.

Prueba: pytest tests/test_etapa5_caso.py
"""
from __future__ import annotations

from .config import get_config
from .documentos import cargar_documentos
from .embeddings import get_embedder
from .llm import get_llm
from .pipeline import PipelineRAG, RespuestaRAG, indexar_fragmentos
from .vector_store import ChromaVectorStore

AREAS = {
    "rrhh": "Talento Humano",
    "ti": "Tecnología",
    "finanzas": "Finanzas",
    "clientes": "Servicio al cliente",
}

PERFILES = {
    "interno": None,                  # sin restricción
    "clientes": {"area": "clientes"},  # solo información pública
}


def crear_indice(store=None, reindexar: bool = False):
    """Abre la colección persistente; si está vacía (o se pide), la reconstruye."""
    cfg = get_config()
    store = store or ChromaVectorStore(get_embedder(), cfg.chroma_dir, cfg.coleccion)
    if reindexar:
        store.reiniciar()
    if store.contar() == 0:
        documentos = cargar_documentos(cfg.docs_dir)
        indexar_fragmentos(store, documentos, cfg.chunk_size, cfg.chunk_overlap)
    return store


class Asistente:
    def __init__(self, store, llm=None, perfil: str = "interno") -> None:
        if perfil not in PERFILES:
            raise ValueError(f"Perfil desconocido: {perfil!r}. Opciones: {list(PERFILES)}")
        cfg = get_config()
        self.perfil = perfil
        self.pipeline = PipelineRAG(
            store, llm or get_llm(), k=cfg.top_k, umbral=cfg.umbral_similitud
        )

    def responder(self, pregunta: str, area: str | None = None) -> RespuestaRAG:
        filtro = PERFILES[self.perfil]
        if area:
            if filtro and filtro.get("area") != area:
                # Un perfil restringido nunca puede ampliar su alcance.
                filtro = {"area": "__sin_acceso__"}
            else:
                filtro = {"area": area}
        return self.pipeline.responder(pregunta, filtro=filtro)