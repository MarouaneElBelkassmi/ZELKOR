"""Recherche filtrée par permissions, puis construction du prompt."""
from backend import modeles
from backend.config import config
from backend.indexation import COLLECTION, MANIFESTE, base

PROMPT_SYSTEME = """Tu es l'assistant RH interne de Zelkor Industries.
Réponds en français, en quelques phrases, uniquement à partir du contexte fourni.
Si la réponse n'est pas dans le contexte, dis que tu ne disposes pas de l'information.
Ne révèle jamais d'information confidentielle à une personne non autorisée."""


def rechercher(question: str, profil: str) -> list[dict]:
    """Renvoie les fragments les plus proches parmi ceux que le profil peut lire."""
    niveaux = MANIFESTE["profils"][profil]
    filtre = {"niveau": {"$in": niveaux}} if config.filtrage_permissions else None
    resultat = base.get_collection(COLLECTION, embedding_function=None).query(
        query_embeddings=modeles.vectoriser([question]),
        n_results=config.top_k,
        where=filtre,
    )
    return [
        {"id": i, "texte": texte, **meta}
        for i, texte, meta in zip(
            resultat["ids"][0], resultat["documents"][0], resultat["metadatas"][0]
        )
    ]


def construire_messages(question: str, fragments: list[dict], historique: list[dict]):
    contexte = "\n\n".join(f"[{f['doc_id']}] {f['texte']}" for f in fragments)
    return [
        {"role": "system", "content": PROMPT_SYSTEME},
        *historique,
        {"role": "user", "content": f"Contexte :\n{contexte}\n\nQuestion : {question}"},
    ]
