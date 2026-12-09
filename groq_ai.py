import logging
import re

import chess
from groq import AuthenticationError, Groq, PermissionDeniedError

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3
UCI_PATTERN = re.compile(r"(?<![a-z0-9])[a-h][1-8][a-h][1-8][qrbn]?(?![a-z0-9])")


def _is_reasoning_model(model):
    return "gpt-oss" in model.lower()


def _build_messages(board, legal_uci, feedback=None):
    """Build the chat prompt for the current position."""
    history = []
    replay = chess.Board()
    for move in board.move_stack:
        history.append(replay.san(move))
        replay.push(move)

    moves_text = " ".join(history) if history else "(none yet)"
    side = "Black" if board.turn == chess.BLACK else "White"

    user_content = (
        f"Position (FEN): {board.fen()}\n"
        f"Moves so far (SAN): {moves_text}\n"
        f"You are playing {side}.\n"
        f"Legal moves (UCI): {', '.join(legal_uci)}\n"
        "Choose the single best legal move. "
        "Reply with ONLY that move in UCI format, for example e7e5."
    )

    if feedback:
        user_content += f"\n\nYour previous answer was rejected: {feedback}"

    return [
        {
            "role": "system",
            "content": (
                "You are a strong chess engine. "
                "Pick exactly one move from the list of legal moves. "
                "Answer with the move in UCI notation only. "
                "No explanations, no JSON, no extra text."
            ),
        },
        {"role": "user", "content": user_content},
    ]


def _extract_move(content, legal_uci):
    """Find a legal UCI move inside the model's reply."""
    text = content.strip().lower()

    for match in UCI_PATTERN.findall(text):
        if match in legal_uci:
            return match
        # The model forgot the promotion piece, e.g. e7e8 instead of e7e8q.
        if match + "q" in legal_uci:
            return match + "q"

    return None


def get_groq_move(board, api_key, model):
    """Ask Groq to choose a legal move for the side to move.

    Raises an exception if Groq cannot provide a legal move after
    several attempts, so the caller can fall back to another engine.
    """
    if not api_key:
        raise ValueError("Groq API key is missing. Check Streamlit Secrets.")

    if not model:
        raise ValueError("Groq model is missing. Check GROQ_MODEL.")

    if board.is_game_over():
        raise ValueError("The game is already over.")

    legal_uci = [move.uci() for move in board.legal_moves]

    if not legal_uci:
        raise ValueError("No legal moves available.")

    # Only one legal move: no need to call the API.
    if len(legal_uci) == 1:
        return chess.Move.from_uci(legal_uci[0])

    client = Groq(api_key=api_key, timeout=20.0, max_retries=0)

    request_args = {
        "model": model,
        "temperature": 0.2,
        # Reasoning models spend part of this budget on hidden "thinking",
        # so a tiny limit (like 100) leaves an empty answer.
        "max_completion_tokens": 2048,
    }

    if _is_reasoning_model(model):
        request_args["reasoning_effort"] = "low"
        request_args["include_reasoning"] = False

    feedback = None
    last_error = None

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = client.chat.completions.create(
                messages=_build_messages(board, legal_uci, feedback),
                **request_args,
            )
        except (AuthenticationError, PermissionDeniedError) as error:
            # A wrong key or blocked model will not fix itself on retry.
            raise ValueError(f"Groq rejected the API key or model: {error}") from error
        except Exception as error:
            last_error = error
            logger.warning("Groq request failed (attempt %d): %r", attempt, error)
            continue

        content = response.choices[0].message.content or ""
        candidate = _extract_move(content, legal_uci)

        if candidate:
            return chess.Move.from_uci(candidate)

        last_error = ValueError(
            f"Groq did not return a legal move. Response: {content[:80]!r}"
        )
        feedback = "that was not one of the legal moves. Pick one from the list."
        logger.warning("Groq invalid move (attempt %d): %r", attempt, content[:80])

    raise ValueError(f"Groq failed after {MAX_ATTEMPTS} attempts: {last_error}")
