
import json
import re
import chess
from groq import Groq


def get_groq_move(board, api_key, model):
    """Ask Groq to choose a legal chess move."""

    if not api_key:
        raise ValueError(
            "Groq API key is missing. Check Streamlit Secrets."
        )

    if not model:
        raise ValueError(
            "Groq model is missing. Check GROQ_MODEL in Secrets."
        )

    if board.turn != chess.BLACK:
        raise ValueError("It is not the AI's turn.")

    if board.is_game_over():
        raise ValueError("The game is already over.")

    legal_moves = list(board.legal_moves)

    if not legal_moves:
        raise ValueError("No legal moves available.")

    legal_uci = [move.uci() for move in legal_moves]

    client = Groq(api_key=api_key)

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a chess engine. "
                    "Choose exactly one move from the supplied legal moves. "
                    "Return only a JSON object in this format: "
                    '{"move": "e7e5"}. '
                    "The move must be in UCI format and must match "
                    "one of the supplied legal moves."
                )
            },
            {
                "role": "user",
                "content": (
                    f"Current board position: {board.fen()}\n"
                    f"Legal moves: {', '.join(legal_uci)}\n"
                    "Choose the best move for Black."
                )
            }
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
        max_tokens=100
    )

    content = response.choices[0].message.content

    if not content:
        raise ValueError("Groq returned an empty response.")

    # First, try to read the JSON response.
    try:
        data = json.loads(content)
        candidate = str(data.get("move", "")).strip().lower()
    except (json.JSONDecodeError, AttributeError):
        candidate = ""

    # Fallback: find a UCI move in the response.
    if not candidate:
        match = re.search(
            r"\b[a-h][1-8][a-h][1-8][qrbn]?\b",
            content.lower()
        )

        if match:
            candidate = match.group(0)

    # Accept only a move that is actually legal.
    if candidate in legal_uci:
        return chess.Move.from_uci(candidate)

    # Fallback: try interpreting the response as SAN notation.
    for token in re.findall(r"[KQRBN]?[a-h]?[1-8]?x?[a-h][1-8](?:=[QRBN])?[+#]?", content):
        try:
            move = board.parse_san(token)

            if move in legal_moves:
                return move

        except ValueError:
            continue

    raise ValueError(
        "Groq did not return a valid legal chess move. Please retry."
    )
