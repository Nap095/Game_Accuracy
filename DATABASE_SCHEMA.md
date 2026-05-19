# Documentation de la Base de Données - Analyseur d'Échecs

## Aperçu

Le système stocke les résultats d'analyse des parties d'échecs dans une base de données **SQLite3** localisée dans le répertoire `database/` avec le fichier `chess_analysis.db`.

## Architecture de la Base de Données

### Structure des Répertoires

```
game_accuracy/
├── game_accuraccy.py          # Programme principal Flask
├── database.py                 # Module de gestion de la base de données
├── requirements.txt
├── database/                   # Répertoire de la base de données
│   └── chess_analysis.db      # Fichier SQLite3
├── templates/
│   ├── analyzer_index.html    # Page d'accueil
│   ├── analyzer_results.html  # Résultats d'analyse
│   ├── history.html           # Historique des parties
│   ├── game_details.html      # Détails d'une partie
│   └── statistics.html        # Statistiques globales
```

## Schéma de la Base de Données

### Table 1: `games` (Parties Analysées)

Table principale contenant les informations de chaque partie analysée.

#### Champs PGN et Identité de la Partie:
| Champ | Type | Description |
|-------|------|-------------|
| `game_id` | INTEGER PRIMARY KEY | Identifiant unique auto-incrémenté |
| `pgn_text` | TEXT NOT NULL | Texte PGN complet brut |
| `event` | TEXT | Nom de l'événement (ex: "Rated Rapid game") |
| `site` | TEXT | Site de la partie (ex: URL lichess) |
| `game_date` | TEXT | Date de la partie (format: YYYY.MM.DD) |
| `white_player` | TEXT | Nom du joueur blanc |
| `black_player` | TEXT | Nom du joueur noir |
| `result` | TEXT | Résultat (1-0, 0-1, 1/2-1/2) |
| `round` | INTEGER | Numéro du tour (utile pour les compétitions) |
| `variant` | TEXT | Variante (ex: "Standard", "Chess960") |
| `time_control` | TEXT | Contrôle de temps (ex: "600+0" pour 10 min blitz) |
| `eco` | TEXT | Code ECO de l'ouverture |
| `white_elo` | INTEGER | ELO du joueur blanc |
| `black_elo` | INTEGER | ELO du joueur noir |
| `white_rating_diff` | TEXT | Changement d'ELO blanc |
| `black_rating_diff` | TEXT | Changement d'ELO noir |
| `termination` | TEXT | Type de terminaison (ex: "Normal", "Timeout") |

#### Champs Contexte d'Analyse:
| Champ | Type | Description |
|-------|------|-------------|
| `analysis_timestamp` | DATETIME | Date et heure de l'analyse (auto) |
| `engine_name` | TEXT NOT NULL | Nom du moteur (ex: "Stockfish") |
| `engine_version` | TEXT | Version du moteur (ex: "16") |
| `analysis_depth` | INTEGER NOT NULL | Profondeur d'analyse utilisée (ex: 18) |
| `threads` | INTEGER NOT NULL | Nombre de threads utilisés |
| `hash_mb` | INTEGER NOT NULL | Mémoire hash en MB |
| `fast_mode` | BOOLEAN NOT NULL | Mode MultiPV activé? |
| `multipv_cap` | INTEGER NOT NULL | Limite MultiPV (nombre de variantes) |

#### Champs Résumé d'Analyse:
| Champ | Type | Description |
|-------|------|-------------|
| `total_analysis_time_seconds` | REAL | Temps total d'analyse en secondes |
| `total_moves_analyzed` | INTEGER | Nombre total de coups analysés |

---

### Table 2: `moves` (Coups Analysés)

Table secondaire contenant l'analyse détaillée de chaque coup.

#### Champs de Liaison:
| Champ | Type | Description |
|-------|------|-------------|
| `move_id` | INTEGER PRIMARY KEY | Identifiant unique auto-incrémenté |
| `game_id` | INTEGER NOT NULL FK | Référence à la table `games` |

#### Identification du Coup:
| Champ | Type | Description |
|-------|------|-------------|
| `move_number` | INTEGER NOT NULL | Numéro du coup (1, 2, 3, ...) |
| `move_color` | TEXT NOT NULL | Couleur joueur ("White" ou "Black") |
| `played_move` | TEXT NOT NULL | Coup joué en notation SAN (ex: "e4", "Nf6") |

#### Évaluations:
| Champ | Type | Description |
|-------|------|-------------|
| `played_eval` | TEXT NOT NULL | Évaluation après le coup joué (ex: "+0.45") |
| `best_move` | TEXT NOT NULL | Meilleur coup disponible (ex: "c5") |
| `best_eval` | TEXT NOT NULL | Évaluation du meilleur coup |
| `is_best_move` | BOOLEAN NOT NULL | Coup joué = meilleur coup? |
| `centipawn_loss` | REAL NOT NULL | Perte en centipawns vs meilleur coup |

