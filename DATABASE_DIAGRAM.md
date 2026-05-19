# Diagramme du Schéma Base de Données

Voici le diagramme entité-relation (ER) de la base de données :

## Schéma ER

```
┌─────────────────────────────────────────────────────────────────┐
│                      TABLE: games                                │
├─────────────────────────────────────────────────────────────────┤
│ PK: game_id (AUTO_INCREMENT)                                    │
│                                                                  │
│ ── DONNÉES PGN ──                                               │
│ pgn_text (TEXT)              [Archive complète brute]          │
│ event, site, game_date       [En-têtes PGN]                    │
│ white_player, black_player   [Joueurs]                         │
│ white_elo, black_elo         [Classements]                     │
│ result, round, variant       [Métadonnées partie]              │
│ time_control, eco, termination                                  │
│                                                                  │
│ ── CONTEXTE D'ANALYSE ──                                        │
│ engine_name, engine_version  [Moteur utilisé]                  │
│ analysis_depth               [Profondeur d'analyse]             │
│ threads, hash_mb             [Ressources]                       │
│ fast_mode, multipv_cap       [Mode MultiPV]                    │
│                                                                  │
│ ── RÉSUMÉ ANALYSE ──                                            │
│ analysis_timestamp           [Date/heure analyse]               │
│ total_analysis_time_seconds  [Durée totale]                    │
│ total_moves_analyzed         [Coups analysés]                  │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
                            │
                            │ 1:N
                            │ CONTAINS
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                      TABLE: moves                                │
├─────────────────────────────────────────────────────────────────┤
│ PK: move_id (AUTO_INCREMENT)                                    │
│ FK: game_id → games (ON DELETE CASCADE)                         │
│                                                                  │
│ ── IDENTIFICATION DU COUP ──                                    │
│ move_number                  [1, 2, 3, ...]                    │
│ move_color                   [White | Black]                   │
│ played_move                  [e4, Nf6, ...]                    │
│                                                                  │
│ ── ÉVALUATIONS ──                                               │
│ played_eval                  [+0.45, -1.23, #2]                │
│ best_move, best_eval         [Meilleur coup disponible]        │
│ is_best_move                 [true | false]                    │
│ centipawn_loss               [0.0, 22.5, ...]                  │
│                                                                  │
│ ── COUPS LÉGAUX ──                                              │
│ num_legal_moves              [20]                              │
│ legal_moves (JSON)           ["e5","c6","d6",...]             │
│ legal_moves_evaluations (JSON)  [{"move":"e5","eval":"+0.29"}] │
│                                                                  │
│ ── PERFORMANCE ──                                               │
│ move_accuracy_percent        [0-100%]                          │
│ move_category                [Imprécision | Erreur | Gaffe]   │
│ move_elapsed_seconds         [1.5, 2.62, ...]                 │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Relations

```
games : moves = 1 : N (1 partie → plusieurs coups)

CASCADE DELETE : Si on supprime une partie (games)
                 → Ses coups (moves) sont aussi supprimés
```

## Exemple Données

### Exemple Ligne games (ID=1)

```sql
INSERT INTO games VALUES (
  1,                                    -- game_id
  
  -- PGN & données
  '[Event "..."]...',                  -- pgn_text
  'Rated Rapid game',                  -- event
  'https://lichess.org/xyz',           -- site
  '2023.01.25',                        -- game_date
  'tgz666',                            -- white_player
  'Yorik-94',                          -- black_player
  '1-0',                               -- result
  null,                                -- round
  'Standard',                          -- variant
  '600+0',                             -- time_control
  'D10',                               -- eco
  1193,                                -- white_elo
  1184,                                -- black_elo
  '+10',                               -- white_rating_diff
  '-5',                                -- black_rating_diff
  'Normal',                            -- termination
  
  -- Contexte d'analyse
  'Stockfish',                         -- engine_name
  '16',                                -- engine_version
  18,                                  -- analysis_depth
  23,                                  -- threads
  512,                                 -- hash_mb
  1,                                   -- fast_mode (true)
  16,                                  -- multipv_cap
  
  -- Résumé
  '2024-05-14 15:30:45',              -- analysis_timestamp
  365.81,                              -- total_analysis_time_seconds
  23                                   -- total_moves_analyzed
);
```

### Exemple Lignes moves (game_id=1)

```sql
INSERT INTO moves VALUES (
  1,                                   -- move_id
  1,                                   -- game_id → games(1)
  
  -- Coup
  1,                                   -- move_number
  'White',                             -- move_color
  'e4',                                -- played_move
  
  -- Évaluations
  '+0.20',                             -- played_eval
  'e4',                                -- best_move
  '+0.20',                             -- best_eval
  1,                                   -- is_best_move (true)
  0.0,                                 -- centipawn_loss
  
  -- Coups légaux
  20,                                  -- num_legal_moves
  '["a3","a4","b3","b4","c3","c4","d3","d4","e4",...]',  -- legal_moves
  '[{"move":"a3","eval":"-0.08"},{"move":"a4","eval":"-0.05"},..., {"move":"e4","eval":"+0.20"}]',  -- legal_moves_evaluations
  
  -- Performance
  100,                                 -- move_accuracy_percent
  null,                                -- move_category
  1.5                                  -- move_elapsed_seconds
);
```

## Requêtes Typiques

### 1. Historique des parties

```sql
SELECT game_id, event, white_player, black_player, result, analysis_timestamp
FROM games
ORDER BY analysis_timestamp DESC
LIMIT 20;
```

### 2. Coups d'une partie spécifique

```sql
SELECT move_number, move_color, played_move, played_eval, best_move, 
       move_accuracy_percent, centipawn_loss, move_category
FROM moves
WHERE game_id = 1
ORDER BY move_id;
```

### 3. Erreurs d'un joueur

```sql
SELECT g.game_id, m.move_number, m.played_move, m.centipawn_loss, m.move_category
FROM moves m
JOIN games g ON m.game_id = g.game_id
WHERE g.white_player = 'tgz666' AND m.move_category IS NOT NULL
ORDER BY m.centipawn_loss DESC;
```

### 4. Statistiques moteurs

```sql
SELECT engine_name, COUNT(*) as total_games,
       AVG(total_analysis_time_seconds) as avg_time,
       AVG(analysis_depth) as avg_depth
FROM games
GROUP BY engine_name;
```

### 5. Distribu erreurs

```sql
SELECT move_category, COUNT(*) as count
FROM moves
WHERE move_category IS NOT NULL
GROUP BY move_category
ORDER BY count DESC;
```

## Index Recommandés

Pour optimiser les requêtes fréquentes :

```sql
-- Recherche par joueur
CREATE INDEX idx_games_white_player ON games(white_player);
CREATE INDEX idx_games_black_player ON games(black_player);

-- Recherche par date
CREATE INDEX idx_games_analysis_timestamp ON games(analysis_timestamp DESC);

-- Recherche par moteur
CREATE INDEX idx_games_engine ON games(engine_name, analysis_depth);

-- Lien games-moves
CREATE INDEX idx_moves_game_id ON moves(game_id);

-- Recherche d'erreurs
CREATE INDEX idx_moves_category ON moves(move_category) WHERE move_category IS NOT NULL;
```

## Intégrité des Données

| Contrainte | Détail |
|-----------|--------|
| PRIMARY KEY | game_id, move_id (auto-inc) |
| FOREIGN KEY | moves.game_id → games.game_id (ON DELETE CASCADE) |
| NOT NULL | pgn_text, engine_name, analysis_depth, etc. |
| UNIQUE | (pgn_text, engine_name, analysis_depth, timestamp) sur games |

