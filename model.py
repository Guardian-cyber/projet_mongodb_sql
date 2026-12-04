"""Couche d'accès aux données MongoDB (DTO + requêtes).

Les classes de ce fichier représentent les documents stockés en base.
Les classes de jeu (game_classes.py) sont construites à partir de ces DTO.
"""
import json
import sqlite3
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, TYPE_CHECKING
 
if TYPE_CHECKING:
    from game_classes import Enemy, Equipable, Consumable
 
def get_connection():
    conn = sqlite3.connect("db.db")
    conn.row_factory = sqlite3.Row  # permet de lire une colonne avec row["name"]
    return conn
 
 
@dataclass  
class CharacterDB:
    name: str
    hp: int
    defense: int
    attack: int
 
    @classmethod
    def from_row(cls, row) -> "CharacterDB":
        return cls(name=row["name"], hp=row["hp"],
                   defense=row["defense"], attack=row["attack"])
 
    @classmethod
    def find_by_name(cls, db, name: str) -> Optional["CharacterDB"]:
        row = db.execute("SELECT * FROM characters WHERE name = ?",
                         (name,)).fetchone()
        return cls.from_row(row) if row else None
 
    @classmethod
    def find_all(cls, db) -> List["CharacterDB"]:
        return [cls.from_row(r)
                for r in db.execute("SELECT * FROM characters ORDER BY id")]
 
 
@dataclass
class Item:
    name: str
    item_type: str
    rarity: str
    effect: Dict[str, int]
    consumable: bool
 
    @classmethod
    def from_row(cls, row) -> "Item":
        return cls(name=row["name"], item_type=row["item_type"],
                   rarity=row["rarity"], effect=json.loads(row["effect_json"]),
                   consumable=bool(row["consumable"]))
 
    @classmethod
    def get_drop_rate(cls, db, rarity: str) -> float:
        row = db.execute("SELECT drop_rate FROM rarities WHERE name = ?",
                         (rarity,)).fetchone()
        if row is None:
            raise ValueError(f"Rareté inconnue : {rarity}")
        return float(row["drop_rate"])
 
    @classmethod
    def get_from_name(cls, db, name: str) -> "Item":
        row = db.execute("SELECT * FROM items WHERE name = ?",
                         (name,)).fetchone()
        if row is None:
            raise ValueError(f"Item inconnu : {name}")
        return cls.from_row(row)
 
    def to_game_item(self, db, item_multiplier: float = 1.0) -> "Equipable | Consumable":
        from game_classes import Consumable, Equipable
 
        item_class = Consumable if self.consumable else Equipable
        drop_rate = min(1.0, Item.get_drop_rate(db, self.rarity) * item_multiplier)
        return item_class(
            name=self.name,
            item_type=self.item_type,
            stats=dict(self.effect),
            drop_rate=drop_rate,
            rarity=self.rarity
        )
 
 
@dataclass
class MonsterDB:
    name: str
    hp: int
    defense: int
    attack: int
    dropable: List[Item]
 
    @classmethod
    def from_row(cls, db, row) -> "MonsterDB":
        names = json.loads(row["dropable_json"])
        return cls(name=row["name"], hp=row["hp"], defense=row["defense"],
                   attack=row["attack"],
                   dropable=[Item.get_from_name(db, nm) for nm in names])
 
    @classmethod
    def find_all(cls, db) -> List["MonsterDB"]:
        return [cls.from_row(db, r)
                for r in db.execute("SELECT * FROM monsters ORDER BY id")]
 
    @classmethod
    def find_by_name(cls, db, name: str) -> Optional["MonsterDB"]:
        row = db.execute("SELECT * FROM monsters WHERE name = ?",
                         (name,)).fetchone()
        return cls.from_row(db, row) if row else None
 
    def to_enemy(self, db, difficulty: "Difficulty") -> "Enemy":
        """Construit un ennemi de jeu avec les multiplicateurs du lap appliqués."""
        from game_classes import Enemy
 
        hp = int(self.hp * difficulty.health_multiplier)
        return Enemy(
            name=self.name,
            hp=hp,
            max_hp=hp,
            attack=int(self.attack * difficulty.attack_multiplier),
            defense=int(self.defense * difficulty.defense_multiplier),
            dropables=[item.to_game_item(db, difficulty.item_multiplier)
                       for item in self.dropable]
        )
 
 
@dataclass
class ScoreDB:
    player_name: str
    score: int
 
    @classmethod
    def get_leaderboard(cls, db, limit: int = 10) -> List["ScoreDB"]:
        rows = db.execute(
            "SELECT player_name, score FROM scores ORDER BY score DESC LIMIT ?",
            (limit,))
        return [cls(player_name=r["player_name"], score=r["score"]) for r in rows]
 
    def save(self, db) -> None:
        db.execute("INSERT INTO scores (player_name, score) VALUES (?, ?)",
                   (self.player_name, self.score))
        db.commit()
 
 
@dataclass
class CharacterSaveDB:
    name: str
    hp: int
    equipement: List[Item]
 
    @classmethod
    def from_dict(cls, db, data: Dict[str, Any]) -> "CharacterSaveDB":
        return cls(name=data["name"], hp=data["hp"],
                   equipement=[Item.get_from_name(db, nm)
                               for nm in data.get("equipement", [])])
 
    def to_dict(self) -> Dict[str, Any]:
        return {"name": self.name, "hp": self.hp,
                "equipement": [item.name for item in self.equipement]}
 
 
