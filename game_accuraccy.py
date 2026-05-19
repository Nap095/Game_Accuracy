import argparse
import io
import math
import os
import shutil
import time
from dataclasses import dataclass

import chess
import chess.engine
import chess.pgn

from flask import Flask, render_template, request, redirect, url_for
import threading
import uuid

from database import ChessAnalysisDatabase

results = {}
progress = {}

app = Flask(__name__)
DEFAULT_ENGINE_COMMAND = "stockfish"
DEFAULT_DEPTH = 18
DEFAULT_HASH_MB = 512
DEFAULT_MAX_MULTIPV = 16
MATE_SCORE = 100000

# Initialiser la base de données dans le répertoire 'database'
DATABASE_DIR = os.path.join(os.path.dirname(__file__), "database")
db = ChessAnalysisDatabase(DATABASE_DIR)


def default_threads():
    cpu_count = os.cpu_count() or 1
    return max(1, cpu_count - 1)


def extract_pgn_headers(pgn_text: str) -> dict:
    """
    Extrait les en-têtes PGN du texte de la partie.
    
    Args:
        pgn_text: Texte PGN complet
        
    Returns:
        Dictionnaire des en-têtes PGN
    """
    headers = {}
    for line in pgn_text.split('\n'):
        line = line.strip()
        if line.startswith('[') and line.endswith(']'):
            # Format: [Event "Rated Rapid game"]
            try:
                key_value = line[1:-1]  # Enlever [ et ]
                parts = key_value.split(' ', 1)
                if len(parts) == 2:
                    key = parts[0]
                    value = parts[1].strip('"')
                    headers[key] = value
            except Exception:
                pass
    return headers


def compute_game_summary_metrics(analyses):
    """Calcule les métriques globales d'une partie pour la table games."""
    white_loss = sum(a.centipawn_loss for a in analyses if a.color == "White")
    black_loss = sum(a.centipawn_loss for a in analyses if a.color == "Black")

    white_accuracies = [a.move_accuracy_percent for a in analyses if a.color == "White"]
    black_accuracies = [a.move_accuracy_percent for a in analyses if a.color == "Black"]

    white_accuracy_avg = (
        sum(white_accuracies) / len(white_accuracies) if white_accuracies else 0.0
    )
    black_accuracy_avg = (
        sum(black_accuracies) / len(black_accuracies) if black_accuracies else 0.0
    )

    white_categories = {"Imprécision": 0, "Erreur": 0, "Gaffe": 0}
    black_categories = {"Imprécision": 0, "Erreur": 0, "Gaffe": 0}
    for analysis in analyses:
        if analysis.move_category:
            if analysis.color == "White":
                white_categories[analysis.move_category] = (
                    white_categories.get(analysis.move_category, 0) + 1
                )
            else:
                black_categories[analysis.move_category] = (
                    black_categories.get(analysis.move_category, 0) + 1
                )

    return {
        "white_total_centipawn_loss": white_loss,
        "black_total_centipawn_loss": black_loss,
        "white_average_move_accuracy": white_accuracy_avg,
        "black_average_move_accuracy": black_accuracy_avg,
        "white_inaccuracy_count": white_categories.get("Imprécision", 0),
        "black_inaccuracy_count": black_categories.get("Imprécision", 0),
        "white_mistake_count": white_categories.get("Erreur", 0),
        "black_mistake_count": black_categories.get("Erreur", 0),
        "white_blunder_count": white_categories.get("Gaffe", 0),
        "black_blunder_count": black_categories.get("Gaffe", 0),
    }


