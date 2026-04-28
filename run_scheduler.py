import json
from pathlib import Path

from booking import BookingBot

BASE_DIR = Path(__file__).resolve().parent
CONFIG_FILE = BASE_DIR / "config.json"
AUTH_FILE = BASE_DIR / "auth.json"

def main():
    print("=== Auto Booking Runner ===")

    if not AUTH_FILE.exists():
        raise FileNotFoundError(
            f"auth.json tidak ditemukan: {AUTH_FILE}\n"
            "Silakan login dulu dari aplikasi."
        )

    if not CONFIG_FILE.exists():
        raise FileNotFoundError(
            f"config.json tidak ditemukan: {CONFIG_FILE}"
        )

    print("Membaca config...")

    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        config = json.load(f)

    required_keys = ["court", "booking_date", "booking_time"]

    for key in required_keys:
        if key not in config:
            raise RuntimeError(f"Config tidak valid, missing key: {key}")

    print("Menjalankan booking...")

    bot = BookingBot(logger=print, headless=False)

    bot.run(
        court_label=config["court"],
        date_text=config["booking_date"],
        time_text=config["booking_time"],
    )

    print("=== Booking selesai ===")

if __name__ == "__main__":
    main()