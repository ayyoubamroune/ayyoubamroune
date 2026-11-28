import json
import os
import re
from pathlib import Path
from urllib.parse import quote

REPO = "ayyoubamroune/ayyoubamroune"
STATE_FILE = Path("game_state.json")
README_FILE = Path("README.md")

ROWS, COLS = 6, 7
EMPTY, RED, YELLOW = 0, 1, 2
TOKENS = {EMPTY: "⚪", RED: "🔴", YELLOW: "🟡"}
NUMBERS = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣"]


def new_state() -> dict:
    return {
        "board": [[EMPTY] * COLS for _ in range(ROWS)],
        "turn": RED,
        "winner": None,
        "moves": 0,
        "last_player": None,
        "status": "Game on! Click any column below to drop your disc.",
    }


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return new_state()


def check_winner(board: list[list[int]], player: int) -> bool:
    for r in range(ROWS):
        for c in range(COLS):
            if c + 3 < COLS and all(board[r][c + i] == player for i in range(4)):
                return True
            if r + 3 < ROWS and all(board[r + i][c] == player for i in range(4)):
                return True
            if r + 3 < ROWS and c + 3 < COLS and all(board[r + i][c + i] == player for i in range(4)):
                return True
            if r - 3 >= 0 and c + 3 < COLS and all(board[r - i][c + i] == player for i in range(4)):
                return True
    return False


def issue_url(title: str, body: str) -> str:
    return f"https://github.com/{REPO}/issues/new?title={quote(title)}&body={quote(body)}"


def render_markdown(state: dict) -> str:
    board = state["board"]
    headers = []
    for col in range(COLS):
        if state["winner"] is None and board[0][col] == EMPTY:
            url = issue_url(
                f"connect4|move|{col + 1}",
                f"Click 'Submit new issue' below to drop your disc in Column {col + 1}!",
            )
            headers.append(f"[{NUMBERS[col]}]({url})")
        else:
            headers.append(NUMBERS[col])

    lines = [
        "<!-- CONNECT4:START -->",
        "### 🎮 Community Connect 4",
        "",
        f"**Status:** {state['status']}",
    ]

    if state["winner"] is None:
        lines.append(f"**Next Turn:** {TOKENS[state['turn']]} • **Moves Played:** {state['moves']}")
    else:
        reset_url = issue_url(
            "connect4|reset",
            "Click 'Submit new issue' below to start a fresh Connect 4 board!",
        )
        lines.append(f"🔄 **[Click here to start a new game]({reset_url})**")

    lines.extend([
        "",
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join([":---:"] * COLS) + " |",
    ])

    for row in board:
        lines.append("| " + " | ".join(TOKENS[cell] for cell in row) + " |")

    lines.extend(["", "<!-- CONNECT4:END -->"])
    return "\n".join(lines)


def main() -> None:
    title = os.environ.get("ISSUE_TITLE", "").strip()
    player = os.environ.get("PLAYER", "anonymous").strip()
    parts = title.split("|")

    state = load_state()

    if len(parts) >= 2 and parts[1] == "reset":
        state = new_state()
        state["status"] = f"Board reset by **@{player}**. {TOKENS[RED]} goes first!"
    elif len(parts) == 3 and parts[1] == "move" and parts[2].isdigit():
        col = int(parts[2]) - 1
        if state["winner"] is not None:
            state["status"] = "This match is over. Start a new game below!"
        elif not (0 <= col < COLS) or state["board"][0][col] != EMPTY:
            state["status"] = f"Column {col + 1} is full—@{player}, pick another column!"
        else:
            for r in range(ROWS - 1, -1, -1):
                if state["board"][r][col] == EMPTY:
                    state["board"][r][col] = state["turn"]
                    break

            state["moves"] += 1
            state["last_player"] = player
            current = state["turn"]

            if check_winner(state["board"], current):
                state["winner"] = current
                state["status"] = f"🎉 {TOKENS[current]} **@{player}** connected 4 and won in {state['moves']} moves!"
            elif state["moves"] == ROWS * COLS:
                state["winner"] = "draw"
                state["status"] = f"🤝 It's a draw! Final move by **@{player}**."
            else:
                state["turn"] = YELLOW if current == RED else RED
                state["status"] = f"**@{player}** dropped {TOKENS[current]} in Column {col + 1}."

    STATE_FILE.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

    readme = README_FILE.read_text(encoding="utf-8")
    updated = re.sub(
        r"<!-- CONNECT4:START -->.*?<!-- CONNECT4:END -->",
        render_markdown(state),
        readme,
        flags=re.DOTALL,
    )
    README_FILE.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()
