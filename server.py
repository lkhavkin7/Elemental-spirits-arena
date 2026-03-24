import socket
import random
from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple

HOST = "0.0.0.0"
PORT = 5000

BEASTS = [
    {
        "name": "Pyrothraxus",
        "element": "Fire",
        "hp": 190,
        "atk": 22,
        "moves": [
            {"name": "Ember Slash", "damage": 20},
            {"name": "Inferno Surge", "damage": 35},
            {"name": "Magma Stomp", "damage": 25, "effect": "BURN"},
            {"name": "Firestorm", "damage": 55, "one_time": True},
        ],
    },
    {
        "name": "Flamefang",
        "element": "Fire",
        "hp": 210,
        "atk": 18,
        "moves": [
            {"name": "Scorchbite", "damage": 18},
            {"name": "Cinder Lunge", "damage": 30},
            {"name": "Ash Claw", "damage": 22, "effect": "BURN"},
            {"name": "Meltfang", "damage": 50, "one_time": True},
        ],
    },
    {
        "name": "Abyssaloth",
        "element": "Water",
        "hp": 230,
        "atk": 19,
        "moves": [
            {"name": "Tide Strike", "damage": 18},
            {"name": "Whirlpool", "damage": 30},
            {"name": "Deep Crash", "damage": 24, "effect": "HEAL"},
            {"name": "Abyss Wave", "damage": 52, "one_time": True},
        ],
    },
    {
        "name": "Fangfin",
        "element": "Water",
        "hp": 220,
        "atk": 20,
        "moves": [
            {"name": "Aqua Fang", "damage": 20},
            {"name": "Torrential Bite", "damage": 28},
            {"name": "Undertow", "damage": 22, "effect": "HEAL"},
            {"name": "Hydro Rend", "damage": 50, "one_time": True},
        ],
    },
    {
        "name": "Stoneclaw",
        "element": "Earth",
        "hp": 260,
        "atk": 15,
        "moves": [
            {"name": "Rock Smash", "damage": 18},
            {"name": "Tremor", "damage": 28},
            {"name": "Granite Slam", "damage": 22},
            {"name": "Tectonic Crush", "damage": 48, "one_time": True},
        ],
    },
    {
        "name": "Terrun",
        "element": "Earth",
        "hp": 240,
        "atk": 17,
        "moves": [
            {"name": "Boulder Crush", "damage": 20},
            {"name": "Earthshatter", "damage": 30},
            {"name": "Mudslide", "damage": 24},
            {"name": "Landslide", "damage": 50, "one_time": True},
        ],
    },
    {
        "name": "Zephyronis",
        "element": "Wind",
        "hp": 170,
        "atk": 26,
        "moves": [
            {"name": "Gust Strike", "damage": 22},
            {"name": "Cyclone Slash", "damage": 35},
            {"name": "Aerial Smash", "damage": 28, "effect": "STUN"},
            {"name": "Hurricane Blast", "damage": 55, "one_time": True},
        ],
    },
    {
        "name": "Windrazor",
        "element": "Wind",
        "hp": 180,
        "atk": 24,
        "moves": [
            {"name": "Blade Gust", "damage": 20},
            {"name": "Razor Wind", "damage": 32},
            {"name": "Tempest Claw", "damage": 26, "effect": "STUN"},
            {"name": "Vortex Rend", "damage": 52, "one_time": True},
        ],
    },
]

STRONG_AGAINST = {
    "Water": "Fire",
    "Fire": "Earth",
    "Earth": "Wind",
    "Wind": "Water",
}


def send_line(sock: socket.socket, message: str) -> None:
    sock.sendall((message + "\n").encode("utf-8"))


def recv_line(sock: socket.socket, buffers: dict) -> str:
    if sock not in buffers:
        buffers[sock] = b""

    while b"\n" not in buffers[sock]:
        chunk = sock.recv(1024)
        if not chunk:
            raise ConnectionError("Client disconnected")
        buffers[sock] += chunk

    line, buffers[sock] = buffers[sock].split(b"\n", 1)
    return line.decode("utf-8").strip()


