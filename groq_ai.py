
import re
import chess
from groq import Groq


def get_groq_move(board, api_key, model):
    """Ask Groq to choose a legal chess move."""

    if not api_key:
        raise ValueError(
            "Groq API key is missing. Configure GROQ_API_KEY in Streamlit Secrets."
        )

    if not model:
        raise ValueError(
            "Groq model is missing. Configure GROQ_MODEL in Streamlit Secrets."
        )

    if board.turn != chess.BLACK:
        raise ValueError("It is not the AI's turn.")

    legal_moves = [move.uci() for move in board.legal_moves]

    if not legal_moves:
        raise ValueError("No legal moves available.")

    client = Groq(api_key=api_key)

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a chess-playing AI playing as Black. "
                    "Choose one strong legal chess move. "
                    "Only choose from the legal moves supplied. "
                    "Return ONLY UCI notation, such as e7e5 or g8f6. "
                    "Do not provide explanations."
                )
            },
            {
                "role": "user",
                "content": (
                    f"Current board FEN: {board.fen()}\n\n"
                    f"Legal moves: {', '.join(legal_moves)}\n\n"
                    "Return exactly one legal move in UCI format."
                )
            }
        ],
        temperature=0.1,
        max_tokens=30
    )

    answer = response.choices[0].message.content or ""

    matches = re.findall(
        r"(?<![a-h1-8])[a-h][1-8][a-h][1-8][qrbn]?(?![a-h1-8])",
        answer.lower()
    )

    for candidate in matches:
        if candidate in legal_moves:
            return chess.Move.from_uci(candidate)

    raise ValueError(
        "Groq did not return a valid legal move. Please retry."
    )
