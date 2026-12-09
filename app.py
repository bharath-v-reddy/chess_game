import os

import chess
import streamlit as st

from chess_engine import (
    create_board,
    get_game_status,
    get_move_history,
    make_player_move,
)
from groq_ai import get_groq_move
from local_ai import get_local_move


# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="Chess vs Groq AI",
    page_icon="♟️",
    layout="wide",
)


# ---------------- COLOUR THEME AND CSS ----------------

st.markdown("""
<style>

/* Main background */
.stApp {
    background-color: #1c0e0a;
    color: #ead7b5;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background-color: #2b1a10;
    border-right: 1px solid #76583f;
}

/* Headings */
h1, h2, h3 {
    color: #ead7b5 !important;
}

/* Main title */
.main-title {
    text-align: center;
    font-size: 38px;
    font-weight: 800;
    color: #e8c98a;
}

/* Subtitle */
.sub-title {
    text-align: center;
    color: #c8ad82;
    font-size: 15px;
    margin-bottom: 20px;
}

/* Normal text */
p, label, li {
    color: #ead7b5;
}

/* Sidebar headings */
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 {
    color: #e8c98a !important;
}

/* Sidebar buttons */
section[data-testid="stSidebar"] div[data-testid="stButton"] button {
    min-height: 45px;
    height: 45px;
    font-size: 16px !important;
    font-weight: 600;
    background-color: #76583f;
    color: #f5e6c8;
    border: 1px solid #a17b55;
    border-radius: 8px;
}

section[data-testid="stSidebar"] div[data-testid="stButton"] button p {
    font-size: 16px !important;
    color: #f5e6c8 !important;
}

/* Keep the 8 board columns side by side, even on narrow screens */
[class*="st-key-row_"] div[data-testid="stHorizontalBlock"] {
    flex-wrap: nowrap !important;
    gap: 4px !important;
}

[class*="st-key-row_"] div[data-testid="stColumn"] {
    min-width: 0 !important;
    flex: 1 1 0 !important;
    width: auto !important;
}

/* Chessboard squares (always square) */
[class*="st-key-sq_"] button {
    aspect-ratio: 1 / 1 !important;
    height: auto !important;
    min-height: 0 !important;
    width: 100% !important;
    padding: 0 !important;
    border-radius: 5px !important;
    line-height: 1 !important;
}

/* Chess pieces */
[class*="st-key-sq_"] button p {
    font-size: clamp(18px, 3.2vw, 44px) !important;
    font-weight: normal !important;
    line-height: 1 !important;
    margin: 0 !important;
}

/* Do not fade the board while the AI is thinking */
[class*="st-key-sq_"] button:disabled {
    opacity: 1 !important;
    cursor: default !important;
}

/* Chessboard hover */
[class*="st-key-sq_"] button:not(:disabled):hover {
    border: 2px solid #e8c15b !important;
    filter: brightness(1.12);
}

/* Dividers */
hr {
    border-color: #76583f !important;
}

/* Game status alerts: dark text on the light alert boxes */
div[data-testid="stAlert"] {
    border-radius: 8px;
}

div[data-testid="stAlert"] p {
    color: #1c0e0a !important;
}

/* Top bar */
header[data-testid="stHeader"] {
    background-color: #1c0e0a;
}

/* Captions */
.stCaption {
    color: #bda687 !important;
}

code {
    font-size: 14px;
}

</style>
""", unsafe_allow_html=True)


# ---------------- CHESS PIECES ----------------
# The solid glyphs are used for BOTH colours and tinted with CSS. The
# U+FE0E selector stops phones from drawing the black pawn as an emoji.

TEXT_STYLE = "\ufe0e"

PIECES = {
    "K": "♚", "Q": "♛", "R": "♜", "B": "♝", "N": "♞", "P": "♟",
    "k": "♚", "q": "♛", "r": "♜", "b": "♝", "n": "♞", "p": "♟",
}

OPPONENT_GROQ = "Groq AI (built-in engine as backup)"
OPPONENT_LOCAL = "Built-in engine only"


# ---------------- SESSION STATE ----------------

def initialize_game():

    defaults = {
        "board": create_board(),
        "selected_square": None,
        "last_move": None,
        "ai_error": None,
        "ai_note": None,
        "opponent": OPPONENT_GROQ,
    }

    for key, value in defaults.items():

        if key not in st.session_state:
            st.session_state[key] = value