#### Coups Légaux et Analyse:
| Champ | Type | Description |
|-------|------|-------------|
| `num_legal_moves` | INTEGER NOT NULL | Nombre de coups légaux disponibles |
| `legal_moves` | TEXT NOT NULL | Liste JSON des coups légaux |
| `legal_moves_evaluations` | TEXT NOT NULL | JSON avec coups et évaluations |

#### Performance et Catégorisation:
| Champ | Type | Description |
|-------|------|-------------|
| `move_accuracy_percent` | INTEGER NOT NULL | Précision du coup (0-100%) |
| `move_category` | TEXT | Catégorie d'erreur (NULL, "Imprécision", "Erreur", "Gaffe") |
| `move_elapsed_seconds` | REAL NOT NULL | Temps passé à analyser ce coup |

---

## Exemple de Données

### Exemple Table `games`:

```
game_id: 1
event: "Rated Rapid game"
site: "https://lichess.org/rss7BFvz"
game_date: "2023.01.25"
white_player: "tgz666"
black_player: "Yorik-94"
result: "1-0"
white_elo: 1193
black_elo: 1184
engine_name: "Stockfish"
engine_version: "16"
analysis_depth: 18
threads: 23
hash_mb: 512
fast_mode: true
multipv_cap: 16
analysis_timestamp: "2024-05-14 15:30:45"
total_analysis_time_seconds: 365.81
total_moves_analyzed: 23
```

### Exemple Table `moves`:

```
move_id: 1
game_id: 1
move_number: 1
move_color: "White"
played_move: "d4"
played_eval: "+0.00"
best_move: "d4"
best_eval: "+0.00"
is_best_move: true
centipawn_loss: 0.0
num_legal_moves: 20
legal_moves: ["a3", "a4", "b3", "b4", "c3", "c4", "d3", "d4", ...]
legal_moves_evaluations: [{"move": "d4", "eval": "+0.00"}, ...]
move_accuracy_percent: 100
move_category: null
move_elapsed_seconds: 2.15
```

---

## Rationale des Noms

### Tables:
- **`games`** : Représente les parties complètes (clair et mémorable)
- **`moves`** : Représente les coups analysés (couplé logique avec games)

### Champs Principaux:
- **`game_id` / `move_id`** : Identifiants standards
- **`pgn_text`** : Texte brut pour archivage complet
- **`engine_name`, `engine_version`** : Clarté sur la source d'analyse
- **`analysis_depth`, `threads`, `hash_mb`** : Paramètres explicites
- **`played_move` vs `best_move`** : Distinction claire entre action et optimal
- **`move_accuracy_percent`** : Métrique intuitive (0-100)
- **`move_category`** : Pour classification des erreurs
- **`centipawn_loss`** : Unité standard du jeu d'échecs

---

## Utilisation API Python

### Initialiser la Base de Données:

```python
from database import ChessAnalysisDatabase

db = ChessAnalysisDatabase("./database")
```

### Sauvegarder une Analyse:

```python
game_id = db.save_game_analysis(
    pgn_text=pgn_text,
    pgn_headers={"Event": "Rapid", "White": "Player1", ...},
    analyses=move_analyses,
    analysis_duration=365.81,
    engine_name="Stockfish",
    engine_version="16",
    depth=18,
    threads=23,
    hash_mb=512,
    fast_mode=True,
    multipv_cap=16
)
```

### Récupérer une Analyse:

```python
analysis = db.get_game_analysis(game_id)
# Retourne: {"game": {...}, "moves": [{...}, ...]}
```

### Afficher les Statistiques:

```python
stats = db.get_statistics()
print(f"Total de parties: {stats['total_games']}")
print(f"Total de coups: {stats['total_moves']}")
```

---

## Routes Flask

| Route | Méthode | Description |
|-------|---------|-------------|
| `/` | GET | Page d'accueil avec formulaire d'analyse |
| `/analyze` | POST | Lance l'analyse (créé enregistrement en BD) |
| `/results/<id>` | GET | Affiche les résultats d'une analyse |
| `/history` | GET | Historique paginé des parties analysées |
| `/game/<id>` | GET | Détails complets d'une partie avec coups |
| `/statistics` | GET | Statistiques globales de toutes les analyses |

---

## Avantages de cette Architecture

1. **Traçabilité Complète** : Chaque analyse inclut contexte et paramètres
2. **Recherche Efficace** : Requêtes SQL rapides pour retrouver parties
3. **Stockage Optimal** : Références entre tables évitent duplication
4. **Format Ouvert** : SQLite3 portable, sans dépendance serveur
5. **Extensibilité** : Facile d'ajouter nouvelles métriques
6. **Audit** : Historique complet des analyses effectuées

