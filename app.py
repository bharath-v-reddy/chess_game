
import streamlit as st
import chess

from chess_engine import (
    create_board,
    make_player_move,
    get_game_status,
    get_move_history
)

from groq_ai import get_groq_move


# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="Chess vs Groq AI",
    page_icon="♟️",
    layout="wide"
)


# ---------------- PREMIUM CHESS THEME ----------------

st.markdown("""
<style>

/* Main background */
.stApp {
    background: #1b100d;
    color: #eadfc5;
}

/* Main content */
.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1500px;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #241811;
    border-right: 1px solid #57402a;
}

section[data-testid="stSidebar"] * {
    color: #e9d9b8;
}

/* Main title */
.main-title {
    text-align: center;
    color: #e8b94f;
    font-size: 42px;
    font-weight: 800;
    letter-spacing: 1px;
}

.sub-title {
    text-align: center;
    color: #a99779;
    font-size: 15px;
    margin-bottom: 25px;
}

/* Headings */
h1, h2, h3 {
    color: #eadfc5 !important;
}

/* Chessboard buttons */

div[data-testid="stButton"] button {
    min-height: 78px;
    font-size: 50px !important;
    line-height: 1.2;
    font-family: "Segoe UI Symbol", "DejaVu Sans", sans-serif;
    font-weight: bold;
    border-radius: 3px;
    border: 1px solid #8a6948;
    padding: 0;
    transition: all 0.15s ease;
}


/* Light wooden squares */
div[data-testid="stButton"] button[kind="secondary"] {
    background: #d2b48c;
    color: #21150e;
    border-color: #b99568;
}

/* Dark wooden squares */
div[data-testid="stButton"] button[kind="primary"] {
    background: #79583e;
    color: #ffffff;
    border-color: #a27b52;
}

/* Hover */
div[data-testid="stButton"] button:hover {
    background: #e5b84b !important;
    color: #21150e !important;
    border: 2px solid #f5d477 !important;
    transform: scale(1.04);
}

/* Sidebar buttons */
section[data-testid="stSidebar"] div[data-testid="stButton"] button {
    background: #4a3523;
    color: #f2d18a;
    border: 1px solid #98713e;
    min-height: 45px;
    font-size: 16px;
}

/* Gold horizontal lines */
hr {
    border-color: #57402a;
}

/* Alerts */
div[data-testid="stAlert"] {
    background: #302116;
    border: 1px solid #98713e;
    color: #f0dfbd;
    border-radius: 8px;
}

/* Tables */
div[data-testid="stDataFrame"] {
    border: 1px solid #6a4d31;
    border-radius: 8px;
}

/* Expanders */
div[data-testid="stExpander"] {
    background: #2b1c14;
    border: 1px solid #6a4d31;
    border-radius: 8px;
}

/* Captions */
.stCaption {
    color: #ad9877;
}

/* Footer */
.footer {
    text-align: center;
    color: #9d8868;
    font-size: 13px;
    padding: 15px;
}

</style>
""", unsafe_allow_html=True)


# ---------------- CHESS PIECES ----------------

PIECES = {
    "K": "♔",
    "Q": "♕",
    "R": "♖",
    "B": "♗",
    "N": "♘",
    "P": "♙",
    "k": "♚",
    "q": "♛",
    "r": "♜",
    "b": "♝",
    "n": "♞",
    "p": "♟"
}


# ---------------- SESSION STATE ----------------

def initialize_game():

    defaults = {
        "board": create_board(),
        "selected_square": None,
        "last_move": None,
        "pending_ai": False,
        "ai_error": None
    }

    for key, value in defaults.items():

        if key not in st.session_state:
            st.session_state[key] = value


def new_game():

    st.session_state.board = create_board()
    st.session_state.selected_square = None
    st.session_state.last_move = None
    st.session_state.pending_ai = False
    st.session_state.ai_error = None


initialize_game()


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

    selected_index = chess.parse_square(selected)

    # Deselect selected piece
    if clicked == selected_index:

        st.session_state.selected_square = None
        return

    # Attempt player move
    try:

        move_uci, san = make_player_move(
            board,
            selected,
            square_name
        )

        st.session_state.last_move = move_uci
        st.session_state.selected_square = None
        st.session_state.ai_error = None

        if not board.is_game_over():
            st.session_state.pending_ai = True

    except ValueError:

        piece = board.piece_at(clicked)

        if piece and piece.color == chess.WHITE:
            st.session_state.selected_square = square_name
        else:
            st.session_state.selected_square = None


# ---------------- HEADER ----------------

st.markdown(
    '<div class="main-title">♟ CHESS vs GROQ AI</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-title">'
    'A premium chess experience powered by artificial intelligence'
    '</div>',
    unsafe_allow_html=True
)

