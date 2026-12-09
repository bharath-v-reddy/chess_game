
import re
import chess
from groq import Groq


def get_groq_move(board, api_key, model):
    """Ask Groq AI to choose a legal move for Black."""

    if not api_key:
        raise ValueError("Groq API key is missing. Check Streamlit Secrets.")

    if not model:
        raise ValueError("Groq model is missing. Check GROQ_MODEL.")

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
                    "Choose exactly one move from the legal moves provided. "
                    "Return only the move in UCI format. "
                    "Example: e7e5. "
                    "Do not return JSON, explanations, or any other text."
                )
            },
            {
                "role": "user",
                "content": (
                    f"Board position: {board.fen()}\n"
                    f"Legal moves: {', '.join(legal_uci)}\n"
                    "Choose the best legal move."
                )
            }
        ],
        temperature=0.2,
        max_completion_tokens=100,
        include_reasoning=False
    )

    content = response.choices[0].message.content

    if not content:
        raise ValueError("Groq returned an empty response.")

    content = content.strip().lower()

    # Find a UCI move in the AI response.
    matches = re.findall(
        r"(?<![a-z0-9])[a-h][1-8][a-h][1-8][qrbn]?(?![a-z0-9])",
        content
    )

    candidate = next(
        (move for move in matches if move in legal_uci),
        None
    )

    if candidate is None:
        raise ValueError(
            f"Groq did not return a valid legal move. Response: {content}"
        )

    move = chess.Move.from_uci(candidate)

    if move not in board.legal_moves:
        raise ValueError("Groq selected an illegal move.")

    return move
