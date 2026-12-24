# Ma première API 🚀

Une petite API de gestion de tèches (to-do), créée avec **Python** et **FastAPI**.
Ce projet est pensé pour les débutants : 3 fichiers seulement, tout est commenté en français.

## Contenu du projet

| Fichier | Rôle |
|---|---|
| `main.py` | Tout le code de l'API (lire, créer, modifier, supprimer des tâches) |
| `requirements.txt` | La liste des bibliothéques Python à installer |
| `README.md` | Ce fichier |

## Comment lancer l'API (pas à pas)

Tu dois juste avoir **Python installé** (version 3.10 ou plus récente).
Pour vérifier, ouvre un terminal et tape :

```bash
python --version
```

### 1. Ouvrir le dossier du projet

Dans le terminal, va dans le dossier décompressé du projet :

```bash
cd mon-api
```

### 2. Installer les bibliothéques (une seule fois)

```bash
pip install -r requirements.txt
```

### 3. Lancer le serveur

```bash
uvicorn main:app --reload
```

Le terminal doit afficher quelque chose comme :
`Uvicorn running on http://127.0.0.1:8000`

### 4. Tester l'API dans le navigateur

- **http://127.0.0.1:8000** : message de bienvenue
- **http://127.0.0.1:8000/docs** : interface de test interactive ✨

Sur la page `/docs`, tu peux cliquer sur chaque route puis sur **"Try it out"**
pour envoyer de vraies requêtes sans rien programmer : créer une tèche, la lister,
la modifier, la supprimer.

## Ce que l'API sait faire

| Action | Route |
|---|---|
| Message de bienvenue | `GET /` |
| Lister les tâches | `GET /taches` |
| Voir une tèche | `GET /taches/{id}` |
| Créer une tâche | `POST /taches` |
| Modifier une tèche | `PUT /taches/{id}` |
| Supprimer une tâche | `DELETE /taches/{id}` |

## Á savoir

- Les tâches sont stockées **en mémoire** : elles disparaissent quand le serveur
  s'arrête. C'est normal pour un projet d'apprentissage.
- Pour arrêter le serveur : `Ctrl + C` dans le terminal.

## Pour aller plus loin (quand tu seras prêt)

- Ajouter une vraie base de données (SQLite par exemple)
- Ajouter des tests automatisés
- Déployer l'API sur internet pour la partager