@dataclass
class PlayerState:
    sock: socket.socket
    label: str
    beast: Dict = field(default_factory=dict)
    current_hp: int = 0
    max_hp: int = 0
    last_move_used: Optional[int] = None
    move4_used: bool = False
    active_effect: Optional[str] = None  # "BURN", "STUN", or None

    @property
    def beast_name(self) -> str:
        return self.beast["name"]

    @property
    def element(self) -> str:
        return self.beast["element"]


def multiplier(attacker_element: str, defender_element: str) -> float:
    if STRONG_AGAINST.get(attacker_element) == defender_element:
        return 1.5
    if STRONG_AGAINST.get(defender_element) == attacker_element:
        return 0.5
    return 1.0


def assign_beasts() -> Tuple[Dict, Dict]:
    return random.sample(BEASTS, 2)


def send_assign(player: PlayerState) -> None:
    beast = player.beast
    parts = ["ASSIGN", beast["name"], beast["element"], str(beast["hp"]), str(beast["atk"])]
    for idx, move in enumerate(beast["moves"], start=1):
        parts.append(f"M{idx}:{move['name']}:{move['damage']}")
    send_line(player.sock, "|".join(parts))


def send_update(p1: PlayerState, p2: PlayerState) -> None:
    effect1 = p1.active_effect or "NONE"
    effect2 = p2.active_effect or "NONE"
    send_line(p1.sock, f"UPDATE|{p1.current_hp}|{p2.current_hp}|{effect1}|{effect2}")
    send_line(p2.sock, f"UPDATE|{p2.current_hp}|{p1.current_hp}|{effect2}|{effect1}")


def safe_send(sock: socket.socket, message: str) -> bool:
    try:
        send_line(sock, message)
        return True
    except Exception:
        return False


def handle_disconnect(leaver: PlayerState, other: PlayerState) -> None:
    print(f"{leaver.label} disconnected.")
    safe_send(other.sock, "OPPONENT_LEFT")
    try:
        leaver.sock.close()
    except Exception:
        pass
    try:
        other.sock.close()
    except Exception:
        pass


def start_round(p1: PlayerState, p2: PlayerState) -> None:
    beast1, beast2 = assign_beasts()
    p1.beast = beast1
    p2.beast = beast2

    for p in (p1, p2):
        p.current_hp = p.beast["hp"]
        p.max_hp = p.beast["hp"]
        p.last_move_used = None
        p.move4_used = False
        p.active_effect = None

    send_assign(p1)
    send_assign(p2)
    send_line(p1.sock, f"OPPONENT|{p2.beast_name}|{p2.element}")
    send_line(p2.sock, f"OPPONENT|{p1.beast_name}|{p1.element}")
    send_update(p1, p2)


def apply_start_of_turn_effect(current: PlayerState, opponent: PlayerState) -> bool:
    if current.active_effect == "BURN":
        current.current_hp = max(0, current.current_hp - 10)
        send_line(current.sock, "EFFECT|BURN|10")
        send_line(opponent.sock, "EFFECT|BURN|10")
        current.active_effect = None
        send_update(current, opponent)
        if current.current_hp <= 0:
            return False

    if current.active_effect == "STUN":
        send_line(current.sock, "EFFECT|STUN")
        send_line(opponent.sock, "EFFECT|STUN")
        current.active_effect = None
        return True

    return False


