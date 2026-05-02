import argparse
import json
from pathlib import Path

from booking import BookingBot

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, help="Path ke file booking config JSON")
    args = parser.parse_args()

    config_path = Path(args.config).resolve()

    if not config_path.exists():
        raise FileNotFoundError(f"Config tidak ditemukan: {config_path}")

    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    required_keys = ["auth_file", "court", "booking_date", "booking_time"]

    for key in required_keys:
        if key not in config:
            raise RuntimeError(f"Config tidak valid. Missing key: {key}")

    bot = BookingBot(logger=print, headless=False)

    bot.run(
        auth_file=config["auth_file"],
        court_label=config["court"],
        date_text=config["booking_date"],
        time_text=config["booking_time"],
    )

if __name__ == "__main__":
    main()