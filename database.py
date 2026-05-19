"""
Module de gestion de la base de données SQLite3 pour l'analyse des parties d'échecs.
"""
import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any

import chess


class ChessAnalysisDatabase:
    """Gère la persistance des analyses de parties d'échecs dans SQLite3."""

    DB_FILE = "chess_analysis.db"
    GAME_AGGREGATE_COLUMNS = {
        "white_total_centipawn_loss": "REAL",
        "black_total_centipawn_loss": "REAL",
        "white_average_move_accuracy": "REAL",
        "black_average_move_accuracy": "REAL",
        "white_inaccuracy_count": "INTEGER",
        "black_inaccuracy_count": "INTEGER",
        "white_mistake_count": "INTEGER",
        "black_mistake_count": "INTEGER",
        "white_blunder_count": "INTEGER",
        "black_blunder_count": "INTEGER",
    }

    def __init__(self, database_dir: str = "."):
        """
        Initialise la connexion à la base de données.
        
        Args:
            database_dir: Chemin du répertoire contenant la base de données
        """
        self.database_dir = Path(database_dir)
        self.database_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.database_dir / self.DB_FILE
        self._init_database()

    def _init_database(self):
        """Crée les tables si elles n'existent pas."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Table principale: parties analysées
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS games (
                    game_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    
                    -- Données PGN brutes et structurées
                    pgn_text TEXT NOT NULL,
                    event TEXT,
                    site TEXT,
                    game_date TEXT,
                    white_player TEXT,
                    black_player TEXT,
                    result TEXT,
                    round INTEGER,
                    variant TEXT,
                    time_control TEXT,
                    eco TEXT,
                    white_elo INTEGER,
                    black_elo INTEGER,
                    white_rating_diff TEXT,
                    black_rating_diff TEXT,
                    termination TEXT,
                    
                    -- Métadonnées d'analyse
                    analysis_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    
                    -- Contexte d'analyse (engine, settings, etc.)
                    engine_name TEXT NOT NULL,
                    engine_version TEXT,
                    analysis_depth INTEGER NOT NULL,
                    threads INTEGER NOT NULL,
                    hash_mb INTEGER NOT NULL,
                    fast_mode BOOLEAN NOT NULL,
                    multipv_cap INTEGER NOT NULL,
                    
                    -- Résultats globaux d'analyse
                    total_analysis_time_seconds REAL,
                    total_moves_analyzed INTEGER,
                    white_total_centipawn_loss REAL,
                    black_total_centipawn_loss REAL,
                    white_average_move_accuracy REAL,
                    black_average_move_accuracy REAL,
                    white_inaccuracy_count INTEGER,
                    black_inaccuracy_count INTEGER,
                    white_mistake_count INTEGER,
                    black_mistake_count INTEGER,
                    white_blunder_count INTEGER,
                    black_blunder_count INTEGER,
                    
                    -- Index pour les recherches
                    UNIQUE(pgn_text, engine_name, analysis_depth, analysis_timestamp)
                )
            """)

            self._ensure_games_columns(cursor)

            # Table secondaire: coups analysés
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS moves (
                    move_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    game_id INTEGER NOT NULL,
                    
                    -- Identification du coup
                    move_number INTEGER NOT NULL,
                    move_color TEXT NOT NULL,
                    played_move TEXT NOT NULL,
                    
                    -- Position avant le coup
                    fen TEXT,
                    
                    -- Position après le coup
                    fen_after TEXT,
                    
                    -- Évaluations
                    played_eval TEXT NOT NULL,
                    best_move TEXT NOT NULL,
                    best_eval TEXT NOT NULL,
                    is_best_move BOOLEAN NOT NULL,
                    centipawn_loss REAL NOT NULL,
                    
                    -- Analyse des coups légaux
                    num_legal_moves INTEGER NOT NULL,
                    legal_moves TEXT NOT NULL,
                    legal_moves_evaluations TEXT NOT NULL,
                    
                    -- Données de performance
                    move_accuracy_percent INTEGER NOT NULL,
                    move_category TEXT,
                    move_elapsed_seconds REAL NOT NULL,
                    
                    -- Contrainte de clé étrangère
                    FOREIGN KEY (game_id) REFERENCES games(game_id) ON DELETE CASCADE
                )
            """)

            self._ensure_moves_columns(cursor)

            conn.commit()

    def _ensure_games_columns(self, cursor):
        """Ajoute les colonnes manquantes dans games pour les BD déjà existantes."""
        cursor.execute("PRAGMA table_info(games)")
        existing_columns = {row[1] for row in cursor.fetchall()}
        for column_name, column_type in self.GAME_AGGREGATE_COLUMNS.items():
            if column_name not in existing_columns:
                cursor.execute(
                    f"ALTER TABLE games ADD COLUMN {column_name} {column_type}"
                )

    def _ensure_moves_columns(self, cursor):
        """Ajoute les colonnes manquantes dans moves pour les BD déjà existantes."""
        cursor.execute("PRAGMA table_info(moves)")
        existing_columns = {row[1] for row in cursor.fetchall()}
        if "fen" not in existing_columns:
            cursor.execute("ALTER TABLE moves ADD COLUMN fen TEXT")
        if "fen_after" not in existing_columns:
            cursor.execute("ALTER TABLE moves ADD COLUMN fen_after TEXT")

    def save_game_analysis(
        self,
        pgn_text: str,
        pgn_headers: Dict[str, str],
        analyses: List[Any],
        analysis_duration: float,
        engine_name: str,
        engine_version: Optional[str],
        depth: int,
        threads: int,
        hash_mb: int,
        fast_mode: bool,
        multipv_cap: int,
        white_total_centipawn_loss: Optional[float] = None,
        black_total_centipawn_loss: Optional[float] = None,
        white_average_move_accuracy: Optional[float] = None,
        black_average_move_accuracy: Optional[float] = None,
        white_inaccuracy_count: Optional[int] = None,
        black_inaccuracy_count: Optional[int] = None,
        white_mistake_count: Optional[int] = None,
        black_mistake_count: Optional[int] = None,
        white_blunder_count: Optional[int] = None,
        black_blunder_count: Optional[int] = None,
    ) -> int:
        """
        Sauvegarde une analyse complète de partie dans la base de données.
        
        Args:
            pgn_text: Texte PGN complet
            pgn_headers: Dictionnaire des en-têtes PGN
            analyses: Liste des objets MoveAnalysis
            analysis_duration: Durée totale d'analyse en secondes
            engine_name: Nom du moteur d'analyse
            engine_version: Version du moteur
            depth: Profondeur d'analyse utilisée
            threads: Nombre de threads utilisés
            hash_mb: Mémoire hash en MB
            fast_mode: Mode MultiPV activé
            multipv_cap: Limite MultiPV
            
        Returns:
            game_id de l'enregistrement inséré
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Insertion dans la table games
            cursor.execute("""
                INSERT INTO games (
                    pgn_text,
                    event, site, game_date, white_player, black_player, result, round,
                    variant, time_control, eco, white_elo, black_elo,
                    white_rating_diff, black_rating_diff, termination,
                    engine_name, engine_version,
                    analysis_depth, threads, hash_mb, fast_mode, multipv_cap,
                    total_analysis_time_seconds, total_moves_analyzed,
                    white_total_centipawn_loss, black_total_centipawn_loss,
                    white_average_move_accuracy, black_average_move_accuracy,
                    white_inaccuracy_count, black_inaccuracy_count,
                    white_mistake_count, black_mistake_count,
                    white_blunder_count, black_blunder_count
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                pgn_text,
                pgn_headers.get("Event"),
                pgn_headers.get("Site"),
                pgn_headers.get("Date"),
                pgn_headers.get("White"),
                pgn_headers.get("Black"),
                pgn_headers.get("Result"),
                pgn_headers.get("Round"),
                pgn_headers.get("Variant"),
                pgn_headers.get("TimeControl"),
                pgn_headers.get("ECO"),
                pgn_headers.get("WhiteElo"),
                pgn_headers.get("BlackElo"),
                pgn_headers.get("WhiteRatingDiff"),
                pgn_headers.get("BlackRatingDiff"),
                pgn_headers.get("Termination"),
                engine_name,
                engine_version,
                depth,
                threads,
                hash_mb,
                fast_mode,
                multipv_cap,
                analysis_duration,
                len(analyses),
                white_total_centipawn_loss,
                black_total_centipawn_loss,
                white_average_move_accuracy,
                black_average_move_accuracy,
                white_inaccuracy_count,
                black_inaccuracy_count,
                white_mistake_count,
                black_mistake_count,
                white_blunder_count,
                black_blunder_count,
            ))

            game_id = cursor.lastrowid

            # Insertion des coups analysés
            for analysis in analyses:
                cursor.execute("""
                    INSERT INTO moves (
                        game_id, move_number, move_color, played_move,
                        fen, fen_after,
                        played_eval, best_move, best_eval, is_best_move,
                        centipawn_loss, num_legal_moves, legal_moves,
                        legal_moves_evaluations, move_accuracy_percent,
                        move_category, move_elapsed_seconds
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    game_id,
                    int(analysis.move_number),
                    analysis.color,
                    analysis.played_move,
                    getattr(analysis, "fen", None),
                    getattr(analysis, "fen_after", None),
                    analysis.played_eval,
                    analysis.best_move,
                    analysis.best_eval,
                    analysis.played_is_best,
                    analysis.centipawn_loss,
                    len(analysis.legal_moves),
                    json.dumps(analysis.legal_moves),
                    json.dumps(analysis.legal_moves_with_eval),
                    analysis.move_accuracy_percent,
                    analysis.move_category if analysis.move_category else None,
                    analysis.elapsed_seconds,
                ))

            conn.commit()

        return game_id

    def get_game_analysis(self, game_id: int) -> Optional[Dict[str, Any]]:
        """Récupère l'analyse complète d'une partie."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            # Récupérer la partie
            cursor.execute("SELECT * FROM games WHERE game_id = ?", (game_id,))
            game = cursor.fetchone()

            if not game:
                return None

            # Récupérer les coups
            cursor.execute("SELECT * FROM moves WHERE game_id = ? ORDER BY move_id", (game_id,))
            moves = [dict(move) for move in cursor.fetchall()]

            # Normaliser les champs JSON pour l'affichage (historique/détails partie)
            for move in moves:
                if isinstance(move.get("legal_moves"), str):
                    try:
                        move["legal_moves"] = json.loads(move["legal_moves"])
                    except json.JSONDecodeError:
                        move["legal_moves"] = []
                if isinstance(move.get("legal_moves_evaluations"), str):
                    try:
                        move["legal_moves_evaluations"] = json.loads(
                            move["legal_moves_evaluations"]
                        )
                    except json.JSONDecodeError:
                        move["legal_moves_evaluations"] = []

                # Compatibilité historique: reconstitue fen_after quand absent.
                if not move.get("fen_after") and move.get("fen") and move.get("played_move"):
                    try:
                        board = chess.Board(move["fen"])
                        move_obj = board.parse_san(move["played_move"])
                        board.push(move_obj)
                        move["fen_after"] = board.fen()
                    except Exception:
                        move["fen_after"] = None

                # Ajoute les cases de départ/arrivée pour surligner le coup joué dans l'UI.
                if move.get("fen") and move.get("played_move"):
                    try:
                        board = chess.Board(move["fen"])
                        move_obj = board.parse_san(move["played_move"])
                        move["played_from_square"] = chess.square_name(move_obj.from_square)
                        move["played_to_square"] = chess.square_name(move_obj.to_square)
                    except Exception:
                        move["played_from_square"] = None
                        move["played_to_square"] = None
                else:
                    move["played_from_square"] = None
                    move["played_to_square"] = None

            return {
                "game": dict(game),
                "moves": moves,
            }

    def get_games_by_player(self, player_name: str) -> List[Dict[str, Any]]:
        """Récupère toutes les parties d'un joueur."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute("""
                SELECT * FROM games
                WHERE white_player = ? OR black_player = ?
                ORDER BY analysis_timestamp DESC
            """, (player_name, player_name))

            return [dict(row) for row in cursor.fetchall()]

    def get_games_by_engine(self, engine_name: str, depth: Optional[int] = None) -> List[Dict[str, Any]]:
        """Récupère toutes les parties analysées avec un moteur spécifique."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            if depth is None:
                cursor.execute("""
                    SELECT * FROM games
                    WHERE engine_name = ?
                    ORDER BY analysis_timestamp DESC
                """, (engine_name,))
            else:
                cursor.execute("""
                    SELECT * FROM games
                    WHERE engine_name = ? AND analysis_depth = ?
                    ORDER BY analysis_timestamp DESC
                """, (engine_name, depth))

            return [dict(row) for row in cursor.fetchall()]

    def get_all_games(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """Récupère la liste des parties analysées."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute("""
                SELECT game_id, event, white_player, black_player, result,
                       analysis_timestamp, engine_name, analysis_depth, total_moves_analyzed
                FROM games
                ORDER BY analysis_timestamp DESC
                LIMIT ? OFFSET ?
            """, (limit, offset))

            return [dict(row) for row in cursor.fetchall()]

    def get_statistics(self) -> Dict[str, Any]:
        """Récupère des statistiques globales sur les analyses."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            cursor.execute("SELECT COUNT(*) FROM games")
            total_games = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM moves")
            total_moves = cursor.fetchone()[0]

            cursor.execute("SELECT AVG(total_analysis_time_seconds) FROM games")
            avg_analysis_time = cursor.fetchone()[0] or 0

            cursor.execute("""
                SELECT move_category, COUNT(*) as count
                FROM moves
                WHERE move_category IS NOT NULL
                GROUP BY move_category
            """)
            move_categories = {row[0]: row[1] for row in cursor.fetchall()}

            cursor.execute("""
                SELECT engine_name, COUNT(*) as count
                FROM games
                GROUP BY engine_name
            """)
            engines = {row[0]: row[1] for row in cursor.fetchall()}

            return {
                "total_games": total_games,
                "total_moves": total_moves,
                "avg_analysis_time_seconds": avg_analysis_time,
                "move_categories": move_categories,
                "engines": engines,
            }

    def delete_game(self, game_id: int) -> bool:
        """Supprime une partie et ses coups analysés."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM moves WHERE game_id = ?", (game_id,))
            cursor.execute("DELETE FROM games WHERE game_id = ?", (game_id,))
            conn.commit()

            return cursor.rowcount > 0

    def export_game_as_json(self, game_id: int) -> Optional[str]:
        """Exporte une partie complète en JSON."""
        analysis = self.get_game_analysis(game_id)
        if not analysis:
            return None

        # Convertir les chaînes JSON en objets
        game = analysis["game"]
        moves = analysis["moves"]

        for move in moves:
            if isinstance(move["legal_moves"], str):
                move["legal_moves"] = json.loads(move["legal_moves"])
            if isinstance(move["legal_moves_evaluations"], str):
                move["legal_moves_evaluations"] = json.loads(move["legal_moves_evaluations"])

        return json.dumps({
            "game": game,
            "moves": moves,
        }, indent=2, ensure_ascii=False, default=str)
