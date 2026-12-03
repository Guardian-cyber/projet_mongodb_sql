"""Crée et peuple db.db (SQLite) : python init_sqlite.py

La base est créée à côté de ce fichier, quel que soit le dossier courant.
Les relations (drops, vagues, sauvegardes) sont stockées sous forme de listes
de NOMS en JSON, comme dans la version MongoDB.
"""
import json
import sqlite3


SCHEMA = """
DROP TABLE IF EXISTS save_data;
DROP TABLE IF EXISTS waves;
DROP TABLE IF EXISTS difficulties;
DROP TABLE IF EXISTS scores;
DROP TABLE IF EXISTS monsters;
DROP TABLE IF EXISTS items;
DROP TABLE IF EXISTS rarities;
DROP TABLE IF EXISTS characters;

CREATE TABLE characters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    hp INTEGER NOT NULL,
    defense INTEGER NOT NULL,
    attack INTEGER NOT NULL
);

CREATE TABLE rarities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    drop_rate REAL NOT NULL
);

CREATE TABLE items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    item_type TEXT NOT NULL,
    rarity TEXT NOT NULL REFERENCES rarities(name),
    effect_json TEXT NOT NULL,
    consumable INTEGER NOT NULL
);

CREATE TABLE scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    player_name TEXT NOT NULL,
    score INTEGER NOT NULL
);

CREATE TABLE monsters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    hp INTEGER NOT NULL,
    defense INTEGER NOT NULL,
    attack INTEGER NOT NULL,
    dropable_json TEXT NOT NULL
);

CREATE TABLE waves (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    start_number INTEGER NOT NULL,
    end_number INTEGER NOT NULL,
    monsters_json TEXT NOT NULL
);

CREATE TABLE difficulties (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lap INTEGER NOT NULL UNIQUE,
    health_multiplier REAL NOT NULL,
    attack_multiplier REAL NOT NULL,
    defense_multiplier REAL NOT NULL,
    item_multiplier REAL NOT NULL
);

CREATE TABLE save_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    player_name TEXT NOT NULL UNIQUE,
    score INTEGER NOT NULL,
    vague_actuelle INTEGER NOT NULL DEFAULT 1,
    equipe_json TEXT NOT NULL,
    monsters_json TEXT NOT NULL,
    inventaire_json TEXT NOT NULL
);
"""

characters = [
    ("Guerrier", 100, 10, 15), ("Mage", 80, 5, 20), ("Archer", 90, 7, 18),
    ("Voleur", 85, 8, 22), ("Paladin", 110, 12, 14), ("Sorcier", 70, 3, 25),
    ("Chevalier", 120, 15, 17), ("Moine", 95, 9, 19), ("Berserker", 105, 6, 23),
    ("Chasseur", 100, 11, 16), ("Druide", 90, 8, 18), ("Nécromancien", 75, 4, 24),
    ("Barde", 85, 6, 15), ("Samouraï", 100, 10, 21), ("Templier", 115, 14, 16),
]

rarities = [("commune", 0.7), ("rare", 0.25), ("épique", 0.04), ("légendaire", 0.01)]

# (name, item_type, rarity, effect, consumable)
items = [
    ("Potion de soin", "consommable", "commune", {"hp": 50}, True),
    ("Épée en fer rouillée", "arme", "commune", {"attack": 5}, False),
    ("Bouclier en bois", "armure", "commune", {"defense": 3}, False),
    ("Anneau magique", "accessoire", "rare", {"attack": 10, "defense": 5}, False),
    ("Bouclier en acier", "armure", "rare", {"defense": 10}, False),
    ("Arc long", "arme", "rare", {"attack": 12}, False),
    ("Dague empoisonnée", "arme", "épique", {"attack": 20}, False),
    ("Bouclier en mithril", "armure", "épique", {"defense": 20}, False),
    ("Excalibur", "arme", "légendaire", {"attack": 150, "defense": -50}, False),
    ("Cape d'invisibilité", "armure", "épique", {"defense": 20}, False),
    ("Bottes de vitesse", "armure", "rare", {"defense": 5, "attack": 5}, False),
    ("Lame Vorpaline", "arme", "légendaire", {"attack": 200, "defense": -500}, False),
    ("Grande potion de soin", "consommable", "rare", {"hp": 150}, True),
    ("Élixir de force", "consommable", "rare", {"attack": 10}, True),
    ("Hache de guerre", "arme", "rare", {"attack": 15}, False),
    ("Casque en fer", "armure", "commune", {"defense": 4}, False),
    ("Amulette du dragon", "accessoire", "épique", {"attack": 15, "defense": 15}, False),
    ("Bâton de l'archimage", "arme", "légendaire", {"attack": 120, "hp": 50}, False),
]


def n(*indexes):
    """Noms des items à partir de leurs index dans `items`."""
    return [items[i][0] for i in indexes]


