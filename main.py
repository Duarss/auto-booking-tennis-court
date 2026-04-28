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
AUTH_FILE = BASE_DIR / "auth.json"

class AutoBookingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Auto Booking")
        self.root.geometry("660x800")
        self.root.resizable(False, False)

        self.build_ui()
        self.refresh_login_status()

    def build_ui(self):
        container = ttk.Frame(self.root, padding=16)
        container.pack(fill="both", expand=True)

        title = ttk.Label(
            container,
            text="Auto Booking Graha Four Fun",
            font=("Segoe UI", 14, "bold")
        )
        title.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 16))

        ttk.Label(container, text="Login Session", font=("Segoe UI", 10, "bold")).grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(0, 8)
        )

        ttk.Label(container, text="Username").grid(row=2, column=0, sticky="w", pady=6)
        self.username_var = tk.StringVar()
        ttk.Entry(container, textvariable=self.username_var, width=44).grid(row=2, column=1, sticky="w", pady=6)

        ttk.Label(container, text="Password").grid(row=3, column=0, sticky="w", pady=6)
        self.password_var = tk.StringVar()
        ttk.Entry(container, textvariable=self.password_var, show="*", width=44).grid(row=3, column=1, sticky="w", pady=6)

        self.login_button = ttk.Button(container, text="Login / Save Session", command=self.save_login_session)
        self.login_button.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(10, 4))

        self.session_status_var = tk.StringVar(value="Session: belum dicek")
        ttk.Label(container, textvariable=self.session_status_var).grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(4, 12)
        )

        separator_1 = ttk.Separator(container, orient="horizontal")
        separator_1.grid(row=6, column=0, columnspan=2, sticky="ew", pady=12)

        ttk.Label(container, text="Data Booking", font=("Segoe UI", 10, "bold")).grid(
            row=7, column=0, columnspan=2, sticky="w", pady=(0, 8)
        )

        ttk.Label(container, text="Court").grid(row=8, column=0, sticky="w", pady=6)
        self.court_var = tk.StringVar()
        self.court_combo = ttk.Combobox(
            container,
            textvariable=self.court_var,
            values=[],
            width=41,
            state="disabled",
        )
        self.court_combo.grid(row=8, column=1, sticky="w", pady=6)

        self.refresh_court_button = ttk.Button(
            container,
            text="Refresh Court List",
            command=self.refresh_court_options
        )
        self.refresh_court_button.grid(row=9, column=0, columnspan=2, sticky="ew", pady=(4, 8))

        ttk.Label(container, text="Tanggal Booking").grid(row=10, column=0, sticky="w", pady=6)
        self.date_var = tk.StringVar(value="2026-05-01")
        self.date_entry = ttk.Entry(container, textvariable=self.date_var, width=44)
        self.date_entry.grid(row=10, column=1, sticky="w", pady=6)

        ttk.Label(container, text="Format: YYYY-MM-DD, contoh: 2026-05-01").grid(row=11, column=1, sticky="w")

        ttk.Label(container, text="Jam Mulai Booking").grid(row=12, column=0, sticky="w", pady=6)
        self.time_var = tk.StringVar(value="09:00")
        self.time_entry = ttk.Entry(container, textvariable=self.time_var, width=44)
        self.time_entry.grid(row=12, column=1, sticky="w", pady=6)

        ttk.Label(container, text="Contoh: 09:00, otomatis jadi 09:00 - 10:00").grid(row=13, column=1, sticky="w")

        separator_2 = ttk.Separator(container, orient="horizontal")
        separator_2.grid(row=14, column=0, columnspan=2, sticky="ew", pady=14)

        ttk.Label(container, text="Jadwal Eksekusi", font=("Segoe UI", 10, "bold")).grid(
            row=15, column=0, columnspan=2, sticky="w", pady=(0, 8)
        )

        ttk.Label(container, text="Tanggal Eksekusi").grid(row=16, column=0, sticky="w", pady=6)
        self.execute_date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        self.execute_date_entry = ttk.Entry(container, textvariable=self.execute_date_var, width=44)
        self.execute_date_entry.grid(row=16, column=1, sticky="w", pady=6)

        ttk.Label(container, text="Format: YYYY-MM-DD").grid(row=17, column=1, sticky="w")

        ttk.Label(container, text="Jam Eksekusi").grid(row=18, column=0, sticky="w", pady=6)
        self.execute_time_var = tk.StringVar(value="07:59:00")
        self.execute_time_entry = ttk.Entry(container, textvariable=self.execute_time_var, width=44)
        self.execute_time_entry.grid(row=18, column=1, sticky="w", pady=6)

        ttk.Label(container, text="Format: HH:MM:SS").grid(row=19, column=1, sticky="w")

        info_text = (
            "Catatan:\n"
            "- Login / Save Session wajib dilakukan dulu.\n"
            "- Court list diambil real-time dari website.\n"
            "- config.json tidak menyimpan username/password.\n"
            "- Schedule Booking akan dibuat ke Windows Task Scheduler.\n"
            "- Setelah dijadwalkan, aplikasi boleh ditutup."
        )
        ttk.Label(container, text=info_text).grid(row=20, column=0, columnspan=2, sticky="w", pady=(12, 4))

        button_frame = ttk.Frame(container)
        button_frame.grid(row=21, column=0, columnspan=2, sticky="ew", pady=(16, 8))

        self.run_now_button = ttk.Button(button_frame, text="Run Now", command=self.start_booking_now)
        self.run_now_button.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.schedule_button = ttk.Button(button_frame, text="Schedule Booking", command=self.schedule_booking)
        self.schedule_button.pack(side="left", fill="x", expand=True, padx=(6, 0))

        ttk.Label(container, text="Log Status").grid(row=22, column=0, columnspan=2, sticky="w", pady=(12, 4))
        self.log_box = tk.Text(container, height=12, width=78, state="disabled")
        self.log_box.grid(row=23, column=0, columnspan=2, sticky="nsew")

    def refresh_login_status(self):
        if AUTH_FILE.exists():
            self.session_status_var.set("Session: auth.json ditemukan")
            self.set_booking_controls_state("normal")
            self.refresh_court_options()
        else:
            self.session_status_var.set("Session: belum ada. Silakan Login / Save Session dulu.")
            self.set_booking_controls_state("disabled")

    def set_booking_controls_state(self, state):
        self.court_combo.config(state="readonly" if state == "normal" else "disabled")
        self.refresh_court_button.config(state=state)
        self.date_entry.config(state=state)
        self.time_entry.config(state=state)
        self.execute_date_entry.config(state=state)
        self.execute_time_entry.config(state=state)
        self.run_now_button.config(state=state)
        self.schedule_button.config(state=state)

    def save_login_session(self):
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()

        if not username or not password:
            messagebox.showerror("Login belum lengkap", "Username dan password wajib diisi.")
            return

        self.login_button.config(state="disabled")
        self.log("Mulai login dan menyimpan session...")

        thread = threading.Thread(
            target=self.save_login_session_worker,
            args=(username, password),
            daemon=True,
        )
        thread.start()

    def save_login_session_worker(self, username, password):
        try:
            bot = BookingBot(logger=self.log, headless=False)
            bot.save_session(username, password)

            self.root.after(0, self.refresh_login_status)
            self.root.after(0, lambda: messagebox.showinfo("Login berhasil", "Session berhasil disimpan."))
        except Exception as exc:
            self.log(f"Login gagal: {exc}")
            self.root.after(0, lambda: messagebox.showerror("Login gagal", str(exc)))
        finally:
            self.root.after(0, lambda: self.login_button.config(state="normal"))

    def refresh_court_options(self):
        if not AUTH_FILE.exists():
            messagebox.showerror("Belum login", "Silakan Login / Save Session dulu.")
            return

        self.refresh_court_button.config(state="disabled")
        self.log("Mengambil daftar court...")

        thread = threading.Thread(
            target=self.refresh_court_options_worker,
            daemon=True,
        )
        thread.start()

    def refresh_court_options_worker(self):
        try:
            bot = BookingBot(logger=self.log, headless=False)
            court_options = bot.get_court_options()

            if not court_options:
                raise RuntimeError("Daftar court kosong.")

            self.root.after(0, lambda: self.apply_court_options(court_options))
        except Exception as exc:
            self.log(f"Gagal mengambil daftar court: {exc}")
            self.root.after(0, lambda: messagebox.showerror("Gagal ambil court", str(exc)))
        finally:
            self.root.after(0, lambda: self.refresh_court_button.config(state="normal"))

    def apply_court_options(self, court_options):
        self.court_combo.config(values=court_options)

        current_value = self.court_var.get().strip()
        if current_value in court_options:
            self.court_var.set(current_value)
        else:
            self.court_var.set(court_options[0])

        self.log(f"Daftar court berhasil dimuat: {len(court_options)} item")

    def get_form_data(self):
        if not AUTH_FILE.exists():
            messagebox.showerror("Belum login", "Silakan Login / Save Session dulu.")
            return None

        court = self.court_var.get().strip()
        date_text = self.date_var.get().strip()
        start_time = self.time_var.get().strip()

        if not court or not date_text or not start_time:
            messagebox.showerror("Data belum lengkap", "Court, tanggal booking, dan jam booking wajib diisi.")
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

    def get_python_executable(self):
        python_exe = BASE_DIR / "venv" / "Scripts" / "python.exe"

        if python_exe.exists():
            return python_exe

        raise RuntimeError(f"Python venv tidak ditemukan: {python_exe}")

    def create_windows_task(self, execute_at):
        python_exe = self.get_python_executable()
        run_script = BASE_DIR / "run_scheduler.py"

        if not run_script.exists():
            raise RuntimeError(f"run_scheduler.py tidak ditemukan: {run_script}")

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

        try:
            self.save_config(config)
        except Exception as exc:
            messagebox.showerror("Gagal simpan config", str(exc))
            return

        self.set_booking_controls_state("disabled")
        self.log("Mulai proses booking sekarang via runner...")

        thread = threading.Thread(
            target=self.run_scheduler_worker,
            daemon=True,
        )
        thread.start()

    def run_scheduler_worker(self):
        try:
            python_exe = self.get_python_executable()
            run_script = BASE_DIR / "run_scheduler.py"

            result = subprocess.run(
                [str(python_exe), str(run_script)],
                cwd=str(BASE_DIR),
                capture_output=True,
                text=True,
                shell=False
            )

            if result.stdout:
                self.log(result.stdout.strip())

            if result.returncode != 0:
                raise RuntimeError(result.stderr or result.stdout or "Runner gagal dijalankan.")

            self.log("Selesai.")
        except Exception as exc:
            self.log(f"Gagal: {exc}")
            self.root.after(0, lambda: messagebox.showerror("Booking gagal", str(exc)))
        finally:
            self.root.after(0, self.refresh_login_status)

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