def format_duration(seconds):
    """Formate une durée en HH:MM:SS."""
    total_seconds = max(0, int(round(seconds)))
    hours, remainder = divmod(total_seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


@dataclass
class MoveAnalysis:
    move_number: str
    color: str
    played_move: str
    played_eval: str
    best_move: str
    best_eval: str
    legal_moves: list
    legal_moves_with_eval: list
    played_is_best: bool
    elapsed_seconds: float
    centipawn_loss: float
    move_accuracy_percent: int
    legal_moves_with_eval_line: str
    move_category: str
    fen: str
    fen_after: str


class StockfishMoveAnalyzer:
    def __init__(
        self,
        engine_path=None,
        depth=DEFAULT_DEPTH,
        threads=None,
        hash_mb=DEFAULT_HASH_MB,
        fast_mode=True,
        max_multipv=DEFAULT_MAX_MULTIPV,
    ):
        self.engine_path = engine_path or self._find_engine()
        self.engine = chess.engine.SimpleEngine.popen_uci(self.engine_path)
        self.depth = depth
        self.threads = default_threads() if threads is None else max(1, threads)
        self.hash_mb = max(16, hash_mb)
        self.fast_mode = fast_mode
        self.max_multipv = max(1, max_multipv)
        self._configure_engine()

    def _configure_engine(self):
        options = {}
        if "Threads" in self.engine.options:
            options["Threads"] = self.threads
        if "Hash" in self.engine.options:
            options["Hash"] = self.hash_mb
        if options:
            self.engine.configure(options)

    def get_engine_identity(self):
        engine_id = getattr(self.engine, "id", {}) or {}
        engine_name = engine_id.get("name") or "Unknown engine"
        engine_author = engine_id.get("author")
        if engine_author:
            return f"{engine_name} ({engine_author})"
        return engine_name

    def _find_engine(self):
        engine_path = shutil.which(DEFAULT_ENGINE_COMMAND)
        if engine_path:
            return engine_path
        raise FileNotFoundError(
            f"Stockfish engine not found in PATH. Use --engine <path-to-stockfish.exe>."
        )

    def close(self):
        if self.engine:
            self.engine.quit()
            self.engine = None

    def _clean_token(self, token):
        return token.rstrip("+#").strip()

    def _token_matches_move(self, board, move, token):
        token = self._clean_token(token)
        san = self._clean_token(board.san(move))
        if token == san:
            return True

        if token.lower() == move.uci():
            return True

        piece = board.piece_type_at(move.from_square)
        origin_file = chess.square_file(move.from_square)
        origin_rank = chess.square_rank(move.from_square)
        origin_file_char = chess.FILE_NAMES[origin_file]
        origin_rank_char = chess.RANK_NAMES[origin_rank]
        dest = chess.square_name(move.to_square)
        promotion = ""
        if move.promotion:
            promotion = f"={chess.piece_symbol(move.promotion).upper()}"

        if piece == chess.PAWN:
            variants = {f"{origin_file_char}x{dest}{promotion}", f"{dest}{promotion}"}
        else:
            piece_letter = chess.piece_symbol(piece).upper()
            variants = {
                f"{piece_letter}{dest}{promotion}",
                f"{piece_letter}{origin_file_char}{dest}{promotion}",
                f"{piece_letter}{origin_rank_char}{dest}{promotion}",
                f"{piece_letter}{origin_file_char}{origin_rank_char}{dest}{promotion}",
            }
            if board.is_capture(move):
                variants |= {
                    f"{piece_letter}x{dest}{promotion}",
                    f"{piece_letter}{origin_file_char}x{dest}{promotion}",
                    f"{piece_letter}{origin_rank_char}x{dest}{promotion}",
                    f"{piece_letter}{origin_file_char}{origin_rank_char}x{dest}{promotion}",
                }

        return token in variants

    def _find_move_from_token(self, board, token):
        try:
            return board.parse_san(token)
        except Exception:
            token = self._clean_token(token)
            for move in board.legal_moves:
                if self._token_matches_move(board, move, token):
                    return move
            raise

    def parse_game(self, text):
        text = text.strip()
        if not text:
            raise ValueError("Le texte PGN/moves est vide")

        game = chess.pgn.read_game(io.StringIO(text))
        if game is not None:
            return game

        board = chess.Board()
        game = chess.pgn.Game()
        node = game
        tokens = [
            token
            for token in text.replace("\n", " ").split()
            if token and not token.endswith(".") and token != "..."
        ]
        for token in tokens:
            if token in ["1-0", "0-1", "1/2-1/2", "*"]:
                break
            move = self._find_move_from_token(board, token)
            board.push(move)
            node = node.add_variation(move)
        return game

    def _format_score(self, score):
        if score is None:
            return "0.00"
        if hasattr(score, "white"):
            score = score.white()
        if hasattr(score, "is_mate") and score.is_mate():
            mate = score.mate()
            return f"# {mate}"
        cp = score.score()
        if cp is None:
            return "0.00"
        return f"{cp / 100:+.2f}"

    def _score_for_side(self, score, side):
        if hasattr(score, "white"):
            score = score.white()
        value = score.score(mate_score=MATE_SCORE)
        if value is None:
            return 0
        return value if side == chess.WHITE else -value

    def _categorize_loss(self, centipawn_loss):
        """Catégorise le coup basé sur la perte de centipawns."""
        if centipawn_loss >= 300:
            return "Gaffe"
        elif centipawn_loss >= 150:
            return "Erreur"
        elif centipawn_loss >= 70:
            return "Imprécision"
        else:
            return ""

    def _compute_move_accuracy_percent(
        self,
        best_score_for_side,
        played_score_for_side,
        worst_score_for_side,
        legal_move_count,
    ):
        if legal_move_count <= 1:
            return 100

        score_span = best_score_for_side - worst_score_for_side
        if score_span <= 0:
            return 100

        loss_vs_best = max(0.0, best_score_for_side - played_score_for_side)
        accuracy = 100.0 - ((loss_vs_best / score_span) * 100.0)
        return max(0, min(100, int(accuracy)))

    def evaluate_position(self, board, depth=None):
        target_depth = self.depth if depth is None else max(1, depth)
        info = self.engine.analyse(board, chess.engine.Limit(depth=target_depth))
        return info["score"], info

    def _analyze_legal_moves(self, board, legal_moves):
        if not legal_moves:
            return []

        if not self.fast_mode:
            legal_moves_with_eval = []
            for move in legal_moves:
                board.push(move)
                score_after_move, _ = self.evaluate_position(board)
                board.pop()
                legal_moves_with_eval.append((move, score_after_move))
            return legal_moves_with_eval

        multipv_count = min(len(legal_moves), self.max_multipv)
        infos = self.engine.analyse(
            board, chess.engine.Limit(depth=self.depth), multipv=multipv_count
        )
        if not isinstance(infos, list):
            infos = [infos]

        scores_by_move = {}
        for info in infos:
            pv = info.get("pv")
            score = info.get("score")
            if pv and score is not None:
                scores_by_move[pv[0]] = score

        legal_moves_with_eval = []
        for move in legal_moves:
            score = scores_by_move.get(move)
            if score is None:
                board.push(move)
                fallback_depth = max(8, self.depth - 4)
                score, _ = self.evaluate_position(board, depth=fallback_depth)
                board.pop()
            legal_moves_with_eval.append((move, score))
        return legal_moves_with_eval

    def analyze_game(self, pgn_text, analysis_id=None):
        game = self.parse_game(pgn_text)
        board = game.board()
        moves = list(game.mainline_moves())
        total_moves = len(moves)
        eta_start_move = max(1, math.ceil(total_moves * 0.05))
        if analysis_id:
            progress[analysis_id]["total"] = total_moves
            progress[analysis_id]["eta_seconds"] = None
            progress[analysis_id]["eta_text"] = "Calcul en cours (disponible a partir de 5% des coups)..."
        move_analysis = []
        started_at = time.perf_counter()

        for ply_index, played_move in enumerate(moves, start=1):
            print(f"Analyzing move {ply_index}/{total_moves} ...")
            if analysis_id:
                progress[analysis_id]["current"] = ply_index
            position_start = board.copy()
            legal_moves = list(position_start.legal_moves)
            legal_sans = [position_start.san(m) for m in legal_moves]

            if played_move not in legal_moves:
                raise ValueError(f"Coup illégal trouvé: {board.san(played_move)}")

            move_start = time.perf_counter()
            legal_moves_with_eval = self._analyze_legal_moves(
                position_start, legal_moves
            )
            move_elapsed = time.perf_counter() - move_start

            elapsed_since_start = time.perf_counter() - started_at
            remaining_moves = max(0, total_moves - ply_index)
            eta_seconds = None
            eta_text = "Calcul en cours (disponible a partir de 5% des coups)..."
            if ply_index >= eta_start_move and ply_index > 0:
                average_seconds_per_move = elapsed_since_start / ply_index
                eta_seconds = average_seconds_per_move * remaining_moves
                eta_text = format_duration(eta_seconds)

            if analysis_id:
                progress[analysis_id]["eta_seconds"] = eta_seconds
                progress[analysis_id]["eta_text"] = eta_text

            side = position_start.turn
            legal_moves_with_eval.sort(
                key=lambda item: self._score_for_side(item[1], side),
                reverse=True,
            )

            best_move, best_score = legal_moves_with_eval[0]
            best_score_for_side = self._score_for_side(best_score, side)
            best_eval = self._format_score(best_score)

            played_score = next(
                score for move, score in legal_moves_with_eval if move == played_move
            )
            played_score_for_side = self._score_for_side(played_score, side)
            centipawn_loss = max(0.0, best_score_for_side - played_score_for_side)

            board.push(played_move)

            worst_score_for_side = self._score_for_side(
                legal_moves_with_eval[-1][1], side
            )
            move_accuracy_percent = self._compute_move_accuracy_percent(
                best_score_for_side=best_score_for_side,
                played_score_for_side=played_score_for_side,
                worst_score_for_side=worst_score_for_side,
                legal_move_count=len(legal_moves),
            )

            legal_moves_with_eval_entries = [
                {
                    "move": position_start.san(m),
                    "eval": self._format_score(s),
                }
                for m, s in legal_moves_with_eval
            ]
            legal_moves_with_eval_line = ", ".join(
                f"{item['move']} -> {item['eval']}"
                for item in legal_moves_with_eval_entries
            )

            move_analysis.append(
                MoveAnalysis(
                    move_number=str((ply_index + 1) // 2),
                    color="White" if position_start.turn == chess.WHITE else "Black",
                    played_move=position_start.san(played_move),
                    played_eval=self._format_score(played_score),
                    best_move=position_start.san(best_move),
                    best_eval=best_eval,
                    legal_moves=legal_sans,
                    legal_moves_with_eval=legal_moves_with_eval_entries,
                    played_is_best=(played_move == best_move),
                    elapsed_seconds=move_elapsed,
                    centipawn_loss=centipawn_loss,
                    move_accuracy_percent=move_accuracy_percent,
                    legal_moves_with_eval_line=legal_moves_with_eval_line,
                    move_category=self._categorize_loss(centipawn_loss),
                    fen=position_start.fen(),
                    fen_after=board.fen(),
                )
            )

            if eta_seconds is not None:
                print(
                    f"Progress moves: {ply_index} / {total_moves} | ETA: {format_duration(eta_seconds)}"
                )
            else:
                print(
                    f"Progress moves: {ply_index} / {total_moves} | ETA: calculating (needs {eta_start_move} moves)"
                )

        return move_analysis


@app.route("/")
def index():
    return render_template(
        "analyzer_index.html",
        default_threads=default_threads(),
        default_max_multipv=DEFAULT_MAX_MULTIPV,
    )

@app.route("/history")
def history():
    """Affiche l'historique des parties analysées."""
    page = request.args.get("page", 1, type=int)
    limit = 20
    offset = (page - 1) * limit
    
    try:
        games = db.get_all_games(limit=limit, offset=offset)
        stats = db.get_statistics()
        return render_template(
            "history.html",
            games=games,
            current_page=page,
            stats=stats,
        )
    except Exception as e:
        return f"Erreur lors de la lecture de l'historique: {e}", 500


@app.route("/delete_game/<int:game_id>", methods=["POST"])
def delete_game(game_id):
    """Supprime une partie analysée et ses coups de la base de données."""
    try:
        deleted = db.delete_game(game_id)
        if not deleted:
            return "Partie non trouvée", 404
    except Exception as e:
        return f"Erreur lors de la suppression: {e}", 500
    return redirect(url_for("history"))


@app.route("/game/<int:game_id>")
def game_details(game_id):
    """Affiche les détails d'une partie analysée."""
    try:
        analysis = db.get_game_analysis(game_id)
        if not analysis:
            return "Partie non trouvée", 404
        
        return render_template(
            "game_details.html",
            game=analysis["game"],
            moves=analysis["moves"],
        )
    except Exception as e:
        return f"Erreur lors de la lecture de la partie: {e}", 500


@app.route("/statistics")
def statistics():
    """Affiche les statistiques globales."""
    try:
        stats = db.get_statistics()
        return render_template(
            "statistics.html",
            stats=stats,
        )
    except Exception as e:
        return f"Erreur lors de la lecture des statistiques: {e}", 500

@app.route("/analyze", methods=["POST"])
def analyze():
    engine = request.form.get("engine", "").strip() or None
    depth = int(request.form.get("depth", DEFAULT_DEPTH))
    threads = int(request.form.get("threads", default_threads()))
    hash_mb = int(request.form.get("hash_mb", DEFAULT_HASH_MB))
    fast_mode = request.form.get("fast_mode") == "on"
    max_multipv = int(request.form.get("max_multipv", DEFAULT_MAX_MULTIPV))
    pgn_text = request.form.get("pgn_text", "").strip()
    if not pgn_text:
        return "Error: PGN text is required", 400

    analysis_id = str(uuid.uuid4())
    requested_at = time.perf_counter()
    params = {
        "depth": depth,
        "threads": max(1, threads),
        "hash_mb": max(16, hash_mb),
        "fast_mode": fast_mode,
        "max_multipv": max(1, max_multipv),
    }
    progress[analysis_id] = {
        "status": "starting",
        "current": 0,
        "total": 0,
        "eta_seconds": None,
        "eta_text": "Calcul en cours (disponible a partir de 5% des coups)...",
        "requested_at": requested_at,
        "params": params,
    }

    def run_analysis():
        analyzer = StockfishMoveAnalyzer(
            engine_path=engine,
            depth=depth,
            threads=threads,
            hash_mb=hash_mb,
            fast_mode=fast_mode,
            max_multipv=max_multipv,
        )
        progress[analysis_id]["status"] = "running"
        try:
            engine_identity = analyzer.get_engine_identity()
            params["engine_name_version"] = engine_identity
            analyses = analyzer.analyze_game(pgn_text, analysis_id)
            finished_at = time.perf_counter()
            duration_seconds = finished_at - requested_at
            results[analysis_id] = {
                "analyses": analyses,
                "duration_seconds": duration_seconds,
                "params": params,
            }
            
            # Sauvegarder l'analyse en base de données
            try:
                pgn_headers = extract_pgn_headers(pgn_text)
                summary_metrics = compute_game_summary_metrics(analyses)
                engine_name = engine_identity.split('(')[0].strip() if '(' in engine_identity else engine_identity
                engine_version = engine_identity.split('(')[1].rstrip(')').strip() if '(' in engine_identity else None
                
                db.save_game_analysis(
                    pgn_text=pgn_text,
                    pgn_headers=pgn_headers,
                    analyses=analyses,
                    analysis_duration=duration_seconds,
                    engine_name=engine_name,
                    engine_version=engine_version,
                    depth=depth,
                    threads=threads,
                    hash_mb=hash_mb,
                    fast_mode=fast_mode,
                    multipv_cap=max_multipv,
                    white_total_centipawn_loss=summary_metrics["white_total_centipawn_loss"],
                    black_total_centipawn_loss=summary_metrics["black_total_centipawn_loss"],
                    white_average_move_accuracy=summary_metrics["white_average_move_accuracy"],
                    black_average_move_accuracy=summary_metrics["black_average_move_accuracy"],
                    white_inaccuracy_count=summary_metrics["white_inaccuracy_count"],
                    black_inaccuracy_count=summary_metrics["black_inaccuracy_count"],
                    white_mistake_count=summary_metrics["white_mistake_count"],
                    black_mistake_count=summary_metrics["black_mistake_count"],
                    white_blunder_count=summary_metrics["white_blunder_count"],
                    black_blunder_count=summary_metrics["black_blunder_count"],
                )
                print(f"Analyse sauvegardée en base de données")
            except Exception as e:
                print(f"Erreur lors de la sauvegarde en BD: {e}")
            
            progress[analysis_id]["status"] = "done"
        finally:
            analyzer.close()

    thread = threading.Thread(target=run_analysis)
    thread.start()

    return redirect(url_for("results_page", analysis_id=analysis_id))


@app.route("/results/<analysis_id>")
def results_page(analysis_id):
    if analysis_id in results:
        result_entry = results[analysis_id]
        if isinstance(result_entry, dict) and "analyses" in result_entry:
            analyses = result_entry["analyses"]
            duration_seconds = result_entry.get("duration_seconds")
            params = result_entry.get("params", {})
        else:
            analyses = result_entry
            duration_seconds = None
            params = {}
        white_loss = sum(a.centipawn_loss for a in analyses if a.color == "White")
        black_loss = sum(a.centipawn_loss for a in analyses if a.color == "Black")
        white_accuracies = [
            a.move_accuracy_percent for a in analyses if a.color == "White"
        ]
        black_accuracies = [
            a.move_accuracy_percent for a in analyses if a.color == "Black"
        ]
        white_accuracy_avg = (
            sum(white_accuracies) / len(white_accuracies) if white_accuracies else 0.0
        )
        black_accuracy_avg = (
            sum(black_accuracies) / len(black_accuracies) if black_accuracies else 0.0
        )

        # Compter les catégories par couleur
        white_categories = {"Imprécision": 0, "Erreur": 0, "Gaffe": 0}
        black_categories = {"Imprécision": 0, "Erreur": 0, "Gaffe": 0}

        for a in analyses:
            if a.move_category:
                if a.color == "White":
                    white_categories[a.move_category] = (
                        white_categories.get(a.move_category, 0) + 1
                    )
                else:
                    black_categories[a.move_category] = (
                        black_categories.get(a.move_category, 0) + 1
                    )

        return render_template(
            "analyzer_results.html",
            analyses=analyses,
            progress=None,
            total_loss_white=white_loss,
            total_loss_black=black_loss,
            avg_accuracy_white=white_accuracy_avg,
            avg_accuracy_black=black_accuracy_avg,
            analysis_duration_seconds=duration_seconds,
            analysis_params=params,
            white_categories=white_categories,
            black_categories=black_categories,
        )
    elif analysis_id in progress:
        prog = progress[analysis_id]
        return render_template("analyzer_results.html", analyses=None, progress=prog)
    else:
        return "Analysis not found."


def format_analysis(analyses):
    lines = []
    for index, analysis in enumerate(analyses, start=1):
        lines.append(f"=== Coup {index} ({analysis.color}) ===")
        lines.append(f"Coup joué : {analysis.played_move}")
        lines.append(f"Évaluation après le coup joué : {analysis.played_eval}")
        lines.append(
            f"Coup joué est le meilleur : {'Oui' if analysis.played_is_best else 'Non'}"
        )
        lines.append(f"Coups légaux [{len(analysis.legal_moves)}] :")
        lines.append(", ".join(analysis.legal_moves))
        lines.append("Évaluations triées des coups légaux :")
        lines.append(f"Précision du coup joué : {analysis.move_accuracy_percent}%")
        for item in analysis.legal_moves_with_eval:
            lines.append(f"  {item['move']} -> {item['eval']}")
        lines.append(f"Temps passé sur ce coup : {analysis.elapsed_seconds:.2f} s")
        lines.append("")

    white_accuracies = [a.move_accuracy_percent for a in analyses if a.color == "White"]
    black_accuracies = [a.move_accuracy_percent for a in analyses if a.color == "Black"]
    white_accuracy_avg = (
        sum(white_accuracies) / len(white_accuracies) if white_accuracies else 0.0
    )
    black_accuracy_avg = (
        sum(black_accuracies) / len(black_accuracies) if black_accuracies else 0.0
    )

    lines.append("=== Résumé précision moyenne ===")
    lines.append(f"Précision moyenne Blanc : {white_accuracy_avg:.2f}%")
    lines.append(f"Précision moyenne Noir : {black_accuracy_avg:.2f}%")
    return "\n".join(lines)


def print_analysis(analyses):
    print(format_analysis(analyses))


def write_analysis_to_file(analyses, output_path):
    content = format_analysis(analyses)
    with open(output_path, "w", encoding="utf-8") as handle:
        handle.write(content)


def main():
    parser = argparse.ArgumentParser(
        description="Analyse un texte de partie avec Stockfish et liste les coups légaux et évaluations."
    )
    parser.add_argument(
        "--engine",
        default=None,
        help="Chemin du binaire Stockfish (laisser vide pour chercher 'stockfish' dans le PATH).",
    )
    parser.add_argument(
        "--depth",
        type=int,
        default=None,
        help=f"Profondeur d'analyse (défaut {DEFAULT_DEPTH}).",
    )
    parser.add_argument(
        "--threads",
        type=int,
        default=None,
        help="Nombre de threads Stockfish (défaut: coeurs logiques - 1).",
    )
    parser.add_argument(
        "--hash-mb",
        type=int,
        default=DEFAULT_HASH_MB,
        help=f"Taille du cache Hash en MB (défaut {DEFAULT_HASH_MB}).",
    )
    parser.add_argument(
        "--slow-mode",
        action="store_true",
        help="Désactive le mode rapide MultiPV (plus lent mais utile pour comparaison).",
    )
    parser.add_argument(
        "--max-multipv",
        type=int,
        default=DEFAULT_MAX_MULTIPV,
        help=f"Nombre maximum de variantes MultiPV (défaut {DEFAULT_MAX_MULTIPV}).",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Chemin du fichier de sortie pour enregistrer le rapport d'analyse.",
    )
    group = parser.add_mutually_exclusive_group(required=False)
    group.add_argument(
        "--moves", help="Chaîne de coups en notation PGN/SAN à analyser."
    )
    group.add_argument(
        "--file", help="Fichier texte contenant la partie en notation PGN/SAN."
    )

    args = parser.parse_args()

    engine_path = args.engine
    if not engine_path:
        engine_path = (
            input(
                "Chemin du moteur Stockfish (ENTRÉE pour rechercher dans PATH) : "
            ).strip()
            or None
        )

    depth = args.depth
    if depth is None:
        depth_input = input(f"Profondeur d'analyse [{DEFAULT_DEPTH}] : ").strip()
        if depth_input:
            try:
                depth = int(depth_input)
            except ValueError:
                raise ValueError("Profondeur invalide : fournir un entier.")
        else:
            depth = DEFAULT_DEPTH

    threads = args.threads
    if threads is None:
        threads_input = input(f"Threads Stockfish [{default_threads()}] : ").strip()
        if threads_input:
            try:
                threads = max(1, int(threads_input))
            except ValueError:
                raise ValueError("Nombre de threads invalide : fournir un entier.")
        else:
            threads = default_threads()

    hash_mb = max(16, args.hash_mb)
    fast_mode = not args.slow_mode
    max_multipv = max(1, args.max_multipv)

    if args.file:
        with open(args.file, "r", encoding="utf-8") as handle:
            pgn_text = handle.read()
    elif args.moves:
        pgn_text = args.moves
    else:
        while True:
            pgn_text_or_path = input(
                "Entrez la partie en notation PGN/SAN ou un chemin de fichier : "
            ).strip()
            if not pgn_text_or_path:
                continue
            if os.path.isfile(pgn_text_or_path):
                with open(pgn_text_or_path, "r", encoding="utf-8") as handle:
                    pgn_text = handle.read()
            else:
                pgn_text = pgn_text_or_path
            break

    output_path = args.output
    if output_path is None:
        output_path = (
            input(
                "Chemin du fichier de sortie (laisser vide pour ne pas enregistrer) : "
            ).strip()
            or None
        )

    analyzer = StockfishMoveAnalyzer(
        engine_path=engine_path,
        depth=depth,
        threads=threads,
        hash_mb=hash_mb,
        fast_mode=fast_mode,
        max_multipv=max_multipv,
    )
    try:
        analyses = analyzer.analyze_game(pgn_text)
        print_analysis(analyses)
        if output_path:
            write_analysis_to_file(analyses, output_path)
            print(f"Rapport d'analyse enregistré dans : {output_path}")
    finally:
        analyzer.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=6537, debug=True)