st.divider()


# ---------------- SIDEBAR ----------------

with st.sidebar:

    st.markdown("## ♟ GAME MENU")

    st.button(
        "＋  New Game",
        on_click=new_game,
        width="stretch"
    )

    st.divider()

    st.markdown("### HOW TO PLAY")

    st.write("♙  You play as White.")
    st.write("♟  Select a white chess piece.")
    st.write("↗  Select its destination square.")
    st.write("🤖 Groq AI responds as Black.")

    st.divider()

    st.markdown("### PLAYERS")

    st.write("♔  Player: White")
    st.write("♚  Opponent: Groq AI")

    st.divider()

    st.caption("Powered by Python • Streamlit • Groq")


# ---------------- READ API CONFIGURATION ----------------

def get_groq_settings():

    try:

        api_key = st.secrets.get("GROQ_API_KEY", "")

        model = st.secrets.get(
            "GROQ_MODEL",
            "openai/gpt-oss-120b"
        )

        return api_key, model

    except Exception:

        return "", "openai/gpt-oss-120b"


# ---------------- RUN AI MOVE ----------------

board = st.session_state.board

if st.session_state.pending_ai:

    api_key, model = get_groq_settings()

    try:

        with st.spinner("♟ Groq AI is thinking..."):

            ai_move = get_groq_move(
                board,
                api_key,
                model
            )

            board.push(ai_move)

            st.session_state.last_move = ai_move.uci()
            st.session_state.ai_error = None

    except Exception as error:

        st.session_state.ai_error = str(error)

    finally:

        st.session_state.pending_ai = False

    st.rerun()


# ---------------- MAIN GAME LAYOUT ----------------

board = st.session_state.board

left, right = st.columns([1.5, 1])


# ---------------- CHESSBOARD ----------------

with left:

    st.markdown("### ♟ CHESSBOARD")

    selected = st.session_state.selected_square

    selected_index = (
        chess.parse_square(selected)
        if selected else None
    )

    legal_targets = set()

    if selected_index is not None and board.turn == chess.WHITE:

        legal_targets = {
            move.to_square
            for move in board.legal_moves
            if move.from_square == selected_index
        }

    for rank in range(7, -1, -1):

        columns = st.columns(8, gap="small")

        for file_index in range(8):

            square = chess.square(file_index, rank)
            square_name = chess.square_name(square)

            piece = board.piece_at(square)

            label = (
                PIECES[piece.symbol()]
                if piece else " "
            )

            is_selected = square == selected_index
            is_target = square in legal_targets

            is_last_move = False

            if st.session_state.last_move:

                last = chess.Move.from_uci(
                    st.session_state.last_move
                )

                is_last_move = square in (
                    last.from_square,
                    last.to_square
                )

            # Alternate wooden square colours.
            is_dark_square = (rank + file_index) % 2 == 0

            # Highlight selected and destination squares.
            if is_selected or is_target or is_last_move:
                button_type = "primary"
            else:
                button_type = (
                    "primary" if is_dark_square
                    else "secondary"
                )

            with columns[file_index]:

                st.button(
                    label,
                    key=f"square_{square_name}",
                    type=button_type,
                    width="stretch",
                    disabled=(
                        board.turn != chess.WHITE
                        or board.is_game_over()
                    ),
                    on_click=handle_square_click,
                    args=(square_name,)
                )

    st.caption(
        "Select a white piece and then its destination square."
    )


# ---------------- GAME STATUS ----------------

with right:

    st.markdown("### ♛ GAME STATUS")

    status = get_game_status(board)

    if board.is_checkmate():

        st.success(status)

    elif board.is_game_over():

        st.info(status)

    elif board.is_check():

        st.warning(status)

    else:

        st.info(status)

    st.divider()

    st.markdown("### 📜 MOVE HISTORY")

    history = get_move_history(board)

    if history:

        st.dataframe(
            history,
            width="stretch",
            hide_index=True
        )

    else:

        st.write("No moves played yet.")

    st.divider()

    with st.expander("♟ View Board Position (FEN)"):

        st.code(board.fen())


# ---------------- AI ERROR HANDLING ----------------

if st.session_state.ai_error:

    st.error(
        "Groq AI error: " + st.session_state.ai_error
    )

    st.warning(
        "Your move has been saved. You can retry the AI move."
    )

    if st.button("Retry Groq Move", type="primary"):

        st.session_state.ai_error = None
        st.session_state.pending_ai = True

        st.rerun()


# ---------------- FOOTER ----------------

st.divider()

st.markdown(
    '<div class="footer">'
    '♟ Built with Python | Streamlit | python-chess | Groq AI'
    '</div>',
    unsafe_allow_html=True
)