def process_move(attacker: PlayerState, defender: PlayerState, move_num: int) -> None:
    move = attacker.beast["moves"][move_num - 1]

    raw_damage = move["damage"]
    mult = multiplier(attacker.element, defender.element)
    damage = int(round(raw_damage * mult))
    defender.current_hp = max(0, defender.current_hp - damage)

    effect = move.get("effect")

    if effect == "HEAL":
        old_hp = attacker.current_hp
        attacker.current_hp = min(attacker.max_hp, attacker.current_hp + 20)
        healed = attacker.current_hp - old_hp
        send_line(attacker.sock, f"EFFECT|HEAL|{healed}")
        send_line(defender.sock, f"EFFECT|HEAL|{healed}")

    elif effect == "BURN":
        if random.random() < 0.33:
            defender.active_effect = "BURN"
            send_line(attacker.sock, "EFFECT|BURN|10")
            send_line(defender.sock, "EFFECT|BURN|10")

    elif effect == "STUN":
        if random.random() < 0.33:
            defender.active_effect = "STUN"
            send_line(attacker.sock, "EFFECT|STUN")
            send_line(defender.sock, "EFFECT|STUN")

    attacker.last_move_used = move_num
    if move_num == 4:
        attacker.move4_used = True

    send_update(attacker, defender)


def get_valid_attack(player: PlayerState, opponent: PlayerState, buffers: dict) -> int:
    while True:
        send_line(player.sock, "YOUR_TURN")
        send_line(opponent.sock, "WAIT")

        msg = recv_line(player.sock, buffers)

        if not msg.startswith("ATTACK|"):
            send_line(player.sock, "INVALID|format")
            continue

        parts = msg.split("|")
        if len(parts) != 2 or not parts[1].isdigit():
            send_line(player.sock, "INVALID|format")
            continue

        move_num = int(parts[1])
        if move_num not in (1, 2, 3, 4):
            send_line(player.sock, "INVALID|move")
            continue

        if player.last_move_used == move_num:
            send_line(player.sock, "INVALID|cooldown")
            continue

        if move_num == 4 and player.move4_used:
            send_line(player.sock, "INVALID|used")
            continue

        return move_num


def play_match(p1: PlayerState, p2: PlayerState) -> None:
    scores = {p1.label: 0, p2.label: 0}
    round_num = 1
    first_player = p1
    buffers = {}

    while round_num <= 3 and max(scores.values()) < 2:
        print(f"\n--- ROUND {round_num} ---")
        start_round(p1, p2)

        active = first_player
        waiting = p2 if active is p1 else p1

        while p1.current_hp > 0 and p2.current_hp > 0:
            skipped = apply_start_of_turn_effect(active, waiting)
            if active.current_hp <= 0:
                break

            if skipped:
                send_update(p1, p2)
                active, waiting = waiting, active
                continue

            try:
                move_num = get_valid_attack(active, waiting, buffers)
            except Exception:
                handle_disconnect(active, waiting)
                return

            process_move(active, waiting, move_num)

            if waiting.current_hp <= 0:
                break

            active, waiting = waiting, active

        winner = p1 if p1.current_hp > 0 else p2
        loser = p2 if winner is p1 else p1
        scores[winner.label] += 1

        send_line(winner.sock, f"ROUND_END|WIN|{scores[winner.label]}-{scores[loser.label]}")
        send_line(loser.sock, f"ROUND_END|LOSE|{scores[loser.label]}-{scores[winner.label]}")

        first_player = winner
        round_num += 1

    if scores[p1.label] > scores[p2.label]:
        send_line(p1.sock, "GAME_END|WIN")
        send_line(p2.sock, "GAME_END|LOSE")
    else:
        send_line(p2.sock, "GAME_END|WIN")
        send_line(p1.sock, "GAME_END|LOSE")

    p1.sock.close()
    p2.sock.close()


def main() -> None:
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((HOST, PORT))
    server.listen(2)

    print(f"Server listening on {HOST}:{PORT}")
    print("Waiting for Player 1...")
    sock1, addr1 = server.accept()
    print(f"Player 1 connected from {addr1}")

    print("Waiting for Player 2...")
    sock2, addr2 = server.accept()
    print(f"Player 2 connected from {addr2}")

    p1 = PlayerState(sock=sock1, label="P1")
    p2 = PlayerState(sock=sock2, label="P2")

    try:
        play_match(p1, p2)
    finally:
        server.close()
        print("Server closed.")


if __name__ == "__main__":
    main()