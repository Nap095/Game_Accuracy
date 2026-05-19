# 🎯 Analyseur de Parties d'Échecs avec Stockfish

## Vue d'ensemble

Application web **Flask** pour analyser les parties d'échecs avec le moteur **Stockfish**. Les résultats sont automatiquement sauvegardés dans une base de données **SQLite3** pour permettre :

- ✅ Historique complet des analyses
- ✅ Consultation détaillée des coups avec **graphique d'évaluation** (Chart.js)
- ✅ Estimation du **temps restant** pendant l'analyse (ETA dès 5 % des coups)
- ✅ Statistiques globales
- ✅ Recherche par joueur, événement, moteur, etc.
- ✅ Export en JSON

---

## 📁 Structure du Projet

```
game_accuracy/
├── game_accuraccy.py           # Application Flask (point d'entrée)
├── database.py                  # Module de gestion SQLite3
├── test_database.py             # Tests unitaires
├── requirements.txt             # Dépendances Python
├── DATABASE_SCHEMA.md           # Documentation schéma BD
├── README.md                    # Ce fichier
├── database/                    # Répertoire de la base de données
│   └── chess_analysis.db       # Fichier SQLite3 (créé automatiquement)
└── templates/                   # Templates HTML
    ├── analyzer_index.html      # 🏠 Page d'accueil
    ├── analyzer_results.html    # 📊 Résultats d'analyse
    ├── history.html             # 📋 Historique des parties
    ├── game_details.html        # 📝 Détails d'une partie
    └── statistics.html          # 📈 Statistiques globales
```

---

## 🚀 Installation et Configuration

### 1. Prérequis

- **Python** 3.8+
- **Stockfish** moteur d'échecs (télécharger depuis https://stockfishchess.org/)

### 2. Installation des dépendances

```bash
pip install -r requirements.txt
```

Contenu typique de `requirements.txt` :
```
Flask>=2.0
python-chess>=1.999
isort>=5.13
```

### 3. Configuration du moteur Stockfish

Téléchargez Stockfish depuis https://stockfishchess.org/download/ et configurez le chemin dans l'interface web ou via le paramètre `--engine`.

---

## 🎮 Utilisation

### Démarrer l'Application Web

```bash
python game_accuraccy.py
```

L'application démarre sur `http://localhost:6537`

### Navigation Web

| Page | URL | Description |
|------|-----|-------------|
| **Accueil** | http://localhost:6537/ | Formulaire pour lancer une analyse |
| **Historique** | http://localhost:6537/history | Liste des parties analysées |
| **Détails Partie** | http://localhost:6537/game/1 | Analyse complète d'une partie |
| **Statistiques** | http://localhost:6537/statistics | Statistiques globales |

---

## 📝 Format PGN Attendu

L'application accepte un **PGN complet** avec en-têtes et coups :

```pgn
[Event "Rated Rapid game"]
[Site "https://lichess.org/rss7BFvz"]
[Date "2023.01.25"]
[White "tgz666"]
[Black "Yorik-94"]
[Result "1-0"]
[UTCDate "2023.01.25"]
[UTCTime "17:10:53"]
[WhiteElo "1193"]
[BlackElo "1184"]
[WhiteRatingDiff "+10"]
[BlackRatingDiff "-5"]
[Variant "Standard"]
[TimeControl "600+0"]
[ECO "D10"]
[Termination "Normal"]

1. d4 d5 2. c4 c6 3. Nc3 Nf6 4. Qc2 e6 5. e4 Bb4 6. e5 Ne4 7. a3 Bxc3+ 8. bxc3 O-O 9. cxd5 cxd5 10. Bd3 Nc6 11. Bxe4 dxe4 12. Qxe4 b6 13. Nf3 Bb7 14. Ng5 g6 15. Qh4 h5 16. g4 Ne7 17. gxh5 Nf5 18. Qg4 Bxh1 19. hxg6 Nh6 20. Qh5 Kg7 21. Nxe6+ fxe6 22. Qxh6+ Kg8 23. Qh7# 1-0
```

### En-têtes Reconnus

- `Event` : Nom de l'événement
- `Site` : Lieu ou lien de la partie
- `Date` : Date (format YYYY.MM.DD)
- `White` : Nom du joueur blanc
- `Black` : Nom du joueur noir
- `Result` : Résultat (1-0, 0-1, 1/2-1/2)
- `Round` : Numéro du tour (optionnel)
- `WhiteElo` / `BlackElo` : Classements ELO
- `TimeControl` : Contrôle de temps (ex: 600+0)
- `Variant` : Variante d'échecs
- `ECO` : Code ECO de l'ouverture
- Tous les autres en-têtes PGN standards

---

## ⚙️ Paramètres d'Analyse

| Paramètre | Description | Défaut | Plage |
|-----------|-------------|--------|-------|
| **Profondeur** | Profondeur d'analyse en demi-coups | 18 | 1-50 |
| **Threads** | Nombre de processeurs | Coeurs - 1 | 1-128 |
| **Hash (MB)** | Mémoire cache du moteur | 512 | 16-131072 |
| **Mode MultiPV** | Analyse plusieurs variantes en parallèle | Activé | On/Off |
| **Variantes MultiPV** | Nombre de variantes à analyser | 16 | 1-500 |

### Recommandations

- **Analysis rapide** (< 1 min) : Profondeur 12, MultiPV 16
- **Analysis standard** (5-10 min) : Profondeur 18, MultiPV 16
- **Analysis approfondie** (> 30 min) : Profondeur 22-25, MultiPV 8