# (name, hp, defense, attack, dropable)
monsters = [
    ("Goblin", 50, 5, 10, n(0, 1)),
    ("Orc", 120, 8, 20, n(1, 2)),
    ("Dragon", 300, 20, 35, n(2, 8, 11)),
    ("Zombie", 70, 6, 12, n(0, 2)),
    ("Troll", 200, 15, 25, n(1, 4)),
    ("Spectre", 100, 10, 18, n(3, 9)),
    ("Golem", 250, 25, 30, n(4, 7)),
    ("Vampire", 150, 12, 22, n(5, 6)),
    ("Loup-Garou", 180, 18, 28, n(6, 10)),
    ("Squelette", 90, 7, 15, n(0, 1)),
    ("Araignée géante", 80, 6, 14, n(0, 15)),
    ("Minotaure", 220, 16, 27, n(14, 12)),
    ("Liche", 200, 14, 32, n(13, 17)),
    ("Hydre", 280, 19, 33, n(16, 8)),
    ("Gargouille", 160, 22, 20, n(4, 15)),
]


def m(*indexes):
    return [monsters[i][0] for i in indexes]


waves = [
    (1, 5, m(0, 1)), (6, 10, m(3, 9)), (11, 15, m(4, 5)),
    (16, 20, m(6, 7)), (21, 25, m(8)), (26, 30, m(2)),
]

difficulties = [
    (1, 1.0, 1.0, 1.0, 1.0), (2, 1.2, 1.1, 1.1, 1.0), (3, 1.5, 1.3, 1.2, 1.0),
    (4, 1.8, 1.5, 1.35, 1.1), (5, 2.2, 1.8, 1.5, 1.2), (6, 2.7, 2.1, 1.7, 1.3),
    (7, 3.3, 2.5, 1.9, 1.4), (8, 4.0, 3.0, 2.2, 1.5), (9, 5.0, 3.6, 2.5, 1.6),
    (10, 6.0, 4.2, 2.8, 1.8),
]

scores = [("Player1", 100), ("Player2", 200), ("Player3", 150)]

# (player, score, vague, équipe[(nom, hp, [items])], monstres[(nom, hp)], inventaire)
saves = [
    ("Player1", 100, 1,
     [("Guerrier", 100, n(1, 2)), ("Mage", 80, n(3)), ("Archer", 90, n(5))],
     [("Goblin", 50), ("Orc", 120)], n(0, 0)),
    ("Player2", 200, 1,
     [("Paladin", 110, n(4)), ("Sorcier", 60, n(16)), ("Voleur", 85, n(6))],
     [("Troll", 150), ("Spectre", 100)], n(12, 13)),
    ("Player3", 150, 1,
     [("Chevalier", 120, n(7, 15)), ("Druide", 90, n(10))],
     [("Zombie", 70), ("Squelette", 45)], n(0)),
]


def dumps(obj):
    return json.dumps(obj, ensure_ascii=False)


def main():
    conn = sqlite3.connect("db.db")
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()
    cur.executescript(SCHEMA)

    cur.executemany(
        "INSERT INTO characters (name, hp, defense, attack) VALUES (?, ?, ?, ?)",
        characters)
    cur.executemany("INSERT INTO rarities (name, drop_rate) VALUES (?, ?)", rarities)
    cur.executemany(
        "INSERT INTO items (name, item_type, rarity, effect_json, consumable) "
        "VALUES (?, ?, ?, ?, ?)",
        [(nm, t, r, dumps(e), int(c)) for nm, t, r, e, c in items])
    cur.executemany("INSERT INTO scores (player_name, score) VALUES (?, ?)", scores)
    cur.executemany(
        "INSERT INTO monsters (name, hp, defense, attack, dropable_json) "
        "VALUES (?, ?, ?, ?, ?)",
        [(nm, hp, d, a, dumps(drops)) for nm, hp, d, a, drops in monsters])
    cur.executemany(
        "INSERT INTO waves (start_number, end_number, monsters_json) VALUES (?, ?, ?)",
        [(s, e, dumps(ms)) for s, e, ms in waves])
    cur.executemany(
        "INSERT INTO difficulties (lap, health_multiplier, attack_multiplier, "
        "defense_multiplier, item_multiplier) VALUES (?, ?, ?, ?, ?)",
        difficulties)
    cur.executemany(
        "INSERT INTO save_data (player_name, score, vague_actuelle, equipe_json, "
        "monsters_json, inventaire_json) VALUES (?, ?, ?, ?, ?, ?)",
        [(p, sc, v,
          dumps([{"name": nm, "hp": hp, "equipement": eq} for nm, hp, eq in team]),
          dumps([{"name": nm, "hp": hp} for nm, hp in mons]),
          dumps(inv))
         for p, sc, v, team, mons, inv in saves])

    conn.commit()

    print(f"Base créée : {DB_PATH}")
    for t in ["characters", "rarities", "items", "scores", "monsters",
              "waves", "difficulties", "save_data"]:
        count = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        print(f"  - {t}: {count} lignes")
    conn.close()


if __name__ == "__main__":
    main()