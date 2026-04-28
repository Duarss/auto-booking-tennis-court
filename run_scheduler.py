import json
from pathlib import Path

from booking import BookingBot

BASE_DIR = Path(__file__).resolve().parent
CONFIG_FILE = BASE_DIR / "config.json"
AUTH_FILE = BASE_DIR / "auth.json"

def main():
    if not AUTH_FILE.exists():
        raise FileNotFoundError(f"auth.json tidak ditemukan: {AUTH_FILE}. Silakan login dulu dari aplikasi.")

    if not CONFIG_FILE.exists():
        raise FileNotFoundError(f"config.json tidak ditemukan: {CONFIG_FILE}")

    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        config = json.load(f)

    bot = BookingBot(logger=print, headless=False)

    bot.run(
        court_label=config["court"],
        date_text=config["booking_date"],
        time_text=config["booking_time"],
    )

if __name__ == "__main__":
    main()