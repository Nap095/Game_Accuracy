# 📋 Guide de Nommage - Base de Données d'Analyse d'Échecs

## Principes de Nommage Adoptés

Ce document explique les choix de nommage pour les tables, champs et métadonnées de la base de données SQLite3.

---

## 🎯 Conventions Générales

### Langue
- **Noms techniques** (tables, colonnes) : **ANGLAIS** (portabilité, standard industrie)
- **Libellés UI** : **FRANÇAIS** (pour utilisateurs francophones)
- **Commentaires** : **FRANÇAIS** (compréhension du code)

### Format
- **Tables** : Singulier (ex: `games` pas `game_collection`)
- **Colonnes** : snake_case (ex: `white_player` pas `whitePlayer`)
- **Booléens** : Verbes à l'infinitif (ex: `fast_mode` pas `is_fast`)
- **IDs** : Suffixe `_id` (ex: `game_id`, `move_id`)

---

## 📊 Noms des Tables

### Table `games`

**Rationale** :
- Pluriel standard pour collections
- Court et mémorable
- Contexte clair (parties d'échecs)

**Alternatives rejetées** :
- ❌ `game_analyses` → Trop long, redondant
- ❌ `chess_games` → Précision inutile (contexte clair)
- ❌ `analysis` → Manque contexte (coups vs parties)

---

### Table `moves`

**Rationale** :
- Plural convention
- Lié naturellement à `games` (coups d'une partie)
- Distinction claire avec `games` (partie vs coup)

**Alternatives rejetées** :
- ❌ `analyzed_moves` → Trop long, contexte implicite
- ❌ `game_moves` → Redondant (foreign key suffit)
- ❌ `ply` → Terme d'échecs trop technique

---

## 🏷️ Noms des Colonnes

### Identifiant

| Nom | Rationale |
|-----|-----------|
| `game_id` | Clé primaire auto-incrémentée, standardPrimaryKey |
| `move_id` | Clé primaire auto-incrémentée, standard PrimaryKey |

### Données PGN - En-têtes Structurés

Chaque en-tête PGN standard obtient sa colonne dédiée :

| Colonne PGN | Type | Description |
|------------|------|-------------|
| `pgn_text` | TEXT | Archive du PGN brut (immutable) |
| `event` | TEXT | `[Event "..."]` - Nom de l'événement |
| `site` | TEXT | `[Site "..."]` - Lieu/URL |
| `game_date` | TEXT | `[Date "..."]` - Format YYYY.MM.DD |
| `white_player` | TEXT | `[White "..."]` |
| `black_player` | TEXT | `[Black "..."]` |
| `result` | TEXT | `[Result "..."]` - 1-0, 0-1, 1/2-1/2 |
| `round` | INTEGER | `[Round "..."]` - Pour compétitions |
| `variant` | TEXT | `[Variant "..."]` - Standard, Chess960, etc. |
| `time_control` | TEXT | `[TimeControl "..."]` - 600+0, 180+2, etc. |
| `eco` | TEXT | `[ECO "..."]` - Code ECO de l'ouverture |
| `white_elo` | INTEGER | `[WhiteElo "..."]` - Classement numérique |
| `black_elo` | INTEGER | `[BlackElo "..."]` |
| `white_rating_diff` | TEXT | `[WhiteRatingDiff "..."]` - "+10", "-5" |
| `black_rating_diff` | TEXT | `[BlackRatingDiff "..."]` |
| `termination` | TEXT | `[Termination "..."]` - Normal, Timeout, etc. |

**Rationale du choix** : Chaque en-tête PGN devient colonne pour :
- ✅ Requêtes SQL optimisées (pas de parsing JSON)
- ✅ Recherches et filtres efficaces
- ✅ Intégrité des données (colonnes typées)
- ✅ Archive complète (pgn_text garde l'original)

### Contexte d'Analyse

| Colonne | Type | Rationale |
|---------|------|-----------|
| `engine_name` | TEXT | Nom du moteur (ex: "Stockfish") |
| `engine_version` | TEXT | Version (ex: "16") - peut être NULL si inconnu |
| `analysis_depth` | INT | Profondeur en demi-coups (depth) |
| `threads` | INT | Nombre de processeurs CPU |
| `hash_mb` | INT | Mémoire hash en mégabytes |
| `fast_mode` | BOOL | Mode MultiPV parallèle? |
| `multipv_cap` | INT | Limite de variantes (cap = maximum) |
| `analysis_timestamp` | DATETIME | Date/heure d'analyse (auto-généré) |

**Rationale** :
- Noms descriptifs sans verbe ("name" pas "is_name")
- Unités explicites ("hash_mb" pas juste "hash")
- Séquence logique (paramètres → résultats)

### Métriques du Coup

| Colonne | Type | Description | Exemple |
|---------|------|-------------|---------|
| `move_number` | INT | Numéro du coup (1, 2, 3...) | 15 |
| `move_color` | TEXT | Couleur joueur | "White" ou "Black" |
| `played_move` | TEXT | Coup joué en SAN | "Nxe5+" |
| `played_eval` | TEXT | Évaluation du coup joué | "+0.45", "-1.23", "#2" |
| `best_move` | TEXT | Meilleur coup disponible | "Nf6" |
| `best_eval` | TEXT | Évaluation du meilleur coup | "+0.67" |
| `is_best_move` | BOOL | Coup joué = meilleur coup? | true/false |
| `centipawn_loss` | REAL | Perte vs meilleur (centipawns) | 22.0 |

**Rationale de centipawn_loss** :
- "cp" → trop cryptique
- "loss_in_cp" → trop long
- "centipawn_loss" → clair et standard
- REAL au lieu de INT → permet 0.5 cp

### Coups Légaux

| Colonne | Type | Format | Exemple |
|---------|------|--------|---------|
| `num_legal_moves` | INT | Nombre entier | 20 |
| `legal_moves` | TEXT | JSON liste | `["e5","c6","d6",...]` |
| `legal_moves_evaluations` | TEXT | JSON détaillé | `[{"move":"e5","eval":"+0.29"},...]` |

**Format JSON** : Choix plutôt que colonnes séparées car :
- ✅ Nombre variable de coups
- ✅ Structure complexe pour évals
- ✅ Facilité d'export/import
- ✅ Performance acceptable

### Données d'Erreur et Timing

| Colonne | Type | Rationale |
|---------|------|-----------|
| `move_accuracy_percent` | INT | 0-100%, facile à comprendre |
| `move_category` | TEXT | "Imprécision", "Erreur", "Gaffe" ou NULL |
| `move_elapsed_seconds` | REAL | Temps réel d'analyse du coup |
| `total_analysis_time_seconds` | REAL | Total pour toute la partie (games table) |

---

## 🎨 Conventions Sémantiques

### Couleurs/Joueurs
- **white_player** / **black_player** : Préféré à "playerWhite/playerBlack" (anglais plus lisible)
- **move_color** : Clair qu'il s'agit de la couleur du coup

### Évaluation
- **eval** : Raccourci accepté (contexte clair : evaluated_position)
- **played_eval** : Évaluation après le coup joué
- **best_eval** : Évaluation du meilleur coup
- **Format string** : "+0.45", "-1.23", "#2", "M#3" (pour compatibilité UI)

### Accuracy / Precision
- **accuracy_percent** : Plutôt que "precision" (Stockfish utilise "accuracy")
- **move_category** : Plutôt que "error_type" ou "blunder" (plus inclusif)

### Temps
- **elapsed_seconds** : "Duration_seconds" serait redondant
- **timestamp** : Pour datetime (standard PostgreSQL/MySQL)

---

## 📐 Rationale Structurelle

### Pas de Duplication

❌ **Mauvais** :
```sql
CREATE TABLE games (
    game_id INTEGER,
    white_player TEXT,
    black_player TEXT,
    white_elo INTEGER,
    black_elo INTEGER,
    ...
    WHITE_PLAYER_REPEATED TEXT  -- Mauvais!
)
```

✅ **Bon** :
```sql
CREATE TABLE games (
    game_id INTEGER,
    white_player TEXT,
    black_player TEXT,
    white_elo INTEGER,
    black_elo INTEGER
)
```

### Historique Complet (Immutabilité)

✅ **Archivage PGN brut** :
```sql
pgn_text TEXT NOT NULL  -- Archive complète originale
```

Permet de :
- Recalculer d'une partie sans perte
- Vérifier l'intégrité
- Rejouer la partie en dehors du programme

### Métadonnées d'Analyse Complètes

Chaque ligne `games` inclut les paramètres complets d'analyse :
- Permet de comprendre comment le résultat a été obtenu
- Facilite la comparaison entre analyses
- Critique pour audit/validation

---

## 🌐 Traduction UI ↔ BD

### Templates HTML utilisent les traductions

| Colonne BD | Libellé UI | Zone |
|-----------|-----------|------|
| `event` | Événement | game_details.html |
| `white_player` | Blanc | history.html |
| `move_accuracy_percent` | Précision | game_details.html |
| `centipawn_loss` | Perte en centipawns | game_details.html |
| `move_category` | Classification | game_details.html |
| `analysis_depth` | Profondeur | Contexte d'analyse |

---

## 📝 Recommandations pour Évolutions Futures

Si vous ajoutez de nouvelles colonnes :

1. **Maintenez le snake_case**
   - ✅ `player_fide_id`, `engine_hash_available`
   - ❌ `playerFideID`, `engine_HashAvailable`

2. **Préférez le suffixe descriptif**
   - ✅ `analysis_cpu_time_ms`, `position_elo_estimate`
   - ❌ `time_cpu`, `elo_pos`

3. **Typeez explicitement**
   - ✅ `TEXT` pour "Normal", `INTEGER` pour 18
   - ❌ `TEXT` pour tout

4. **Documentez les domaines énumérés**
   - ✅ `move_color` ∈ {"White", "Black"}
   - ✅ `move_category` ∈ {NULL, "Imprécision", "Erreur", "Gaffe"}

---

## Résumé

```
Tables:        games, moves (pluriel)
Colonnes:      snake_case, anglais
Données:       Spécifiques, typées, non-dupliquées
PGN:           Archivé brut + décomposé
Paramètres:    Complets et traçables
Sémantique:    Préférez clarté à concision
```

Cette approche garantit une BD maintenable, performante et intelligible. 🎯
