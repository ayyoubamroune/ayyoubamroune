import json
import math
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
MOVE_ORDER = [3, 2, 4, 1, 5, 0, 6]  # Center-first ordering maximizes alpha-beta pruning
SEARCH_DEPTH = 5


def new_state() -> dict:
    return {
        "board": [[EMPTY] * COLS for _ in range(ROWS)],
        "turn": RED,
        "winner": None,
        "moves": 0,
        "last_player": None,
        "status": "You are 🔴 vs. Minimax AI 🟡! Click any column below to play.",
    }


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return new_state()


def get_valid_columns(board: list[list[int]]) -> list[int]:
    return [c for c in MOVE_ORDER if board[0][c] == EMPTY]


def drop_piece(board: list[list[int]], col: int, piece: int) -> list[list[int]]:
    next_board = [row[:] for row in board]
    for r in range(ROWS - 1, -1, -1):
        if next_board[r][col] == EMPTY:
            next_board[r][col] = piece
            break
    return next_board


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


def evaluate_window(window: list[int]) -> int:
    ai_count = window.count(YELLOW)
    human_count = window.count(RED)
    empty_count = window.count(EMPTY)

    if ai_count == 4:
        return 100
    if ai_count == 3 and empty_count == 1:
        return 5
    if ai_count == 2 and empty_count == 2:
        return 2
    if human_count == 3 and empty_count == 1:
        return -4
    return 0


def score_position(board: list[list[int]]) -> int:
    score = 0

    # Favor center column control
    center_col = [board[r][COLS // 2] for r in range(ROWS)]
    score += center_col.count(YELLOW) * 3

    # Horizontal windows
    for r in range(ROWS):
        for c in range(COLS - 3):
            score += evaluate_window(board[r][c : c + 4])

    # Vertical windows
    for c in range(COLS):
        col_array = [board[r][c] for r in range(ROWS)]
        for r in range(ROWS - 3):
            score += evaluate_window(col_array[r : r + 4])

    # Positive diagonal windows
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            score += evaluate_window([board[r + i][c + i] for i in range(4)])

    # Negative diagonal windows
    for r in range(3, ROWS):
        for c in range(COLS - 3):
            score += evaluate_window([board[r - i][c + i] for i in range(4)])

    return score


def minimax(
    board: list[list[int]],
    depth: int,
    alpha: float,
    beta: float,
    maximizing_player: bool,
) -> tuple[int | None, float]:
    if check_winner(board, YELLOW):
        return None, 100_000 + depth
    if check_winner(board, RED):
        return None, -100_000 - depth

    valid_cols = get_valid_columns(board)
    if not valid_cols:
        return None, 0
    if depth == 0:
        return None, score_position(board)

    if maximizing_player:
        value = -math.inf
        best_col = valid_cols[0]
        for col in valid_cols:
            child = drop_piece(board, col, YELLOW)
            _, new_score = minimax(child, depth - 1, alpha, beta, False)
            if new_score > value:
                value = new_score
                best_col = col
            alpha = max(alpha, value)
            if alpha >= beta:
                break
        return best_col, value
    else:
        value = math.inf
        best_col = valid_cols[0]
        for col in valid_cols:
            child = drop_piece(board, col, RED)
            _, new_score = minimax(child, depth - 1, alpha, beta, True)
            if new_score < value:
                value = new_score
                best_col = col
            beta = min(beta, value)
            if alpha >= beta:
                break
        return best_col, value


def issue_url(title: str, body: str) -> str:
    return f"https://github.com/{REPO}/issues/new?title={quote(title)}&body={quote(body)}"


def render_markdown(state: dict) -> str:
    board = state["board"]
    headers = []
    for col in range(COLS):
        if state["winner"] is None and board[0][col] == EMPTY:
            url = issue_url(
                f"connect4|move|{col + 1}",
                f"Click 'Submit new issue' below to drop 🔴 in Column {col + 1} (AI 🟡 will reply automatically)!",
            )
            headers.append(f"[{NUMBERS[col]}]({url})")
        else:
            headers.append(NUMBERS[col])

    lines = [
        "<!-- CONNECT4:START -->",
        "### 🎮 Community Connect 4 (You 🔴 vs. Minimax AI 🟡)",
        "",
        f"**Status:** {state['status']}",
    ]

    if state["winner"] is None:
        lines.append(f"**Your Turn:** 🔴 • **Total Moves:** {state['moves']}")
    else:
        reset_url = issue_url(
            "connect4|reset",
            "Click 'Submit new issue' below to start a fresh game against the AI!",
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
        state["status"] = f"Board reset by **@{player}**. You are 🔴—pick a column to start!"
    elif len(parts) == 3 and parts[1] == "move" and parts[2].isdigit():
        col = int(parts[2]) - 1
        if state["winner"] is not None:
            state["status"] = "This match is over. Start a new game below!"
        elif not (0 <= col < COLS) or state["board"][0][col] != EMPTY:
            state["status"] = f"Column {col + 1} is full—@{player}, pick another column!"
        else:
            # 1. Apply visitor move (RED)
            state["board"] = drop_piece(state["board"], col, RED)
            state["moves"] += 1
            state["last_player"] = player

            if check_winner(state["board"], RED):
                state["winner"] = RED
                state["status"] = f"🎉 🔴 **@{player}** beat the Minimax AI in {state['moves']} moves!"
            elif state["moves"] == ROWS * COLS:
                state["winner"] = "draw"
                state["status"] = f"🤝 Draw! Final move played by **@{player}**."
            else:
                # 2. Compute and apply Minimax AI counter-move (YELLOW)
                ai_col, _ = minimax(state["board"], SEARCH_DEPTH, -math.inf, math.inf, True)
                if ai_col is not None:
                    state["board"] = drop_piece(state["board"], ai_col, YELLOW)
                    state["moves"] += 1

                    if check_winner(state["board"], YELLOW):
                        state["winner"] = YELLOW
                        state["status"] = (
                            f"🤖 🟡 **Minimax AI** countered in Column {ai_col + 1} and won! "
                            f"(Last challenger: **@{player}**)"
                        )
                    elif state["moves"] == ROWS * COLS:
                        state["winner"] = "draw"
                        state["status"] = f"🤝 Draw after AI played Column {ai_col + 1}!"
                    else:
                        state["status"] = (
                            f"**@{player}** dropped 🔴 in Column {col + 1} → "
                            f"🤖 AI countered with 🟡 in Column {ai_col + 1}."
                        )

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
