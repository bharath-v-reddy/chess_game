
import re
import chess
from groq import Groq


def get_groq_move(board, api_key, model):
    """Ask Groq AI to select a legal chess move."""

    if not api_key:
        raise ValueError(
            "Groq API key is missing. Add GROQ_API_KEY in Streamlit Secrets."
        )

    if not model:
        raise ValueError("Groq model is missing.")

    if board.turn != chess.BLACK:
        raise ValueError("It is not the AI's turn.")

    if board.is_game_over():
        raise ValueError("The game is already over.")

    # Get all legal moves for Black
    legal_moves = [
        move.uci() for move in board.legal_moves
    ]

    if not legal_moves:
        raise ValueError("No legal moves available.")

    client = Groq(
        api_key=api_key,
        timeout=20.0,
        max_retries=0
    )

    prompt = f"""
You are playing chess as Black.

Current board position (FEN):
{board.fen()}

Legal moves:
{", ".join(legal_moves)}

Choose exactly ONE move from the legal moves list.

Return only the UCI move.
Example: e7e5

Do not explain your answer.
"""

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a chess-playing assistant. "
                    "Choose only from the supplied legal moves. "
                    "Return one UCI move and nothing else."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.1,
        max_completion_tokens=64,
        reasoning_effort="low"
    )

    answer = response.choices[0].message.content or ""

    # Extract UCI move from the response
    match = re.search(
        r"\b[a-h][1-8][a-h][1-8][qrbn]?\b",
        answer.lower()
    )

    if not match:
        raise ValueError(
            "Groq did not return a valid chess move. Please retry."
        )

    move_uci = match.group(0)

    # Confirm that the move is legal
    if move_uci not in legal_moves:
        raise ValueError(
            "Groq selected an illegal move. Please retry."
        )

    return chess.Move.from_uci(move_uci)
