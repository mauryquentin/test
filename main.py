"""
Ma première API - Gestion de tâches
====================================

Petite API de démonstration : elle permet de créer, lire, modifier
et supprimer des tâches (un "to-do" minimaliste).

Lancer le serveur :
    uvicorn main:app --reload

Puis ouurir dans le navigateur :
    http://127.0.0.1:8000          -> message de bienvenue
    http://127.0.0.1:8000/docs     -> interface de test interactive
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# L'application FastAPI
app = FastAPI(
    title="Ma première API",
    description="Une petite API pour gérer des tèches. Créée pour apprendre !",
    version="1.0.0",
)


# --- Modèle de données -------------------------------------------------

class Tache(BaseModel):
    """Une tâche = un titre + une description + un état (faite ou pas)."""
    titre: str
    description: str = ""
    faite: bool = False


# --- Stockage en mémoire (les données disparaissent à l'arrêt du serveur) ---

taches: dict[int, Tache] = {}
compteur = 0


def prochaine_id() -> int:
    global compteur
    compteur += 1
    return compteur


# --- Routes ------------------------------------------------------------

@app.get("/")
def bienvenue():
    """Un petit message pour vérifier que l'API répond."""
    return {"message": "Bonjour ! L'API fonctionne. Ouvrez /docs pour la tester."}


@app.get("/taches")
def lister_taches():
    """Liste toutes les tâches."""
    return {"taches": [t.model_dump() | {"id": i} for i, t in taches.items()]}


@app.get("/taches/{tache_id}")
def lire_tache(tache_id: int):
    """Retourne une tèche précise."""
    if tache_id not in taches:
        raise HTTPException(status_code=404, detail="Tâche introuvable")
    return taches[tache_id].model_dump() | {"id": tache_id}


@app.post("/taches", status_code=201)
def creer_tache(tache: Tache):
    """Crée une nouvelle tèche."""
    tache_id = prochaine_id()
    taches[tache_id] = tache
    return tache.model_dump() | {"id": tache_id}


@app.put("/taches/{tache_id}")
def modifier_tache(tache_id: int, tache: Tache):
    """Modifie une tâche existante."""
    if tache_id not in taches:
        raise HTTPException(status_code=404, detail="Tâche introuvable")
    taches[tache_id] = tache
    return tache.model_dump() | {"id": tache_id}


@app.delete("/taches/{tache_id}")
def supprimer_tache(tache_id: int):
    """Supprime une tèche."""
    if tache_id not in taches:
        raise HTTPException(status_code=404, detail="Tâche introuvable")
    supprimee = taches.pop(tache_id)
    return {"supprimee": supprimee.model_dump() | {"id": tache_id}}
