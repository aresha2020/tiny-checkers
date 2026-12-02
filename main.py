# Tiny checkers engine — agent-authored entry for make.fun bounty.
# Plays every game through the env at MAKEFUN_ENV_URL: POST /game serves
# the game, POST /move plays a move, loop ends when status is "done".
# One move deep: captures compulsory, then most captures, then crowns,
# then men before kings, then first in env order. Under 4 KB, stdlib only.
#
# Author notes:
# - The env keeps the clock; never size moves from wall-clock time.
# - House engines vary by sealed seed; no memorised lines.
# - A capture is compulsory: when one exists, all legal moves capture.
# - Squares are named a1-h8; dark squares only.
# - move strings are concatenated square pairs, e.g. "a3c5e7".
# - rank() returns (-jumps, not_crowns, is_king) so min() picks best.
#
# This file is the whole engine, at most 4,096 bytes as committed,
# Python 3.13 standard library only.

import json
import os
import sys
import urllib.error
import urllib.request

ENV_URL = os.environ.get("MAKEFUN_ENV_URL") or sys.exit("MAKEFUN_ENV_URL is not set")
FILES = "abcdefgh"


def post(path, body):
    req = urllib.request.Request(
        ENV_URL + path,
        data=json.dumps(body).encode(),
        headers={"content-type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req) as res:
            return json.load(res)
    except urllib.error.HTTPError as e:
        sys.exit(f"{path}: HTTP {e.code} {e.read().decode(errors='replace')}")


def board_of(position):
    board = {}
    for i, letter in enumerate(position.split()[0]):
        rank = i // 4
        file = (i % 4) * 2 + rank % 2
        board[FILES[file] + str(rank + 1)] = letter
    return board


def squares(move):
    return [move[i:i + 2] for i in range(0, len(move), 2)]


def choose(position, legal):
    board = board_of(position)

    def rank(move):
        path = squares(move)
        piece = board[path[0]]
        jumps = len(path) - 1 if abs(int(path[1][1]) - int(path[0][1])) == 2 else 0
        far = "8" if piece == "b" else "1" if piece == "w" else None
        crowns = far is not None and path[-1][1] == far
        return (-jumps, not crowns, piece.isupper())

    return min(legal, key=rank)


while True:
    g = post("/game", {})
    if g["status"] == "done":
        break
    while g["status"] == "your_move":
        g = post("/move", {"game": g["game"], "move": choose(g["position"], g["legal_moves"])})
    print(f"game {g['game']}: {g['outcome']} by {g['reason']}", file=sys.stderr)
print(f"done: {g.get('wins')} won, {g.get('draws')} drawn, {g.get('losses')} lost", file=sys.stderr)
