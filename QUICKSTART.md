# 🚀 Guide Rapide - Démarrage en 5 Minutes

## 1️⃣ Installation (2 min)

```bash
# Aller dans le répertoire du projet
cd f:\Logiciels\Python\Chess\game_accurary

# Installer les dépendances
pip install -r requirements.txt
```

**Besoin de Stockfish ?**
→ Téléchargez depuis https://stockfishchess.org/download/

---

## 2️⃣ Démarrer l'Application (30 sec)

```bash
python game_accuraccy.py
```

**Attendu** :
```
 * Running on http://127.0.0.1:6537
```

→ **Ouvrez** http://localhost:6537 dans votre navigateur

---

## 3️⃣ Analyser une Partie (2 min)

### Étape A: Préparer le PGN

Copier depuis **lichess.org** :
1. Allez sur votre partie
2. Cliquez **PGN** (bouton en bas à gauche)
3. Copiez le texte complet

Exemple minimal :
```pgn
[Event "Test"]
[White "Player1"]
[Black "Player2"]
[Result "1-0"]

1. e4 c5 2. Nf3 d6 3. d4 cxd4 4. Nxd4 Nf6 1-0
```

### Étape B: Lancer l'Analyse

1. **Page** : http://localhost:6537/ (🏠 Accueil)
2. **Coller** le PGN dans la grande zone de texte
3. **Vérifier** les paramètres (garder les défauts si premiers essai)
4. **Cliquer** "🚀 Démarrer l'analyse"
5. **Attendre** (voir barre de progression)

### Étape C: Consulter les Résultats

Automatiquement redirigé vers les résultats avec :
- 📊 Scores par coup
- 🎯 Précision par joueur
- 📈 Catégories d'erreurs

---

## 4️⃣ Retrouver vos Analyses

### Via l'Historique

1. **Page** : http://localhost:6537/history (📋 Historique)
2. **Voir** liste des parties analysées
3. **Cliquer** "Détails" pour voir l'analyse complète

### Via les Statistiques

1. **Page** : http://localhost:6537/statistics (📊 Statistiques)
2. **Voir** résumé global
3. **Données** : Nombre total de parties, coups, erreurs, etc.

---

## 5️⃣ Paramètres Recommandés

### Par cas d'usage

**Premier essai / Test** :
- Profondeur : 12
- Hash : 256 MB
- Mode MultiPV : Activé

**Analyse rapide** (< 2 min) :
- Profondeur : 15
- Hash : 512 MB
- Mode MultiPV : Activé

**Analyse standard** (5-10 min) :
- Profondeur : 18 ← **Recommandé**
- Hash : 512 MB ← **Recommandé**
- Mode MultiPV : Activé

**Analyse profonde** (> 30 min) :
- Profondeur : 22
- Hash : 1024 MB
- Mode MultiPV : Désactivé

---

## ❓ Questions Fréquentes

### Q: Où sont sauvegardées les analyses?

**R** : Base de données SQLite3 dans `game_accuracy/database/chess_analysis.db`

Les données ne sont **jamais supprimées** automatiquement → Historique permanent

### Q: Puis-je analyser plusieurs parties?

**R** : Oui! Chaque analyse crée un nouveau record en base de données.

**Historique** → Voir toutes les parties → Comparer les résultats

### Q: Pourquoi c'est lent?

**R** : La profondeur d'analyse est élevée par défaut (18) pour précision.

**Solutions** :
- Réduire la profondeur (12-15 pour test)
- Augmenter les threads (si processeur puissant)
- Réduire la mémoire hash (512 → 256)

### Q: Stockfish n'est pas trouvé?

**R** : Spécifier le chemin complet dans le formulaire :
```
F:\Logiciels\Echecs\stockfish\stockfish-windows-x86-64-avx2.exe
```

### Q: Puis-je exporter les données?

**R** : Oui!
- 📄 **JSON** : Via `database.export_game_as_json(game_id)`
- 📊 **SQL** : Ouvrir directement `chess_analysis.db` avec SQLite3

---

## 🎯 Cas d'Usage Courants

### Analyser mes parties

```
Accueil 
  → Coller PGN 
  → "Démarrer l'analyse"
  → Voir résultats + historique
```

### Comparer 2 moteurs sur même partie

```
1️⃣ Analyser avec Stockfish 15 (sauvegarder ID #1)
2️⃣ Analyser avec Stockfish 16 (sauvegarder ID #2)
3️⃣ Historique → Comparer ID #1 vs ID #2
```

### Trouver mes erreurs récurrentes

```
Historique 
  → Regarder dernières 10 parties
  → Vérifier "move_category" = "Erreur" ou "Gaffe"
  → Pattern d'erreurs identifié?
```

### Export pour analyse externe

```python
from database import ChessAnalysisDatabase

db = ChessAnalysisDatabase("./database")
json_data = db.export_game_as_json(1)  # game_id=1

# Sauvegarder en fichier
with open("export.json", "w") as f:
    f.write(json_data)
```

---

## 📋 Structure Données Clé

### Une Partie (Table `games`)

```
game_id:     1
Event:       "Rated Rapid"
White:       "Player1"
Black:       "Player2"
engine:      "Stockfish 16"
depth:       18
result:      "1-0"
time_saved:  "2024-05-14 15:30"
```

### Un Coup (Table `moves`)

```
move_id:     42
game_id:     1
number:      5
color:       "White"
played:      "Nf3"
evaluation:  "+0.32"
accuracy:    92%
category:    null (bon coup!)
```

---

## 🔧 Dépannage Rapide

| Problème | Solution |
|----------|----------|
| Page blanche | Vérifier que Flask est lancé sur 6537 |
| "Engine not found" | Installer Stockfish ou spécifier chemin |
| Analyse très lente | Réduire profondeur de 18 à 12 |
| BD verrouillée | Fermer d'autres instances de l'app |
| Partie non en historique | Attendre fin analyse (barre 100%) |

---

## 📚 Documentation Complète

| Document | Sujet |
|----------|--------|
| `README.md` | Guide complet et cas d'usage |
| `DATABASE_SCHEMA.md` | Schéma SQL détaillé |
| `NAMING_CONVENTIONS.md` | Rationale des noms |
| `test_database.py` | Tests unitaires |

---

## 🎉 Prêt à Commencer!

```bash
# 1. Terminal 1 : Démarrer l'app
cd f:\Logiciels\Python\Chess\game_accurary
python game_accuraccy.py

# 2. Terminal 2 ou navigateur : Ouvrir
http://localhost:6537

# 3. Coller un PGN et analyser!
```

**Bonne analyse ! ♟️🎯**

---

## ⚡ Raccourcis

- 🏠 **Accueil** : http://localhost:6537/
- 📋 **Historique** : http://localhost:6537/history
- 📊 **Statistiques** : http://localhost:6537/statistics
- 📝 **Détail Partie #1** : http://localhost:6537/game/1

