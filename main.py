import json
import subprocess
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
from pathlib import Path

from booking import BookingBot


BASE_DIR = Path(__file__).resolve().parent
CONFIG_FILE = BASE_DIR / "config.json"

COURT_OPTIONS = [
    "L0001 - Basket - Blok P",
    "L0002 - Tennis - Blok A1",
    "L0003 - Tennis - Blok A2",
    "L0004 - Tennis - Blok P",
]


class AutoBookingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Auto Booking")
        self.root.geometry("640x680")
        self.root.resizable(False, False)

        self.build_ui()

    def build_ui(self):
        container = ttk.Frame(self.root, padding=16)
        container.pack(fill="both", expand=True)

        title = ttk.Label(
            container,
            text="Auto Booking Graha Four Fun",
            font=("Segoe UI", 14, "bold")
        )
        title.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 16))

        ttk.Label(container, text="Username").grid(row=1, column=0, sticky="w", pady=6)
        self.username_var = tk.StringVar()
        ttk.Entry(container, textvariable=self.username_var, width=44).grid(row=1, column=1, sticky="w", pady=6)

        ttk.Label(container, text="Password").grid(row=2, column=0, sticky="w", pady=6)
        self.password_var = tk.StringVar()
        ttk.Entry(container, textvariable=self.password_var, show="*", width=44).grid(row=2, column=1, sticky="w", pady=6)

        ttk.Label(container, text="Court").grid(row=3, column=0, sticky="w", pady=6)
        self.court_var = tk.StringVar(value=COURT_OPTIONS[1])
        ttk.Combobox(
            container,
            textvariable=self.court_var,
            values=COURT_OPTIONS,
            width=41,
            state="readonly",
        ).grid(row=3, column=1, sticky="w", pady=6)

        ttk.Label(container, text="Tanggal Booking").grid(row=4, column=0, sticky="w", pady=6)
        self.date_var = tk.StringVar(value="2026-05-01")
        ttk.Entry(container, textvariable=self.date_var, width=44).grid(row=4, column=1, sticky="w", pady=6)

        ttk.Label(container, text="Format: YYYY-MM-DD, contoh: 2026-05-01").grid(row=5, column=1, sticky="w")

        ttk.Label(container, text="Jam Mulai Booking").grid(row=6, column=0, sticky="w", pady=6)
        self.time_var = tk.StringVar(value="09:00")
        ttk.Entry(container, textvariable=self.time_var, width=44).grid(row=6, column=1, sticky="w", pady=6)

        ttk.Label(container, text="Contoh: 09:00, otomatis jadi 09:00 - 10:00").grid(row=7, column=1, sticky="w")

        separator = ttk.Separator(container, orient="horizontal")
        separator.grid(row=8, column=0, columnspan=2, sticky="ew", pady=14)

        ttk.Label(container, text="Tanggal Eksekusi").grid(row=9, column=0, sticky="w", pady=6)
        self.execute_date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        ttk.Entry(container, textvariable=self.execute_date_var, width=44).grid(row=9, column=1, sticky="w", pady=6)

        ttk.Label(container, text="Format: YYYY-MM-DD").grid(row=10, column=1, sticky="w")

        ttk.Label(container, text="Jam Eksekusi").grid(row=11, column=0, sticky="w", pady=6)
        self.execute_time_var = tk.StringVar(value="07:59:00")
        ttk.Entry(container, textvariable=self.execute_time_var, width=44).grid(row=11, column=1, sticky="w", pady=6)

        ttk.Label(container, text="Format: HH:MM:SS").grid(row=12, column=1, sticky="w")

        info_text = (
            "Catatan:\n"
            "- Opsi jam booking baru muncul setelah tanggal booking dipilih.\n"
            "- Schedule Booking akan dibuat ke Windows Task Scheduler.\n"
            "- Setelah dijadwalkan, aplikasi boleh ditutup."
        )
        ttk.Label(container, text=info_text).grid(row=13, column=0, columnspan=2, sticky="w", pady=(12, 4))

        button_frame = ttk.Frame(container)
        button_frame.grid(row=14, column=0, columnspan=2, sticky="ew", pady=(16, 8))

        self.run_now_button = ttk.Button(button_frame, text="Run Now", command=self.start_booking_now)
        self.run_now_button.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.schedule_button = ttk.Button(button_frame, text="Schedule Booking", command=self.schedule_booking)
        self.schedule_button.pack(side="left", fill="x", expand=True, padx=(6, 0))

        ttk.Label(container, text="Log Status").grid(row=15, column=0, columnspan=2, sticky="w", pady=(12, 4))
        self.log_box = tk.Text(container, height=14, width=76, state="disabled")
        self.log_box.grid(row=16, column=0, columnspan=2, sticky="nsew")

    def get_form_data(self):
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()
        court = self.court_var.get().strip()
        date_text = self.date_var.get().strip()
        start_time = self.time_var.get().strip()

        if not username or not password or not court or not date_text or not start_time:
            messagebox.showerror("Data belum lengkap", "Semua field wajib diisi.")
            return None

        try:
            datetime.strptime(date_text, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror(
                "Format tanggal salah",
                "Gunakan format tanggal YYYY-MM-DD, contoh: 2026-05-01."
            )
            return None

        try:
            start_dt = datetime.strptime(start_time, "%H:%M")
            end_dt = start_dt + timedelta(hours=1)
            time_text = f"{start_dt.strftime('%H:%M')} - {end_dt.strftime('%H:%M')}"
        except ValueError:
            messagebox.showerror("Format jam salah", "Gunakan format jam HH:MM, contoh: 09:00.")
            return None

        return {
            "username": username,
            "password": password,
            "court": court,
            "booking_date": date_text,
            "booking_time": time_text,
        }

    def get_execute_datetime(self):
        execute_date = self.execute_date_var.get().strip()
        execute_time = self.execute_time_var.get().strip()

        try:
            execute_at = datetime.strptime(
                f"{execute_date} {execute_time}",
                "%Y-%m-%d %H:%M:%S"
            )
        except ValueError:
            messagebox.showerror(
                "Format jadwal salah",
                "Gunakan format tanggal YYYY-MM-DD dan jam HH:MM:SS."
            )
            return None

        if execute_at <= datetime.now():
            messagebox.showerror("Jadwal tidak valid", "Waktu eksekusi harus lebih besar dari waktu sekarang.")
            return None

        return execute_at

    def save_config(self, config):
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=4)

        self.log(f"Config disimpan: {CONFIG_FILE}")

    def create_windows_task(self, execute_at):
        python_exe = BASE_DIR / "venv" / "Scripts" / "python.exe"
        run_script = BASE_DIR / "run_booking.py"

        if not python_exe.exists():
            raise RuntimeError(f"Python venv tidak ditemukan: {python_exe}")

        if not run_script.exists():
            raise RuntimeError(f"run_booking.py tidak ditemukan: {run_script}")

        task_name = "AutoBookingGrahaFourFun"

        task_command = f'"{python_exe}" "{run_script}"'

        command = [
            "schtasks",
            "/Create",
            "/TN", task_name,
            "/TR", task_command,
            "/SC", "ONCE",
            "/ST", execute_at.strftime("%H:%M"),
            "/SD", execute_at.strftime("%m/%d/%Y"),
            "/F",
        ]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            shell=False
        )

        if result.returncode != 0:
            raise RuntimeError(result.stderr or result.stdout)

        self.log("Windows Task Scheduler berhasil dibuat.")
        self.log(f"Task Name: {task_name}")
        self.log(f"Execute At: {execute_at.strftime('%Y-%m-%d %H:%M:%S')}")

    def start_booking_now(self):
        config = self.get_form_data()
        if not config:
            return

        self.set_buttons_state("disabled")
        self.log("Mulai proses booking sekarang...")

        thread = threading.Thread(
            target=self.run_booking_worker,
            args=(config,),
            daemon=True,
        )
        thread.start()

    def schedule_booking(self):
        config = self.get_form_data()
        if not config:
            return

        execute_at = self.get_execute_datetime()
        if not execute_at:
            return

        try:
            self.save_config(config)
            self.create_windows_task(execute_at)
            messagebox.showinfo(
                "Schedule berhasil",
                "Booking berhasil dijadwalkan ke Windows Task Scheduler.\nAplikasi boleh ditutup."
            )
        except Exception as exc:
            self.log(f"Gagal membuat schedule: {exc}")
            messagebox.showerror("Schedule gagal", str(exc))

    def run_booking_worker(self, config):
        try:
            bot = BookingBot(logger=self.log, headless=False)
            bot.run(
                username=config["username"],
                password=config["password"],
                court_label=config["court"],
                date_text=config["booking_date"],
                time_text=config["booking_time"],
            )
            self.log("Selesai.")
        except Exception as exc:
            self.log(f"Gagal: {exc}")
            self.root.after(0, lambda: messagebox.showerror("Booking gagal", str(exc)))
        finally:
            self.root.after(0, lambda: self.set_buttons_state("normal"))

    def set_buttons_state(self, state):
        self.run_now_button.config(state=state)
        self.schedule_button.config(state=state)

    def log(self, message):
        self.root.after(0, self._append_log, message)

    def _append_log(self, message):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_box.config(state="normal")
        self.log_box.insert("end", f"[{timestamp}] {message}\n")
        self.log_box.see("end")
        self.log_box.config(state="disabled")


if __name__ == "__main__":
    root = tk.Tk()
    app = AutoBookingApp(root)
    root.mainloop()