---

## 💾 Base de Données SQLite3

### Localisation
```
game_accuracy/database/chess_analysis.db
```

### Tables principales

#### Table `games` : Informations des parties
- **game_id** : Identifiant unique
- **pgn_text** : PGN complet brut
- **Données PGN** : Event, Site, White, Black, Result, Date, ECO, etc.
- **Contexte d'analyse** : engine_name, analysis_depth, threads, hash_mb, etc.
- **Résultats** : total_analysis_time_seconds, total_moves_analyzed

#### Table `moves` : Analyse détaillée des coups
- **move_id** : Identifiant unique
- **game_id** : Référence à la partie
- **Coup** : move_number, move_color, played_move
- **Évaluations** : played_eval, best_move, best_eval, centipawn_loss
- **Coups légaux** : num_legal_moves, legal_moves, legal_moves_evaluations
- **Performance** : move_accuracy_percent, move_category, move_elapsed_seconds

📖 Voir [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) pour la documentation complète.

---

## 🔍 Requêtes SQL Utiles

### Récupérer toutes les parties d'un joueur
```sql
SELECT * FROM games 
WHERE white_player = 'PlayerName' OR black_player = 'PlayerName'
ORDER BY analysis_timestamp DESC;
```

### Analyser les erreurs d'un joueur
```sql
SELECT m.move_number, m.move_color, m.played_move, m.move_accuracy_percent, 
       m.centipawn_loss, m.move_category
FROM moves m
JOIN games g ON m.game_id = g.game_id
WHERE g.white_player = 'PlayerName'
AND m.move_category IS NOT NULL
ORDER BY m.centipawn_loss DESC;
```

### Statistiques par moteur
```sql
SELECT engine_name, COUNT(*) as total_games, 
       AVG(total_analysis_time_seconds) as avg_time
FROM games
GROUP BY engine_name;
```

---

## 📊 Résultats d'Analyse

Pour chaque coup analysé, le système enregistre :

### Informations Basiques
- ✅ Coup joué
- ✅ Meilleur coup disponible
- ✅ Évaluation après le coup
- ✅ Liste des coups légaux

### Métriques de Performance
- ✅ **Centipawn Loss** : Perte d'évaluation vs meilleur coup
- ✅ **Move Accuracy** : Précision du coup (0-100%)
- ✅ **Move Category** : Classification (Normal, Imprécision, Erreur, Gaffe)
- ✅ **Elapsed Time** : Temps passé à analyser ce coup

### Analyse des Variantes
- ✅ Évaluation de tous les coups légaux
- ✅ Tri des variantes par force
- ✅ Contexte de position avant et après

---

## 🔧 API Python (Module database.py)

### Initialisation
```python
from database import ChessAnalysisDatabase

db = ChessAnalysisDatabase("./database")
```

### Sauvegarder une analyse
```python
game_id = db.save_game_analysis(
    pgn_text=pgn,
    pgn_headers=headers,
    analyses=move_list,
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

### Récupérer une analyse
```python
analysis = db.get_game_analysis(game_id)
games = db.get_all_games(limit=20, offset=0)
stats = db.get_statistics()
```

### Exporter en JSON
```python
json_data = db.export_game_as_json(game_id)
```

---

## 🐛 Dépannage

### "Engine not found"
**Cause** : Stockfish n'est pas dans le PATH  
**Solution** : Spécifier le chemin complet dans l'interface ou `--engine`

### "Database locked"
**Cause** : Plusieurs instances accèdent à la BD simultanément  
**Solution** : Utiliser une seule instance Flask à la fois

### "Analysis timeout"
**Cause** : Profondeur d'analyse trop élevée  
**Solution** : Réduire la profondeur ou augmenter le timeout

### Partie non trouvée après sauvegarde
**Cause** : Transaction non commitée  
**Solution** : Attendre la fin de l'analyse (page `/results/<id>` devient `done`)

---

## 📈 Cas d'Usage

### 1. Analyser une partie en ligne
1. Copier le PGN depuis lichess.org
2. Coller dans le formulaire
3. Laisser les paramètres par défaut
4. Cliquer "Démarrer l'analyse"
5. Consultation automatique en base de données

### 2. Analyser mes parties
```
Répétition avec même joueur → Historique → Patterns d'erreurs
```

### 3. Comparaison moteurs
```
Analyser même partie avec Stockfish 15 et 16 → Comparer précisions
```

### 4. Export pour étude
```
/statistics → Exporter en JSON → Analyser avec outils tiers
```

---

## 📄 Licences et Crédits

- **Stockfish** : https://stockfishchess.org/ (GPL 3)
- **python-chess** : https://python-chess.readthedocs.io/ (GPL 3)
- **Flask** : https://flask.palletsprojects.com/ (BSD)
- **SQLite3** : Public Domain

---

## 🤝 Améliorations Futures

- [ ] Interface de recherche avancée
- [ ] Graphiques de performance dans le temps
- [ ] Export PGN commenté
- [ ] Comparaison avec base d'ouvertures
- [ ] Notifications d'erreurs critiques
- [ ] Authentification utilisateurs
- [ ] Mode offline

---

## 📞 Support

Pour les problèmes ou suggestions, consulter la documentation ou vérifier les logs Flask.

**Profitez de votre analyse d'échecs ! ♟️**
