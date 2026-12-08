"""Connect Four engine + negamax AI with alpha-beta pruning (stdlib only)."""
import random

ROWS = 6
COLS = 7
EMPTY = 0
HUMAN = 1
AI = 2
WIN_SCORE = 1_000_000

Board = list[list[int]]


def new_board() -> Board:
    return [[EMPTY] * COLS for _ in range(ROWS)]


def valid_columns(board: Board) -> list[int]:
    return [c for c in range(COLS) if board[0][c] == EMPTY]


def drop(board: Board, col: int, piece: int) -> int:
    """Drop a piece in `col` (0-based). Returns the row it landed on."""
    if col not in valid_columns(board):
        raise ValueError(f"Column {col + 1} is full or out of range")
    for row in range(ROWS - 1, -1, -1):
        if board[row][col] == EMPTY:
            board[row][col] = piece
            return row
    raise AssertionError("unreachable: column checked as not full")


def undo(board: Board, col: int) -> None:
    for row in range(ROWS):
        if board[row][col] != EMPTY:
            board[row][col] = EMPTY
            return


def is_winner(board: Board, piece: int) -> bool:
    for r in range(ROWS):
        for c in range(COLS):
            if board[r][c] != piece:
                continue
            for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                end_r, end_c = r + 3 * dr, c + 3 * dc
                if 0 <= end_r < ROWS and 0 <= end_c < COLS and all(
                    board[r + i * dr][c + i * dc] == piece for i in range(4)
                ):
                    return True
    return False


def is_full(board: Board) -> bool:
    return not valid_columns(board)


def _score_window(window: list[int], piece: int) -> int:
    opponent = HUMAN if piece == AI else AI
    mine = window.count(piece)
    empty = window.count(EMPTY)
    if mine == 3 and empty == 1:
        return 5
    if mine == 2 and empty == 2:
        return 2
    if window.count(opponent) == 3 and empty == 1:
        return -4
    return 0


def evaluate(board: Board, piece: int) -> int:
    """Static heuristic from `piece`'s point of view."""
    score = 3 * [board[r][COLS // 2] for r in range(ROWS)].count(piece)
    for r in range(ROWS):
        for c in range(COLS):
            for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                end_r, end_c = r + 3 * dr, c + 3 * dc
                if 0 <= end_r < ROWS and 0 <= end_c < COLS:
                    window = [board[r + i * dr][c + i * dc] for i in range(4)]
                    score += _score_window(window, piece)
    return score


def _negamax(board: Board, depth: int, alpha: int, beta: int, piece: int) -> int:
    opponent = HUMAN if piece == AI else AI
    if is_winner(board, opponent):
        return -WIN_SCORE - depth  # prefer faster wins / slower losses
    if is_full(board):
        return 0
    if depth == 0:
        return evaluate(board, piece)
    best = -WIN_SCORE * 2
    for col in sorted(valid_columns(board), key=lambda c: abs(c - COLS // 2)):
        drop(board, col, piece)
        score = -_negamax(board, depth - 1, -beta, -alpha, opponent)
        undo(board, col)
        best = max(best, score)
        alpha = max(alpha, score)
        if alpha >= beta:
            break
    return best


def best_move(board: Board, depth: int = 5, rng: random.Random | None = None) -> int:
    """Return the AI's chosen column (0-based). Ties are broken randomly."""
    rng = rng or random.Random()
    scores: dict[int, int] = {}
    for col in valid_columns(board):
        drop(board, col, AI)
        scores[col] = -_negamax(board, depth - 1, -WIN_SCORE * 2, WIN_SCORE * 2, HUMAN)
        undo(board, col)
    if not scores:
        raise ValueError("No valid moves left")
    top = max(scores.values())
    return rng.choice([c for c, s in scores.items() if s == top])
