
import json
import chess
from groq import Groq


def get_groq_move(board, api_key, model):
    """Ask Groq AI to choose a legal move for Black."""

    if not api_key:
        raise ValueError("Groq API key is missing. Check Streamlit Secrets.")

    if not model:
        raise ValueError("Groq model is missing. Check GROQ_MODEL in Secrets.")

    if board.turn != chess.BLACK:
        raise ValueError("It is not the AI's turn.")

    if board.is_game_over():
        raise ValueError("The game is already over.")

    legal_moves = list(board.legal_moves)
    legal_uci = [move.uci() for move in legal_moves]

    if not legal_uci:
        raise ValueError("No legal moves available.")

    client = Groq(api_key=api_key)

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "user",
                "content": (
                    "You are playing chess as Black. "
                    "Choose exactly one move from this legal move list. "
                    'Return only JSON: {"move": "e7e5"}.\n\n'
                    f"Position: {board.fen()}\n"
                    f"Legal moves: {', '.join(legal_uci)}"
                )
            }
        ],
        response_format={"type": "json_object"},
        include_reasoning=False,
        temperature=0.2,
        max_completion_tokens=100
    )

    content = response.choices[0].message.content

    if not content:
        raise ValueError("Groq returned an empty response.")

    try:
        data = json.loads(content)
        candidate = str(data.get("move", "")).strip().lower()
    except (json.JSONDecodeError, AttributeError):
        raise ValueError("Groq returned an invalid JSON response.")

    if candidate not in legal_uci:
        raise ValueError(f"Groq returned an invalid move: {candidate}")

    move = chess.Move.from_uci(candidate)

    if move not in board.legal_moves:
        raise ValueError("Groq returned an illegal move.")

    return move
