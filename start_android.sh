#!/bin/bash
pkg update -y && pkg upgrade -y
pkg install python git ffmpeg -y
pip install fastapi uvicorn openai httpx jinja2 python-dotenv python-telegram-bot
python main.py