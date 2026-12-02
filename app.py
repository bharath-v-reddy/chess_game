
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


# ---------------- CHESSBOARD COLOURS ----------------

LIGHT_SQUARE = "#D8B990"
DARK_SQUARE = "#79583F"
BACKGROUND = "#1B100D"
SIDEBAR = "#29190F"
GOLD = "#E8C36A"
CREAM = "#F2E4C7"


# ---------------- CUSTOM CSS ----------------

board_css = ""

for rank in range(8):
    for file_index in range(8):
        square = chess.square_name(chess.square(file_index, rank))

        if (rank + file_index) % 2 == 0:
            square_color = LIGHT_SQUARE
            piece_color = "#24160F"
        else:
            square_color = DARK_SQUARE
            piece_color = "#FFF1D6"

        board_css += f"""
        div.st-key-board_cell_{square} button {{
            background-color: {square_color} !important;
            color: {piece_color} !important;
            border: 1px solid #9C7954 !important;
        }}

        div.st-key-board_cell_{square} button p {{
            color: {piece_color} !important;
        }}
        """


st.markdown(f"""
<style>

/* Main application background */
.stApp {{
    background-color: {BACKGROUND} !important;
    color: {CREAM} !important;
}}

/* Sidebar */
section[data-testid="stSidebar"] {{
    background-color: {SIDEBAR} !important;
    border-right: 1px solid #725337;
}}

section[data-testid="stSidebar"] * {{
    color: {CREAM};
}}

/* Main headings */
h1, h2, h3 {{
    color: {CREAM} !important;
    font-weight: 750 !important;
}}

/* Main title */
.main-title {{
    text-align: center;
    font-size: 42px;
    font-weight: 800;
    color: {GOLD};
}}

.sub-title {{
    text-align: center;
    font-size: 17px;
    color: #C7AE8C;
    margin-bottom: 28px;
}}

/* Normal text */
p, label, li {{
    color: {CREAM};
    font-size: 16px;
}}

/* Sidebar text */
section[data-testid="stSidebar"] p {{
    font-size: 16px !important;
}}

/* All chessboard buttons */
div[class*="st-key-board_cell_"] button {{
    min-height: 82px !important;
    height: 82px !important;
    padding: 0 !important;
    border-radius: 3px !important;
    font-weight: bold !important;
}}

/* Large chess pieces */
div[class*="st-key-board_cell_"] button p {{
    font-size: 48px !important;
    line-height: 1.1 !important;
    font-weight: 700 !important;
}}

/* New Game and other normal buttons */
div[data-testid="stSidebar"] div[data-testid="stButton"] button {{
    background-color: #49301F !important;
    color: {GOLD} !important;
    border: 1px solid #967044 !important;
    min-height: 45px !important;
    font-size: 16px !important;
}}

/* Right-side buttons */
div[data-testid="stMain"] div[data-testid="stButton"] button:not(
    div[class*="st-key-board_cell_"] button
) {{
    color: {CREAM};
}}

/* Status and information boxes */
div[data-testid="stAlert"] {{
    border-radius: 8px;
}}

/* Tables */
div[data-testid="stDataFrame"] {{
    color: {CREAM};
}}

/* Expanders */
div[data-testid="stExpander"] {{
    background-color: #2B1B13;
    border: 1px solid #8A6848;
    border-radius: 8px;
}}

div[data-testid="stExpander"] summary {{
    color: {CREAM};
}}

/* Dividers */
hr {{
    border-color: #76583D !important;
}}

/* Footer */
.footer {{
    color: #A9957D;
    font-size: 14px;
}}

{board_css}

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

    if selected is None:

        piece = board.piece_at(clicked)

        if piece and piece.color == chess.WHITE:
            st.session_state.selected_square = square_name

        return

    selected_index = chess.parse_square(selected)

    if clicked == selected_index:
        st.session_state.selected_square = None
        return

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
    '<div class="main-title">♟ Chess vs Groq AI</div>',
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

if st.session_state.pending_ai and not board.is_game_over():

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

                with st.container(key=f"board_cell_{square_name}"):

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