def new_game():

    st.session_state.board = create_board()
    st.session_state.selected_square = None
    st.session_state.last_move = None
    st.session_state.ai_error = None
    st.session_state.ai_note = None


initialize_game()


# ---------------- GROQ SETTINGS ----------------

DEFAULT_MODEL = "openai/gpt-oss-20b"


def _read_setting(name, default=""):
    """Read a value from Streamlit secrets, then environment variables."""

    try:
        value = st.secrets.get(name)
    except Exception:
        value = None

    return value or os.environ.get(name) or default


def get_groq_settings():

    return (
        _read_setting("GROQ_API_KEY"),
        _read_setting("GROQ_MODEL", DEFAULT_MODEL),
    )


# ---------------- PLAYER MOVE HANDLER ----------------

def handle_square_click(square_name):

    board = st.session_state.board

    if board.turn != chess.WHITE or board.is_game_over():
        return

    clicked = chess.parse_square(square_name)
    selected = st.session_state.selected_square

    # Select a white piece
    if selected is None:

        piece = board.piece_at(clicked)

        if piece and piece.color == chess.WHITE:
            st.session_state.selected_square = square_name

        return

    # Click the selected piece again to deselect it
    if clicked == chess.parse_square(selected):

        st.session_state.selected_square = None
        return

    # Attempt the move
    try:

        move_uci, _san = make_player_move(board, selected, square_name)

        st.session_state.last_move = move_uci
        st.session_state.selected_square = None
        st.session_state.ai_error = None
        st.session_state.ai_note = None

    except ValueError:

        # Illegal target: re-select if it was another white piece
        piece = board.piece_at(clicked)

        if piece and piece.color == chess.WHITE:
            st.session_state.selected_square = square_name
        else:
            st.session_state.selected_square = None


# ---------------- AI MOVE ----------------

def choose_ai_move(board):
    """Return (move, note). Falls back to the built-in engine if needed."""

    note = None
    api_key, model = get_groq_settings()

    if st.session_state.opponent == OPPONENT_GROQ:

        if api_key:

            try:
                move = get_groq_move(board, api_key, model)

                if move in board.legal_moves:
                    return move, f"Black move by Groq ({model})."

                note = "Groq returned an illegal move"

            except Exception as error:
                note = f"Groq unavailable ({str(error)[:120]})"

        else:
            note = "No GROQ_API_KEY found"

        note += "; the built-in engine played this move."

    else:
        note = "Black move by the built-in engine."

    return get_local_move(board), note


# ---------------- SIDEBAR ----------------

with st.sidebar:

    st.header("♟ GAME MENU")

    st.button(
        "＋ New Game",
        on_click=new_game,
        width="stretch",
    )

    st.divider()

    st.subheader("OPPONENT")

    st.radio(
        "Who plays Black?",
        [OPPONENT_GROQ, OPPONENT_LOCAL],
        key="opponent",
        label_visibility="collapsed",
    )

    st.divider()

    st.subheader("HOW TO PLAY")

    st.write("♟ You play as White.")
    st.write("♟ Select a white chess piece.")
    st.write("↗ Select its destination square.")
    st.write("♛ The AI responds as Black.")

    st.divider()

    st.subheader("PLAYERS")

    st.write("♔ Player: White")
    st.write("♚ Opponent: Black AI")

    st.divider()

    st.caption("Powered by Python • Streamlit • Groq")


# ---------------- HEADER ----------------

st.markdown(
    '<div class="main-title">♟ CHESS VS GROQ AI</div>',
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="sub-title">Play chess against an AI opponent powered by Groq</div>',
    unsafe_allow_html=True,
)

st.divider()


# ---------------- MAIN GAME LAYOUT ----------------

board = st.session_state.board

left, right = st.columns([1.5, 1])


# ---------------- CHESSBOARD ----------------

