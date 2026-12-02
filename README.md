
# Chess Game vs Groq AI

A Python-based chess game where a human player competes against an AI opponent powered by the Groq API.

## Features

- Human vs AI chess gameplay
- White vs Black
- Legal move validation
- Check and checkmate detection
- Castling
- En passant
- Automatic queen promotion
- Move history
- New Game option
- AI move retry when API requests fail

## Technologies

- Python
- Streamlit
- python-chess
- Groq API

## Project Structure

- app.py
- chess_engine.py
- groq_ai.py
- requirements.txt
- README.md
- .gitignore

## Deployment

1. Upload all project files to GitHub.
2. Open https://share.streamlit.io/
3. Sign in with GitHub.
4. Select Create App.
5. Select this repository.
6. Set the main file path to app.py.
7. Open Advanced Settings and add your Streamlit Secrets.
8. Deploy the application.

## Streamlit Secrets

Configure the following values in Streamlit Cloud:

GROQ_API_KEY = "your-new-groq-api-key"
GROQ_MODEL = "openai/gpt-oss-120b"

Never upload your real API key to GitHub.

## How It Works

1. The human player makes a move.
2. python-chess validates the move.
3. The board position and legal moves are sent to Groq.
4. Groq selects a move.
5. python-chess validates and applies the AI move.
6. The updated board is displayed.

The chess rules are managed by python-chess.
Groq generates the AI's move choice.
