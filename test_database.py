#!/usr/bin/env python3
"""Script de test pour vérifier que la base de données fonctionne correctement."""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from database import ChessAnalysisDatabase
from dataclasses import dataclass
import tempfile

# Créer une base de données de test dans un dossier temporaire
test_db_dir = tempfile.mkdtemp()
print(f"Test BD dans: {test_db_dir}")

db = ChessAnalysisDatabase(test_db_dir)
print("✓ Base de données créée avec succès")

# Test 1: Créer une fausse analyse
@dataclass
class MockMoveAnalysis:
    move_number: str = "1"
    color: str = "White"
    played_move: str = "e4"
    played_eval: str = "+0.20"
    best_move: str = "e4"
    best_eval: str = "+0.20"
    legal_moves: list = None
    legal_moves_with_eval: list = None
    played_is_best: bool = True
    elapsed_seconds: float = 1.5
    centipawn_loss: float = 0.0
    move_accuracy_percent: int = 100
    legal_moves_with_eval_line: str = "e4 -> +0.20"
    move_category: str = None
    
    def __post_init__(self):
        if self.legal_moves is None:
            self.legal_moves = ["e4", "d4", "c4"]
        if self.legal_moves_with_eval is None:
            self.legal_moves_with_eval = [
                {"move": "e4", "eval": "+0.20"},
                {"move": "d4", "eval": "+0.18"},
            ]

# Exemple PGN
pgn_text = """[Event "Test Game"]
[Site "Test"]
[Date "2024.05.14"]
[White "Player1"]
[Black "Player2"]
[Result "1-0"]

1. e4 c5 2. Nf3 d6 3. d4 cxd4 4. Nxd4 Nf6 5. Nc3 a6 1-0"""

pgn_headers = {
    "Event": "Test Game",
    "Site": "Test",
    "Date": "2024.05.14",
    "White": "Player1",
    "Black": "Player2",
    "Result": "1-0",
}

mock_analyses = [
    MockMoveAnalysis(move_number="1", color="White", played_move="e4"),
    MockMoveAnalysis(move_number="1", color="Black", played_move="c5"),
]

# Test 2: Sauvegarder l'analyse
game_id = db.save_game_analysis(
    pgn_text=pgn_text,
    pgn_headers=pgn_headers,
    analyses=mock_analyses,
    analysis_duration=10.5,
    engine_name="Stockfish",
    engine_version="16",
    depth=18,
    threads=8,
    hash_mb=512,
    fast_mode=True,
    multipv_cap=16,
)
print(f"✓ Analyse sauvegardée avec game_id: {game_id}")

# Test 3: Récupérer l'analyse
analysis = db.get_game_analysis(game_id)
if analysis:
    print(f"✓ Analyse récupérée:")
    print(f"  - Partie: {analysis['game']['white_player']} vs {analysis['game']['black_player']}")
    print(f"  - Moteur: {analysis['game']['engine_name']} v{analysis['game']['engine_version']}")
    print(f"  - Coups analysés: {len(analysis['moves'])}")
else:
    print("✗ Erreur: analyse non trouvée")
    sys.exit(1)

# Test 4: Statistiques
stats = db.get_statistics()
print(f"✓ Statistiques:")
print(f"  - Total parties: {stats['total_games']}")
print(f"  - Total coups: {stats['total_moves']}")
print(f"  - Temps moyen: {stats['avg_analysis_time_seconds']:.2f}s")

# Test 5: Export JSON
json_export = db.export_game_as_json(game_id)
if json_export:
    print(f"✓ Export JSON réussi ({len(json_export)} caractères)")
else:
    print("✗ Erreur: export JSON échoué")
    sys.exit(1)

print("\n✓✓✓ Tous les tests réussis! La base de données fonctionne correctement.")

# Nettoyage
import shutil
shutil.rmtree(test_db_dir)
print(f"✓ Nettoyage: répertoire de test supprimé")
