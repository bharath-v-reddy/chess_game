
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
                    "You are a chess engine playing as Black. "
                    "Choose exactly one move from the supplied legal moves. "
                    'Return only JSON in this format: {"move": "e7e5"}. '
                    "The move must match one of the supplied legal moves."
                )
            },
            {
                "role": "user",
                "content": (
                    f"Current board position: {board.fen()}\n"
                    f"Legal moves: {', '.join(legal_uci)}\n"
                    "Choose the best legal move for Black."
                )
            }
        ],
        response_format={"type": "json_object"},
        reasoning_format="hidden",
        temperature=0.2,
        max_tokens=100
    )

    content = response.choices[0].message.content

    if not content:
        raise ValueError("Groq returned an empty response.")

    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        raise ValueError(f"Groq returned invalid JSON: {content}")

    candidate = str(data.get("move", "")).strip().lower()

    if candidate not in legal_uci:
        raise ValueError(
            f"Groq returned an illegal move: {candidate}. Please retry."
        )

    move = chess.Move.from_uci(candidate)

    if move not in board.legal_moves:
        raise ValueError("The AI move is not legal in the current position.")

    return move
