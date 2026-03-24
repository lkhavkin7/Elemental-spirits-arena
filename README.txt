Elemental Spirits Arena
Group 1

Files:
- server.py
- client.py

How to run:
1. Open one terminal and run:
   python server.py

2. Open two more terminals and run:
   python client.py

3. When asked for the server IP, enter:
   127.0.0.1

Game Rules:
- 2 players connect to one server
- each round assigns different beasts
- best of 3 rounds wins the match
- same move cannot be used twice in a row
- move 4 can only be used once per round
- Fire move 3 may Burn
- Wind move 3 may Stun
- Water move 3 heals +20 HP
- Earth move 3 has no special effect
- if one player disconnects, the other player is notified and the match ends

Tested Features:
- server starts and accepts 2 clients
- both clients receive beasts and moves
- turns alternate correctly
- HP updates after attacks
- move cooldown works
- one-time move 4 restriction works
- round end and game end messages display
- disconnect handling works