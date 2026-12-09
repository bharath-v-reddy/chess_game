import chess


def create_board():
    """Create a new chess board."""
    return chess.Board()


def get_legal_moves(board, from_square=None):
    """Return legal moves (UCI), optionally only those from one square."""
    return [
        move.uci()
        for move in board.legal_moves
        if from_square is None or move.from_square == from_square
    ]


def make_player_move(board, from_square, to_square):
    """Validate and make the human player's (White) move.

    Returns (uci, san). Raises ValueError for illegal moves.
    """
    if board.is_game_over():
        raise ValueError("The game is over.")

    if board.turn != chess.WHITE:
        raise ValueError("It is not your turn.")

    start = chess.parse_square(from_square)
    end = chess.parse_square(to_square)

    possible_moves = [
        move
        for move in board.legal_moves
        if move.from_square == start and move.to_square == end
    ]

    if not possible_moves:
        raise ValueError("Illegal move.")

    # Promote pawns to a queen automatically.
    move = next(
        (m for m in possible_moves if m.promotion == chess.QUEEN),
        possible_moves[0],
    )

    san = board.san(move)  # must be computed BEFORE pushing the move
    uci = move.uci()

    board.push(move)

    return uci, san


def get_game_status(board):
    """Return a human-readable game status."""
    if board.is_checkmate():
        winner = "Black" if board.turn == chess.WHITE else "White"
        return f"Checkmate! {winner} wins."

    if board.is_stalemate():
        return "Draw by stalemate."

    if board.is_insufficient_material():
        return "Draw due to insufficient material."

    if board.is_seventyfive_moves():
        return "Draw by the 75-move rule."

    if board.is_fivefold_repetition():
        return "Draw by fivefold repetition."

    player = "White" if board.turn == chess.WHITE else "Black"

    if board.is_check():
        return f"{player} is in check!"

    return f"{player}'s turn."


def get_move_history(board):
    """Return the moves in standard algebraic notation, one row per move number."""
    replay_board = chess.Board()
    history = []

    for move in board.move_stack:
        move_number = replay_board.fullmove_number
        san = replay_board.san(move)

        if replay_board.turn == chess.WHITE:
            history.append({"Move": move_number, "White": san, "Black": ""})
        else:
            history[-1]["Black"] = san

        replay_board.push(move)

    return history
