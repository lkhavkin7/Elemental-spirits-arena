import socket

PORT = 5000
SERVER_IP = input("Enter server IP address: ").strip()
BUFFER = b""


def recv_line(sock: socket.socket) -> str:
    global BUFFER
    while b"\n" not in BUFFER:
        chunk = sock.recv(1024)
        if not chunk:
            raise ConnectionError("Server disconnected")
        BUFFER += chunk
    line, BUFFER = BUFFER.split(b"\n", 1)
    return line.decode("utf-8").strip()


def send_line(sock: socket.socket, message: str) -> None:
    sock.sendall((message + "\n").encode("utf-8"))


def print_divider(title: str) -> None:
    print(f"\n{'=' * 8} {title} {'=' * 8}")


def print_assign(parts):
    print_divider("YOUR BEAST")
    print(f"Name: {parts[1]}")
    print(f"Element: {parts[2]}")
    print(f"HP: {parts[3]}")
    print(f"ATK: {parts[4]}")
    print("Moves:")
    for move in parts[5:]:
        label, name, damage = move.split(":")
        print(f"  {label[-1]}. {name} ({damage})")


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((SERVER_IP, PORT))
    print("Connected to server.")

    try:
        while True:
            msg = recv_line(sock)
            parts = msg.split("|")
            cmd = parts[0]

            if cmd == "ASSIGN":
                print_assign(parts)

            elif cmd == "OPPONENT":
                print_divider("OPPONENT")
                print(f"Name: {parts[1]}")
                print(f"Element: {parts[2]}")

            elif cmd == "YOUR_TURN":
                print_divider("YOUR TURN")
                while True:
                    choice = input("Choose move (1-4): ").strip()
                    if choice in {"1", "2", "3", "4"}:
                        send_line(sock, f"ATTACK|{choice}")
                        break
                    print("Invalid input. Enter 1, 2, 3, or 4.")

            elif cmd == "WAIT":
                print("\nWaiting for opponent...")

            elif cmd == "UPDATE":
                print_divider("UPDATE")
                print(f"Your HP: {parts[1]}")
                print(f"Opponent HP: {parts[2]}")
                print(f"Your effect: {parts[3]}")
                print(f"Opponent effect: {parts[4]}")

            elif cmd == "EFFECT":
                print_divider("EFFECT")
                if len(parts) == 3:
                    effect = parts[1]
                    value = parts[2]
                    if effect == "BURN":
                        print(f"Burn triggered: {value} damage.")
                    elif effect == "HEAL":
                        print(f"Heal triggered: +{value} HP.")
                    else:
                        print(f"{effect}: {value}")
                else:
                    print(parts[1])

            elif cmd == "INVALID":
                reason = parts[1]
                print_divider("INVALID MOVE")
                if reason == "cooldown":
                    print("You cannot use the same move twice in a row.")
                elif reason == "used":
                    print("Move 4 has already been used this round.")
                elif reason == "move":
                    print("That move number is invalid.")
                else:
                    print("Invalid message format. Try again.")

            elif cmd == "ROUND_END":
                print_divider("ROUND END")
                result = parts[1]
                score = parts[2]
                print(f"Round result: {result}")
                print(f"Current score: {score}")

            elif cmd == "GAME_END":
                print_divider("GAME OVER")
                result = parts[1]
                if result == "WIN":
                    print("Congratulations! You won the match.")
                else:
                    print("You lost the match.")
                break

            elif cmd == "OPPONENT_LEFT":
                print_divider("MATCH ENDED")
                print("Opponent disconnected. Match ended.")
                break

            else:
                print(f"\nUnknown message from server: {msg}")

    except Exception as e:
        print(f"\nConnection closed: {e}")
    finally:
        sock.close()


if __name__ == "__main__":
    main()