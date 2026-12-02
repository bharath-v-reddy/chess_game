
import re
import chess
from groq import Groq


def get_groq_move(board, api_key, model):
    """Ask Groq AI to choose a legal chess move."""

    if not api_key:
        raise ValueError("Groq API key is missing.")

    if not model:
        raise ValueError("Groq model is missing.")

    if board.turn != chess.BLACK:
        raise ValueError("It is not the AI's turn.")

    legal_moves = list(board.legal_moves)

    if not legal_moves:
        raise ValueError("No legal moves available.")

    legal_uci = [move.uci() for move in legal_moves]

    legal_san = {}

    for move in legal_moves:
        san = board.san(move)
        legal_san[san.lower()] = move

    client = Groq(api_key=api_key)

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "user",
                "content": (
                    "You are playing chess as Black.\n"
                    "Choose exactly ONE move from the legal moves below.\n"
                    "Return only its UCI notation, for example e7e5.\n\n"
                    f"Board position: {board.fen()}\n\n"
                    f"Legal moves: {', '.join(legal_uci)}\n\n"
                    "Return one legal move only."
                )
            }
        ],
        reasoning_effort="low",
        max_completion_tokens=2048,
        temperature=0.1,
        include_reasoning=False
    )

    choice = response.choices[0]
    answer = choice.message.content or ""

    # Check UCI notation.
    matches = re.findall(
        r"(?i)(?<![a-z0-9])([a-h][1-8][a-h][1-8][qrbn]?)(?![a-z0-9])",
        answer
    )

    for candidate in matches:
        candidate = candidate.lower()

        if candidate in legal_uci:
            return chess.Move.from_uci(candidate)

    # Check SAN notation.
    cleaned = answer.strip().replace("+", "").replace("#", "")

    for token in re.findall(r"[a-zA-Z0-9=+#-]+", cleaned):

        san = token.lower().replace("!", "").replace("?", "")

        if san in legal_san:
            return legal_san[san]

    # Show useful diagnostic information if no move is returned.
    if not answer.strip():
        raise ValueError(
            f"Groq returned an empty answer. Finish reason: {choice.finish_reason}. "
            "Try increasing max_completion_tokens."
        )

    raise ValueError(
        f"Groq returned an invalid move: {answer[:150]}"
    )