with left:

    st.subheader("♟ CHESSBOARD")

    selected = st.session_state.selected_square

    selected_index = (
        chess.parse_square(selected) if selected else None
    )

    # Legal destination squares for the selected piece
    legal_targets = set()

    if selected_index is not None and board.turn == chess.WHITE:

        legal_targets = {
            move.to_square
            for move in board.legal_moves
            if move.from_square == selected_index
        }

    last_squares = ()

    if st.session_state.last_move:

        last = chess.Move.from_uci(st.session_state.last_move)
        last_squares = (last.from_square, last.to_square)

    # Per-square colours
    board_css = ""

    for rank in range(7, -1, -1):

        for file_index in range(8):

            square = chess.square(file_index, rank)
            square_name = chess.square_name(square)
            piece = board.piece_at(square)

            # Alternating chessboard colours (a1 is dark)
            if (file_index + rank) % 2 == 1:
                square_color = "#d7b88f"
                border_color = "#e2c49d"
            else:
                square_color = "#805e45"
                border_color = "#a17b55"

            # Piece colours
            if piece and piece.color == chess.WHITE:
                piece_color = "#fff1d6"
                piece_shadow = "0 0 3px #21130d, 0 0 3px #21130d, 0 1px 2px #21130d"
            else:
                piece_color = "#21130d"
                piece_shadow = "none"

            # Highlights
            if square == selected_index:
                square_color = "#d5a94f"

            elif square in legal_targets:
                square_color = "#b99a63"

            elif square in last_squares:
                square_color = "#b58b51"

            board_css += f"""
            .st-key-sq_{square_name} button {{
                background-color: {square_color} !important;
                color: {piece_color} !important;
                border: 1px solid {border_color} !important;
            }}

            .st-key-sq_{square_name} button p {{
                color: {piece_color} !important;
                text-shadow: {piece_shadow} !important;
            }}
            """

    st.markdown(f"<style>{board_css}</style>", unsafe_allow_html=True)

    # Buttons are only enabled on White's turn
    board_locked = board.turn != chess.WHITE or board.is_game_over()

    # Display ranks from 8 to 1
    for rank in range(7, -1, -1):

        row_container = st.container(key=f"row_{rank}")
        columns = row_container.columns(8, gap="small")

        for file_index in range(8):

            square = chess.square(file_index, rank)
            square_name = chess.square_name(square)
            piece = board.piece_at(square)

            if piece:
                label = PIECES[piece.symbol()] + TEXT_STYLE
            elif square in legal_targets:
                label = "•"
            else:
                label = "\u00a0"

            with columns[file_index]:

                with st.container(key=f"sq_{square_name}"):

                    st.button(
                        label,
                        key=f"square_{square_name}",
                        type="secondary",
                        width="stretch",
                        disabled=board_locked,
                        on_click=handle_square_click,
                        args=(square_name,),
                    )

    st.caption(
        "Select a white piece, then its destination square. "
        "Dots and shaded squares show legal moves; the last move is highlighted."
    )


# ---------------- GAME STATUS ----------------

with right:

    st.subheader("♛ GAME STATUS")

    status = get_game_status(board)

    if board.is_checkmate():
        st.success(status)

    elif board.is_game_over():
        st.info(status)

    elif board.is_check():
        st.warning(status)

    else:
        st.info(status)

    if st.session_state.ai_note:
        st.caption(st.session_state.ai_note)

    st.divider()

    st.subheader("📜 MOVE HISTORY")

    history = get_move_history(board)

    if history:

        st.dataframe(
            history,
            width="stretch",
            hide_index=True,
        )

    else:

        st.write("No moves played yet.")

    st.divider()

    with st.expander("♟ View Board Position (FEN)"):

        st.code(board.fen())


# ---------------- RUN AI MOVE ----------------
# This runs AFTER the board is drawn, so the player first sees their own
# move on the board while the AI is thinking.

if (
    board.turn == chess.BLACK
    and not board.is_game_over()
    and not st.session_state.ai_error
):

    try:

        with st.spinner("♟ Black is thinking..."):

            ai_move, note = choose_ai_move(board)

        board.push(ai_move)

        st.session_state.last_move = ai_move.uci()
        st.session_state.ai_note = note
        st.session_state.selected_square = None

    except Exception as error:

        st.session_state.ai_error = str(error)

    st.rerun()


# ---------------- AI ERROR HANDLING ----------------

if st.session_state.ai_error:

    st.error("AI error: " + st.session_state.ai_error)

    st.warning("Your move has been saved. You can retry the AI move.")

    if st.button("Retry AI Move", type="primary"):

        st.session_state.ai_error = None
        st.rerun()


# ---------------- FOOTER ----------------

st.divider()

st.caption("Built with Python | Streamlit | python-chess | Groq API")
