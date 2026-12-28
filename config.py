"""Asosiy sozlamalar. Odatda faqat shu faylni o'zgartirasiz."""
import os

LANGUAGE = "English (simple American English)"   # o'zbekcha uchun: "o'zbek tili (lotin yozuvi)"
AGE = "3-7"
BRAND = "Popalino"
HANDLE = os.getenv("IG_HANDLE", "")          # rasm pastida ko'rinadi, masalan @popalinokids
MODEL = os.getenv("CLAUDE_MODEL") or "claude-sonnet-5-6"
VOICE = "en-US-AnaNeural"                    # boshqalar: en-US-JennyNeural, uz-UZ-MadinaNeural
GRAPH = "https://graph.instagram.com/v26.0"

# Haftaning har kuni uchun yo'nalish: dushanba ... yakshanba
REEL_THEMES = ["a fun animal fact", "counting from 1 to 5", "colors", "good habits and manners",
               "nature and seasons", "jobs people do", "a tiny original story about friendship"]
POST_THEMES = ["fruits and vegetables", "animals", "shapes and colors", "vehicles",
               "everyday good habits", "feelings", "safe indoor games for families"]
