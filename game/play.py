"""Process one Connect Four move coming from a GitHub issue and refresh the README.

Usage: python game/play.py <reply_file>
Env:   ISSUE_TITLE  (e.g. "c4|drop|4")
       ISSUE_AUTHOR (GitHub login of the player)
"""
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import connect4 as c4

REPO = "dacos-tadev/dacos-tadev"
ROOT = Path(__file__).resolve().parent.parent
STATE_FILE = ROOT / "game" / "state.json"
STATS_FILE = ROOT / "game" / "stats.json"
README_FILE = ROOT / "README.md"
START_MARK = "<!-- CONNECT4:START -->"
END_MARK = "<!-- CONNECT4:END -->"
AI_DEPTH = 5

TITLE_RE = re.compile(r"^c4\|drop\|([1-7])$")
LOGIN_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")
PIECES = {c4.EMPTY: "⚪", c4.HUMAN: "🔴", c4.AI: "🟡"}


def load_json(path: Path, default: dict) -> dict:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def default_state() -> dict:
    return {"game": 1, "board": c4.new_board(), "moves": [], "last_result": None}


def default_stats() -> dict:
    return {
        "total_moves": 0,
        "games_played": 0,
        "human_wins": 0,
        "ai_wins": 0,
        "draws": 0,
        "shortest_human_win": None,
        "players": {},
        "recent": [],
    }


def move_link(col: int) -> str:
    title = quote(f"c4|drop|{col + 1}")
    body = quote("Just click **Create** — no need to write anything. Your move is processed in ~30 s.")
    return f"https://github.com/{REPO}/issues/new?title={title}&body={body}"


def finish_game(state: dict, stats: dict, winner: str, player: str) -> None:
    moves_in_game = len(state["moves"])
    stats["games_played"] += 1
    if winner == "human":
        stats["human_wins"] += 1
        stats["players"][player]["wins"] += 1
        best = stats["shortest_human_win"]
        if best is None or moves_in_game < best:
            stats["shortest_human_win"] = moves_in_game
    elif winner == "ai":
        stats["ai_wins"] += 1
    else:
        stats["draws"] += 1
    state["last_result"] = {
        "game": state["game"],
        "winner": winner,
        "player": player,
        "moves": moves_in_game,
    }
    state["game"] += 1
    state["board"] = c4.new_board()
    state["moves"] = []


def apply_move(state: dict, stats: dict, player: str, col: int) -> str:
    """Mutates state/stats. Returns the reply text for the issue."""
    board = state["board"]
    c4.drop(board, col, c4.HUMAN)
    turn = {"player": player, "col": col + 1, "ai_col": None}
    state["moves"].append(turn)

    stats["total_moves"] += 1
    player_stats = stats["players"].setdefault(player, {"moves": 0, "wins": 0})
    player_stats["moves"] += 1
    today = datetime.now(timezone.utc).date().isoformat()
    stats["recent"] = [{"player": player, "col": col + 1, "game": state["game"], "date": today}] + stats["recent"][:4]

    game_no = state["game"]
    if c4.is_winner(board, c4.HUMAN):
        finish_game(state, stats, "human", player)
        return f"🏆 **You beat my AI!** Your 🔴 in column {col + 1} won game {game_no}. You're on the leaderboard now. A new game has started."
    if c4.is_full(board):
        finish_game(state, stats, "draw", player)
        return f"🤝 Column {col + 1} filled the board — game {game_no} is a draw. A new game has started."

    ai_col = c4.best_move(board, depth=AI_DEPTH)
    c4.drop(board, ai_col, c4.AI)
    turn["ai_col"] = ai_col + 1
    if c4.is_winner(board, c4.AI):
        finish_game(state, stats, "ai", player)
        return f"You played column {col + 1}, but my AI answered in column {ai_col + 1} and **won game {game_no}** 🤖. A new game has started — revenge?"
    if c4.is_full(board):
        finish_game(state, stats, "draw", player)
        return f"🤝 Game {game_no} ends in a draw. A new game has started."
    return f"✅ You dropped 🔴 in column {col + 1}. My AI answered with 🟡 in column {ai_col + 1}. Your move again!"


