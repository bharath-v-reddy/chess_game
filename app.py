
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
    background: linear-gradient(135deg, #0b1220, #172554);
    color: #f8fafc;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #111827;
    border-right: 1px solid #334155;
}

section[data-testid="stSidebar"] * {
    color: #e2e8f0;
}

/* Main headings */
.main-title {
    text-align: center;
    font-size: 42px;
    font-weight: 800;
    color: #facc15;
    letter-spacing: 1px;
    margin-bottom: 10px;
}

.sub-title {
    text-align: center;
    color: #94a3b8;
    font-size: 16px;
    margin-bottom: 25px;
}

/* Section headings */
h1, h2, h3 {
    color: #f8fafc !important;
}

/* Chessboard buttons */
div[data-testid="stButton"] button {
    min-height: 58px;
    font-size: 29px;
    font-weight: bold;
    border-radius: 10px;
    border: 1px solid #475569;
    background: #263449;
    color: #f8fafc;
    transition: all 0.2s ease;
}

/* Button hover effect */
div[data-testid="stButton"] button:hover {
    background: #0d9488;
    border-color: #2dd4bf;
    color: white;
    transform: scale(1.04);
}

/* Primary buttons */
div[data-testid="stButton"] button[kind="primary"] {
    background: #0d9488;
    color: white;
    border: 1px solid #2dd4bf;
}

/* Game information */
div[data-testid="stAlert"] {
    border-radius: 10px;
}

/* Data table */
div[data-testid="stDataFrame"] {
    border: 1px solid #475569;
    border-radius: 10px;
}

/* Expanders */
div[data-testid="stExpander"] {
    background: #1e293b;
    border: 1px solid #475569;
    border-radius: 10px;
}

/* Horizontal divider */
hr {
    border-color: #334155;
}

/* Footer */
.stCaption {
    color: #94a3b8;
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
    '<div class="main-title">♟️ Chess vs Groq AI</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-title">Play chess against an AI opponent powered by Groq</div>',
    unsafe_allow_html=True
)

st.divider()


# ---------------- SIDEBAR ----------------

with st.sidebar:

    st.header("Game Controls")

    st.button(
        "New Game",
        on_click=new_game,
        use_container_width=True
    )

    st.divider()

    st.subheader("How to Play")

    st.write("1. You play as White.")
    st.write("2. Select a white chess piece.")
    st.write("3. Select its destination square.")
    st.write("4. Groq AI responds as Black.")

    st.divider()

    st.write("Player: White")
    st.write("Opponent: Groq AI")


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

        with st.spinner("Groq AI is thinking..."):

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

    st.subheader("Chessboard")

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
                if piece else "·"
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
                    use_container_width=True,
                    disabled=(
                        board.turn != chess.WHITE
                        or board.is_game_over()
                    ),
                    on_click=handle_square_click,
                    args=(square_name,)
                )

    st.caption(
        "Select a white piece and then its destination. "
        "Highlighted squares show selected pieces, legal moves, "
        "or the last move."
    )


# ---------------- GAME STATUS ----------------

with right:

    st.subheader("Game Status")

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

    st.subheader("Move History")

    history = get_move_history(board)

    if history:

        st.dataframe(
            history,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.write("No moves played yet.")

    st.divider()

    with st.expander("View board position (FEN)"):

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
