#!/bin/bash
python -m venv venv
source venv/bin/activate
pip install fastapi uvicorn openai httpx jinja2 python-dotenv python-telegram-bot
uvicorn main.py:app --host 0.0.0.0 --port 8000