def render(state: dict, stats: dict) -> str:
    board = state["board"]
    open_cols = c4.valid_columns(board)
    header = " | ".join(f"[**{c + 1}**]({move_link(c)})" if c in open_cols else "🚫" for c in range(c4.COLS))
    rows = "\n".join("| " + " | ".join(PIECES[cell] for cell in row) + " |" for row in board)

    lines = [
        START_MARK,
        "### 🎮 Connect Four — can you beat my AI?",
        "",
        "Click a column number to drop a 🔴. A **GitHub Action** runs my Python engine, a **minimax AI with "
        f"alpha-beta pruning** (depth {AI_DEPTH}) answers with 🟡, and this README rewrites itself in ~30 seconds. "
        "Anyone can play — every move counts for the community.",
        "",
        f"**Game {state['game']}** · Moves this game: **{len(state['moves'])}** · It's your turn 🔴",
        "",
        "| " + header + " |",
        "|" + ":-:|" * c4.COLS,
        rows,
        "",
    ]

    last = state["last_result"]
    if last:
        outcome = {"human": f"🏆 won by [@{last['player']}](https://github.com/{last['player']})",
                   "ai": "🤖 won by the AI", "draw": "🤝 draw"}[last["winner"]]
        lines += [f"<sub>Last game {last['game']}: {outcome} in {last['moves']} moves.</sub>", ""]

    played = stats["games_played"]
    ai_rate = f"{round(100 * stats['ai_wins'] / played)}%" if played else "—"
    shortest = f"{stats['shortest_human_win']} moves" if stats["shortest_human_win"] else "—"
    lines += [
        "#### 📊 Game stats",
        "",
        "| 🕹️ Total moves | 🏁 Games | 🧑 Human wins | 🤖 AI wins | 🤝 Draws | 🎯 AI win rate | ⚡ Fastest human win | 👥 Players |",
        "|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|",
        f"| {stats['total_moves']} | {played} | {stats['human_wins']} | {stats['ai_wins']} | {stats['draws']} "
        f"| {ai_rate} | {shortest} | {len(stats['players'])} |",
        "",
    ]

    ranking = sorted(stats["players"].items(), key=lambda kv: (-kv[1]["wins"], -kv[1]["moves"], kv[0]))[:5]
    if ranking:
        medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣"]
        lines += ["<table><tr><td valign=\"top\">", "", "**🏆 Leaderboard**", "",
                  "| | Player | Wins | Moves |", "|:-:|:--|:-:|:-:|"]
        lines += [f"| {medals[i]} | [@{name}](https://github.com/{name}) | {p['wins']} | {p['moves']} |"
                  for i, (name, p) in enumerate(ranking)]
        lines += ["", "</td><td valign=\"top\">", "", "**🕒 Last moves**", "",
                  "| Player | Column | Game | Date |", "|:--|:-:|:-:|:-:|"]
        lines += [f"| [@{m['player']}](https://github.com/{m['player']}) | {m['col']} | {m['game']} | {m['date']} |"
                  for m in stats["recent"]]
        lines += ["", "</td></tr></table>", ""]

    lines.append(END_MARK)
    return "\n".join(lines)


def update_readme(section: str) -> None:
    text = README_FILE.read_text(encoding="utf-8")
    start, end = text.find(START_MARK), text.find(END_MARK)
    if start == -1 or end == -1:
        raise RuntimeError("Connect Four markers not found in README.md")
    README_FILE.write_text(text[:start] + section + text[end + len(END_MARK):], encoding="utf-8")


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    reply_file = Path(sys.argv[1])
    title = os.environ.get("ISSUE_TITLE", "").strip()
    player = os.environ.get("ISSUE_AUTHOR", "").strip()

    state = load_json(STATE_FILE, default_state())
    stats = load_json(STATS_FILE, default_stats())
    match = TITLE_RE.match(title)

    if not LOGIN_RE.match(player):
        reply = "⚠️ Could not read your GitHub username, move ignored."
    elif not match:
        reply = f"⚠️ Unknown move. Use the column links in the [profile README](https://github.com/{REPO})."
    elif int(match.group(1)) - 1 not in c4.valid_columns(state["board"]):
        reply = f"⚠️ Column {match.group(1)} is full — pick another one from the [profile](https://github.com/{REPO})."
    else:
        reply = apply_move(state, stats, player, int(match.group(1)) - 1)
        save_json(STATE_FILE, state)
        save_json(STATS_FILE, stats)
        update_readme(render(state, stats))

    reply_file.write_text(reply + f"\n\n👉 [Back to the board](https://github.com/{REPO})\n", encoding="utf-8")
    print(reply)
    return 0


if __name__ == "__main__":
    sys.exit(main())
