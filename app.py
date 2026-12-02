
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


# ---------------- CUSTOM CSS ----------------

st.markdown("""
<style>

/* Main application background */
.stApp {
    background-color: #1c0e0a;
    color: #ead7b5;
}

/* Sidebar background */
section[data-testid="stSidebar"] {
    background-color: #2b1a10;
    border-right: 1px solid #76583f;
}

/* Main headings */
h1, h2, h3 {
    color: #ead7b5 !important;
}

/* Main title */
.main-title {
    text-align: center;
    font-size: 42px;
    font-weight: 800;
    color: #e8c98a;
}

/* Subtitle */
.sub-title {
    text-align: center;
    color: #c8ad82;
    font-size: 17px;
    margin-bottom: 25px;
}

/* General text */
p, label, li {
    color: #ead7b5;
}

/* Chessboard buttons */
div[data-testid="stHorizontalBlock"] 
div[data-testid="stColumn"] 
div[data-testid="stButton"] button {
    min-height: 76px;
    height: 76px;
    width: 100%;
    font-size: 42px !important;
    font-weight: bold;
    border-radius: 5px;
    padding: 0;
    line-height: 1;
    background-color: #76583f;
    color: #f5e6c8;
    border: 1px solid #a17b55;
}

/* Chess piece size */
div[data-testid="stButton"] button p {
    font-size: 42px !important;
    font-weight: bold;
    color: #f5e6c8 !important;
}

/* Hover effect */
div[data-testid="stButton"] button:hover {
    border: 2px solid #e8c15b;
    color: #ffffff;
}

/* Selected and highlighted squares */
div[data-testid="stButton"] button[kind="primary"] {
    background-color: #c49a52 !important;
    color: #24150e !important;
    border: 2px solid #f0d18a;
}

/* Sidebar headings */
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 {
    color: #e8c98a !important;
}

/* Sidebar buttons */
section[data-testid="stSidebar"] div[data-testid="stButton"] button {
    min-height: 48px;
    height: 48px;
    font-size: 16px !important;
    background-color: #76583f;
    color: #f5e6c8;
    border: 1px solid #a17b55;
}

/* Dividers */
hr {
    border-color: #76583f;
}

/* Expanders */
div[data-testid="stExpander"] {
    border: 1px solid #a17b55;
    border-radius: 8px;
}

/* Dataframe */
div[data-testid="stDataFrame"] {
    color: #ead7b5;
}

/* Captions */
.stCaption {
    color: #bda687 !important;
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

    # Make player move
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
    '<div class="main-title">♟️ CHESS VS GROQ AI</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-title">Play chess against an AI opponent powered by Groq</div>',
    unsafe_allow_html=True
)

st.divider()


# ---------------- SIDEBAR ----------------

with st.sidebar:

    st.header("♟ GAME MENU")

    st.button(
        "＋ New Game",
        on_click=new_game,
        width="stretch"
    )

    st.divider()

    st.subheader("HOW TO PLAY")

    st.write("♟ You play as White.")
    st.write("♟ Select a white chess piece.")
    st.write("↗ Select its destination square.")
    st.write("♛ Groq AI responds as Black.")

    st.divider()

    st.subheader("PLAYERS")

    st.write("♔ Player: White")
    st.write("♚ Opponent: Groq AI")

    st.divider()

    st.caption("Powered by Python • Streamlit • Groq")


# ---------------- GROQ API SETTINGS ----------------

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

    st.subheader("♟ CHESSBOARD")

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

    # Display ranks from 8 to 1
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

            button_type = (
                "primary"
                if is_selected or is_target or is_last_move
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
        "Select a white piece and then its destination square. "
        "Highlighted squares show selected pieces, legal moves, "
        "or the last move."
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

    st.divider()

    st.subheader("📜 MOVE HISTORY")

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

st.caption(
    "Built with Python | Streamlit | python-chess | Groq API"
)
