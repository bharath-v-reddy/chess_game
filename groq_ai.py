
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

    legal_moves = list(board.legal_moves)

    if not legal_moves:
        raise ValueError("No legal moves available.")

    # Create UCI and SAN move lists.
    legal_uci = [move.uci() for move in legal_moves]

    legal_san = {
        board.san(move).lower().replace("+", "").replace("#", ""): move
        for move in legal_moves
    }

    client = Groq(api_key=api_key)

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a chess AI playing as Black. "
                    "Choose exactly one move from the supplied legal moves. "
                    "Return only the move in UCI format. "
                    "Example: e7e5. No explanations."
                )
            },
            {
                "role": "user",
                "content": (
                    f"Board position: {board.fen()}\n\n"
                    f"Legal UCI moves: {', '.join(legal_uci)}\n\n"
                    f"Legal SAN moves: {', '.join(legal_san.keys())}\n\n"
                    "Choose one legal move and return its UCI notation."
                )
            }
        ],
        temperature=0.1,
        max_tokens=100
    )

    answer = response.choices[0].message.content or ""
    answer = answer.strip()

    # First try to find a UCI move.
    matches = re.findall(
        r"(?i)(?<![a-z0-9])([a-h][1-8][a-h][1-8][qrbn]?)(?![a-z0-9])",
        answer
    )

    for candidate in matches:
        candidate = candidate.lower()

        if candidate in legal_uci:
            return chess.Move.from_uci(candidate)

    # Also accept UCI moves written with a hyphen.
    matches = re.findall(
        r"(?i)\b([a-h][1-8])\s*-\s*([a-h][1-8])([qrbn]?)\b",
        answer
    )

    for start, end, promotion in matches:
        candidate = (start + end + promotion).lower()

        if candidate in legal_uci:
            return chess.Move.from_uci(candidate)

    # If Groq returns SAN notation instead of UCI, accept it.
    tokens = re.findall(r"[a-zA-Z0-9=+#-]+", answer)

    for token in tokens:

        san = (
            token.lower()
            .replace("+", "")
            .replace("#", "")
            .replace("!", "")
            .replace("?", "")
        )

        if san in legal_san:
            return legal_san[san]

    raise ValueError(
        "Groq returned an unrecognized move. Response: " + answer[:150]
    )