@dataclass
class MonsterSaveDB:
    name: str
    hp: int
 
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MonsterSaveDB":
        return cls(name=data["name"], hp=data["hp"])
 
    def to_dict(self) -> Dict[str, Any]:
        return {"name": self.name, "hp": self.hp}
 
 
@dataclass
class SaveDB:
    player_name: str
    score: int
    equipe: List[CharacterSaveDB]
    monsters: List[MonsterSaveDB]
    inventaire: List[Item]
    vague_actuelle: int = 1
 
    @classmethod
    def from_row(cls, db, row) -> "SaveDB":
        return cls(
            player_name=row["player_name"],
            score=row["score"],
            vague_actuelle=row["vague_actuelle"],
            equipe=[CharacterSaveDB.from_dict(db, c)
                    for c in json.loads(row["equipe_json"])],
            monsters=[MonsterSaveDB.from_dict(m)
                      for m in json.loads(row["monsters_json"])],
            inventaire=[Item.get_from_name(db, nm)
                        for nm in json.loads(row["inventaire_json"])]
        )
 
    @classmethod
    def find_all(cls, db) -> List["SaveDB"]:
        rows = db.execute("SELECT * FROM save_data ORDER BY player_name").fetchall()
        return [cls.from_row(db, r) for r in rows]
 
    @classmethod
    def find_by_player(cls, db, player_name: str) -> Optional["SaveDB"]:
        row = db.execute("SELECT * FROM save_data WHERE player_name = ?",
                         (player_name,)).fetchone()
        return cls.from_row(db, row) if row else None
 
    def save(self, db) -> None:
        # Une seule sauvegarde par joueur (player_name UNIQUE) : on écrase l'ancienne
        db.execute(
            """INSERT OR REPLACE INTO save_data
               (player_name, score, vague_actuelle, equipe_json,
                monsters_json, inventaire_json)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (self.player_name, self.score, self.vague_actuelle,
             json.dumps([c.to_dict() for c in self.equipe], ensure_ascii=False),
             json.dumps([m.to_dict() for m in self.monsters], ensure_ascii=False),
             json.dumps([i.name for i in self.inventaire], ensure_ascii=False)))
        db.commit()
 
    @classmethod
    def delete(cls, db, player_name: str) -> None:
        db.execute("DELETE FROM save_data WHERE player_name = ?", (player_name,))
        db.commit()
 
 
@dataclass
class Difficulty:
    lap: int
    health_multiplier: float
    attack_multiplier: float
    defense_multiplier: float
    item_multiplier: float
 
    @classmethod
    def from_row(cls, row) -> "Difficulty":
        return cls(lap=row["lap"],
                   health_multiplier=row["health_multiplier"],
                   attack_multiplier=row["attack_multiplier"],
                   defense_multiplier=row["defense_multiplier"],
                   item_multiplier=row["item_multiplier"])
 
    @classmethod
    def get_difficulty(cls, db, lap: int) -> "Difficulty":
        row = db.execute("SELECT * FROM difficulties WHERE lap = ?",
                         (lap,)).fetchone()
        if row is None:
            # Au-delà du dernier lap défini, on garde la difficulté maximale
            row = db.execute(
                "SELECT * FROM difficulties ORDER BY lap DESC LIMIT 1").fetchone()
        if row is None:
            raise ValueError(f"Impossible de trouver la difficulté pour le LAP {lap}")
        return cls.from_row(row)
 
 
@dataclass
class VagueDB:
    start_number: int
    end_number: int
    monsters: List[MonsterDB]
 
    @classmethod
    def _get_max_wave(cls, db) -> int:
        row = db.execute("SELECT MAX(end_number) AS m FROM waves").fetchone()
        if row is None or row["m"] is None:
            raise ValueError("Impossible de déterminer le nombre maximum de vagues")
        return row["m"]
 
    @classmethod
    def find_wave_number(cls, db, vague_actuelle: int) -> int:
        """Ramène le numéro de vague dans [1, max_wave] (les vagues bouclent à chaque lap)."""
        return (vague_actuelle - 1) % cls._get_max_wave(db) + 1
 
    @classmethod
    def get_lap(cls, db, vague_actuelle: int) -> int:
        return (vague_actuelle - 1) // cls._get_max_wave(db) + 1
 
    @classmethod
    def get_wave(cls, db, vague_bornee: int):
        row = db.execute(
            "SELECT * FROM waves WHERE start_number <= ? AND end_number >= ?",
            (vague_bornee, vague_bornee)).fetchone()
        if row is None:
            raise ValueError(f"Aucune vague trouvée pour le numéro {vague_bornee}")
        return row
 
    @classmethod
    def get_enemies(cls, db, vague_bornee: int, lap: int) -> List["Enemy"]:
        wave = cls.get_wave(db, vague_bornee)
        difficulty = Difficulty.get_difficulty(db, lap)
        enemies = []
        for name in json.loads(wave["monsters_json"]):
            monster = MonsterDB.find_by_name(db, name)
            if monster is None:
                raise ValueError(f"Monstre inconnu : {name}")
            enemies.append(monster.to_enemy(db, difficulty))
        return enemies
 
 
@dataclass
class Rarity:
    name: str
    drop_rate: float