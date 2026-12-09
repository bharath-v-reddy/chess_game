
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

/* New Game button */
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

/* New Game button text */
section[data-testid="stSidebar"] div[data-testid="stButton"] button p {
    font-size: 16px !important;
    color: #f5e6c8 !important;
}

/* Chessboard squares */
[class*="st-key-sq_"] button {
    min-height: 76px !important;
    height: 76px !important;
    width: 100% !important;
    padding: 0 !important;
    border-radius: 5px !important;
    font-size: 42px !important;
    font-weight: bold !important;
    line-height: 1 !important;
}

/* Chess pieces */
[class*="st-key-sq_"] button p {
    font-size: 42px !important;
    font-weight: bold !important;
    line-height: 1 !important;
    margin: 0 !important;
}

/* Chessboard hover */
[class*="st-key-sq_"] button:hover {
    border: 2px solid #e8c15b !important;
    filter: brightness(1.12);
}

/* Dividers */
hr {
    border-color: #76583f !important;
}

/* Game status alerts */
div[data-testid="stAlert"] {
    border-radius: 8px;
}

/* Captions */
.stCaption {
    color: #bda687 !important;
}

/* FEN code */
code {
    font-size: 14px;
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
        "ai_error": None
    }

    for key, value in defaults.items():

        if key not in st.session_state:
            st.session_state[key] = value


def new_game():

    st.session_state.board = create_board()
    st.session_state.selected_square = None
    st.session_state.last_move = None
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

    except ValueError:

        piece = board.piece_at(clicked)

        if piece and piece.color == chess.WHITE:
            st.session_state.selected_square = square_name
        else:
            st.session_state.selected_square = None


# ---------------- HEADER ----------------

st.markdown(
    '<div class="main-title">♟ CHESS VS GROQ AI</div>',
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


# ---------------- GROQ SETTINGS ----------------

def get_groq_settings():

    try:

        api_key = st.secrets.get("GROQ_API_KEY", "")

        model = st.secrets.get(
            "GROQ_MODEL",
            "openai/gpt-oss-20b"
        )

        return api_key, model

    except Exception:

        return "", "openai/gpt-oss-20b"


# ---------------- RUN AI MOVE ----------------

board = st.session_state.board

# IMPORTANT:
# Whenever it is Black's turn, Groq automatically plays.
# This works after every White move, not just the first move.

if (
    board.turn == chess.BLACK
    and not board.is_game_over()
    and not st.session_state.ai_error
):

    api_key, model = get_groq_settings()

    try:

        with st.spinner("♟ Groq AI is thinking..."):

            ai_move = get_groq_move(
                board,
                api_key,
                model
            )

            # Verify the returned move
            if ai_move not in board.legal_moves:
                raise ValueError("Groq returned an illegal move.")

            # Make Black's move
            board.push(ai_move)

            st.session_state.last_move = ai_move.uci()
            st.session_state.ai_error = None

    except Exception as error:

        st.session_state.ai_error = str(error)

    # Refresh the board after the AI attempt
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

    # Find legal destination squares
    legal_targets = set()

    if selected_index is not None and board.turn == chess.WHITE:

        legal_targets = {
            move.to_square
            for move in board.legal_moves
            if move.from_square == selected_index
        }

    # Generate individual square styles
    board_css = ""

    for rank in range(7, -1, -1):

        for file_index in range(8):

            square = chess.square(file_index, rank)
            square_name = chess.square_name(square)

            piece = board.piece_at(square)

            # Alternating chessboard colours
            if (file_index + rank) % 2 == 1:
                square_color = "#d7b88f"
                border_color = "#e2c49d"
            else:
                square_color = "#805e45"
                border_color = "#a17b55"

            # Piece colours
            if piece:

                if piece.color == chess.WHITE:
                    piece_color = "#fff1d6"
                else:
                    piece_color = "#21130d"

            else:
                piece_color = "#21130d"

            # Highlight selected square
            if square == selected_index:
                square_color = "#d5a94f"
                piece_color = "#21130d"

            # Highlight legal moves
            elif square in legal_targets:
                square_color = "#b99a63"

            # Highlight last move
            elif st.session_state.last_move:

                last = chess.Move.from_uci(
                    st.session_state.last_move
                )

                if square in (last.from_square, last.to_square):
                    square_color = "#b58b51"

            board_css += f"""
            .st-key-sq_{square_name} button {{
                background-color: {square_color} !important;
                color: {piece_color} !important;
                border: 1px solid {border_color} !important;
            }}

            .st-key-sq_{square_name} button p {{
                color: {piece_color} !important;
            }}
            """

    st.markdown(
        f"<style>{board_css}</style>",
        unsafe_allow_html=True
    )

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

            with columns[file_index]:

                with st.container(key=f"sq_{square_name}"):

                    st.button(
                        label,
                        key=f"square_{square_name}",
                        type="secondary",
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

        st.rerun()


# ---------------- FOOTER ----------------

st.divider()

st.caption(
    "Built with Python | Streamlit | python-chess | Groq API"
)
