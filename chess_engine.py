
import chess


def create_board():
    """Create a new chess board."""
    return chess.Board()


def get_legal_moves(board, from_square=None):
    """Get all legal moves or moves from a selected square."""
    moves = []

    for move in board.legal_moves:
        if from_square is None or move.from_square == from_square:
            moves.append(move.uci())

    return moves


def make_player_move(board, from_square, to_square):
    """Validate and make a move for White."""

    if board.turn != chess.WHITE:
        raise ValueError("It is not your turn.")

    start = chess.parse_square(from_square)
    end = chess.parse_square(to_square)

    possible_moves = [
        move for move in board.legal_moves
        if move.from_square == start
        and move.to_square == end
    ]

    if not possible_moves:
        raise ValueError("Illegal move. Select a valid destination.")

    # Automatically promote to queen.
    move = next(
        (m for m in possible_moves if m.promotion == chess.QUEEN),
        possible_moves[0]
    )

    san = board.san(move)
    uci = move.uci()

    board.push(move)

    return uci, san


def get_game_status(board):
    """Return a readable game status."""

    if board.is_checkmate():
        winner = "Black" if board.turn == chess.WHITE else "White"
        return f"Checkmate! {winner} wins."

    if board.is_stalemate():
        return "Draw by stalemate."

    if board.is_insufficient_material():
        return "Draw: insufficient material."

    if board.is_seventyfive_moves():
        return "Draw by the 75-move rule."

    if board.is_fivefold_repetition():
        return "Draw by fivefold repetition."

    if board.is_check():
        player = "White" if board.turn == chess.WHITE else "Black"
        return f"{player} is in check!"

    if board.can_claim_threefold_repetition():
        return "Threefold repetition: a draw can be claimed."

    if board.can_claim_fifty_moves():
        return "50-move rule: a draw can be claimed."

    player = "White" if board.turn == chess.WHITE else "Black"
    return f"{player}'s turn."


def get_move_history(board):
    """Convert the move stack into readable SAN notation."""

    replay_board = chess.Board()
    history = []

    for move in board.move_stack:
        move_number = replay_board.fullmove_number
        is_white = replay_board.turn == chess.WHITE

        san = replay_board.san(move)

        if is_white:
            history.append({
                "Move": move_number,
                "White": san,
                "Black": ""
            })
        else:
            history[-1]["Black"] = san

        replay_board.push(move)

    return history
