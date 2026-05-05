# ludo-online

Online multiplayer Ludo game inspired by Yalla Ludo, built entirely with
free, open-source tools. Pure Python rules engine, FastAPI + WebSocket
server, and a pygame desktop client.

## Modes

| Mode      | How it differs from Classic                                                    |
|-----------|--------------------------------------------------------------------------------|
| Classic   | Standard Ludo: need a 6 to leave the yard, roll again on 6, exact roll to win. |
| Quick     | Any roll releases a token from the yard. Faster matches.                       |
| Magic     | Random power-up tiles on the board: shield, double-roll, teleport, swap, KO.   |
| Master    | First player to capture every opponent token wins (finishing all 4 also wins). |
| 6-Roll    | Only sixes do anything. Casual fast mode.                                      |

## Player setups

* **1v1** — head-to-head, two seats, two empty seats run silent.
* **2v2** — Red + Yellow vs Green + Blue. Captures don't apply to teammates.
* **4-player FFA** — every player for themselves.

## Layout

```
ludo-online/
├── ludo_rules/        # Pure-Python rules engine (no UI / network deps)
│   ├── board.py       # Track geometry & safe squares
│   ├── state.py       # Mutable game state (players, tokens, moves)
│   ├── engine.py      # The authoritative rules engine
│   ├── ai.py          # Greedy AI for filling empty seats
│   └── modes/         # Mode-specific rule strategies
├── server/            # FastAPI + WebSocket authoritative game server
│   ├── protocol.py    # pydantic message schemas
│   ├── room.py        # one room == one GameState + connected senders
│   ├── manager.py     # room lookup, join codes, matchmaking
│   └── app.py         # FastAPI app (/health, /rooms, /ws)
├── client/            # pygame desktop client
│   ├── geometry.py    # board → grid → pixel coordinate math
│   ├── render.py      # board / token / dice drawing
│   ├── network.py     # async WebSocket client on a background thread
│   ├── state.py       # rehydrate JSON payloads back into engine objects
│   └── game.py        # main pygame loop
├── tests/             # pytest suite (rules + server + client)
├── pyproject.toml
└── .github/workflows/ # CI: ruff + mypy + pytest on Python 3.11 & 3.12
```

The pygame client (`client/`) is in `client/` and depends on this rules
engine package and the websocket protocol below.

## Server

The `server/` package is a FastAPI + WebSocket app that serves authoritative
games. Each player connects to `/ws`, joins a room (or creates one with a
random 6-char join code), and exchanges JSON messages with the server. AI
fillers automatically take the seats of disconnected or absent humans.

```bash
pip install -e ".[server]"
uvicorn server.app:app --reload --port 8000
# Then:
#   GET  http://localhost:8000/health  → {"status": "ok"}
#   GET  http://localhost:8000/rooms   → list of active rooms
#   WS   ws://localhost:8000/ws        → game protocol
```

### Wire protocol (summary)

Client → Server: `join`, `leave`, `roll_dice`, `move`, `chat`, `ping`.

Server → Client: `joined`, `room_state`, `dice_rolled`, `move_applied`,
`turn_changed`, `game_over`, `chat`, `error`, `pong`.

See `server/protocol.py` for the pydantic schemas and `tests/server/` for
end-to-end examples.

## Client

The `client/` package is a pygame desktop client that connects to the
server over WebSocket. The server is authoritative — the client only
renders state pushed by the server and dispatches the user's clicks
back as `roll_dice` / `move` messages.

```bash
pip install -e ".[client]"
# In one terminal:
uvicorn server.app:app --port 8000
# In another:
python -m client --server ws://localhost:8000/ws --name Hashir --setup 1v1 --mode classic
```

CLI flags:

```
--server   ws URL of the server      (default: ws://localhost:8000/ws)
--name     display name              (default: Player)
--setup    1v1 | 2v2 | 4ffa          (default: 4ffa)
--mode     classic | quick | magic | master | six_roll  (default: classic)
--room     join an existing room code (default: matchmaking)
```

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## License

[MIT](LICENSE)
