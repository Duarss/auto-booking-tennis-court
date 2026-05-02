import json
import subprocess
import threading
import sys
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
from pathlib import Path

from booking import BookingBot

def is_frozen_app():
    return getattr(sys, "frozen", False)

def get_base_dir():
    if is_frozen_app():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent

BASE_DIR = get_base_dir()
TASKS_DIR = BASE_DIR / "tasks"

class AutoBookingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Auto Booking")
        self.root.geometry("660x760")
        self.root.resizable(False, False)
        self.center_window(660, 660)

        TASKS_DIR.mkdir(parents=True, exist_ok=True)

        self.username_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.court_var = tk.StringVar()
        self.date_var = tk.StringVar(value="2026-05-01")
        self.time_var = tk.StringVar(value="09:00")
        self.execute_date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        self.execute_time_var = tk.StringVar(value="07:59:00")

        self.court_options = []

        self.container = ttk.Frame(self.root, padding=16)
        self.container.pack(fill="both", expand=True)

        self.show_login_page()

    def center_window(self, width, height):
        self.root.update_idletasks()

        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()

        x = int((screen_width / 2) - (width / 2))
        y = int((screen_height / 2) - (height / 2))

        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def clear_page(self):
        for widget in self.container.winfo_children():
            widget.destroy()

    def show_login_page(self):
        self.clear_page()

        title = ttk.Label(
            self.container,
            text="Auto Booking Graha Four Fun",
            font=("Segoe UI", 14, "bold")
        )
        title.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 20))

        ttk.Label(
            self.container,
            text="Login",
            font=("Segoe UI", 11, "bold")
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 12))

        ttk.Label(self.container, text="Username").grid(row=2, column=0, sticky="w", pady=6)
        ttk.Entry(
            self.container,
            textvariable=self.username_var,
            width=44
        ).grid(row=2, column=1, sticky="w", pady=6)

        ttk.Label(self.container, text="Password").grid(row=3, column=0, sticky="w", pady=6)
        ttk.Entry(
            self.container,
            textvariable=self.password_var,
            show="*",
            width=44
        ).grid(row=3, column=1, sticky="w", pady=6)

        info_text = (
            "Catatan:\n"
            "- Username/password hanya digunakan untuk membuat session booking.\n"
            "- Credential tidak disimpan ke config.\n"
            "- Setelah login berhasil, kamu akan masuk ke halaman booking."
        )
        ttk.Label(self.container, text=info_text).grid(
            row=4,
            column=0,
            columnspan=2,
            sticky="w",
            pady=(14, 8)
        )

        self.login_button = ttk.Button(
            self.container,
            text="Login & Continue",
            command=self.login_and_continue
        )
        self.login_button.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(12, 8))

        ttk.Label(self.container, text="Log Status").grid(
            row=6,
            column=0,
            columnspan=2,
            sticky="w",
            pady=(18, 4)
        )

        self.log_box = tk.Text(self.container, height=18, width=78, state="disabled")
        self.log_box.grid(row=7, column=0, columnspan=2, sticky="nsew")

    def show_booking_page(self):
        self.clear_page()

        title = ttk.Label(
            self.container,
            text="Auto Booking Graha Four Fun",
            font=("Segoe UI", 14, "bold")
        )
        title.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 16))

        ttk.Label(
            self.container,
            text="Data Booking",
            font=("Segoe UI", 11, "bold")
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 12))

        ttk.Label(self.container, text="Court").grid(row=2, column=0, sticky="w", pady=6)
        self.court_combo = ttk.Combobox(
            self.container,
            textvariable=self.court_var,
            values=self.court_options,
            width=41,
            state="readonly",
        )
        self.court_combo.grid(row=2, column=1, sticky="w", pady=6)

        self.refresh_court_button = ttk.Button(
            self.container,
            text="Refresh Court List",
            command=self.refresh_court_options
        )
        self.refresh_court_button.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(4, 8))

        ttk.Label(self.container, text="Tanggal Booking").grid(row=4, column=0, sticky="w", pady=6)
        ttk.Entry(
            self.container,
            textvariable=self.date_var,
            width=44
        ).grid(row=4, column=1, sticky="w", pady=6)

        ttk.Label(
            self.container,
            text="Format: YYYY-MM-DD, contoh: 2026-05-01"
        ).grid(row=5, column=1, sticky="w")

        ttk.Label(self.container, text="Jam Mulai Booking").grid(row=6, column=0, sticky="w", pady=6)
        ttk.Entry(
            self.container,
            textvariable=self.time_var,
            width=44
        ).grid(row=6, column=1, sticky="w", pady=6)

        ttk.Label(
            self.container,
            text="Contoh: 09:00, otomatis jadi 09:00 - 10:00"
        ).grid(row=7, column=1, sticky="w")

        ttk.Separator(self.container, orient="horizontal").grid(
            row=8,
            column=0,
            columnspan=2,
            sticky="ew",
            pady=14
        )

        ttk.Label(
            self.container,
            text="Jadwal Eksekusi",
            font=("Segoe UI", 11, "bold")
        ).grid(row=9, column=0, columnspan=2, sticky="w", pady=(0, 12))

        ttk.Label(self.container, text="Tanggal Eksekusi").grid(row=10, column=0, sticky="w", pady=6)
        ttk.Entry(
            self.container,
            textvariable=self.execute_date_var,
            width=44
        ).grid(row=10, column=1, sticky="w", pady=6)

        ttk.Label(
            self.container,
            text="Format: YYYY-MM-DD"
        ).grid(row=11, column=1, sticky="w")

        ttk.Label(self.container, text="Jam Eksekusi").grid(row=12, column=0, sticky="w", pady=6)
        ttk.Entry(
            self.container,
            textvariable=self.execute_time_var,
            width=44
        ).grid(row=12, column=1, sticky="w", pady=6)

        ttk.Label(
            self.container,
            text="Format: HH:MM:SS"
        ).grid(row=13, column=1, sticky="w")

        info_text = (
            "Catatan:\n"
            "- Booking hanya bisa dieksekusi pada hari Senin atau Selasa.\n"
            "- Setiap schedule punya config dan session sendiri.\n"
            "- Bisa membuat banyak jadwal tanpa saling menimpa.\n"
            "- Setelah schedule dibuat, aplikasi boleh ditutup."
        )
        ttk.Label(self.container, text=info_text).grid(
            row=14,
            column=0,
            columnspan=2,
            sticky="w",
            pady=(12, 4)
        )

        button_frame = ttk.Frame(self.container)
        button_frame.grid(row=15, column=0, columnspan=2, sticky="ew", pady=(16, 8))

        self.back_button = ttk.Button(button_frame, text="Back to Login", command=self.show_login_page)
        self.back_button.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.run_now_button = ttk.Button(button_frame, text="Run Now", command=self.start_booking_now)
        self.run_now_button.pack(side="left", fill="x", expand=True, padx=(6, 6))

        self.schedule_button = ttk.Button(button_frame, text="Schedule Booking", command=self.schedule_booking)
        self.schedule_button.pack(side="left", fill="x", expand=True, padx=(6, 0))

        ttk.Label(self.container, text="Log Status").grid(
            row=16,
            column=0,
            columnspan=2,
            sticky="w",
            pady=(12, 4)
        )

        self.log_box = tk.Text(self.container, height=13, width=78, state="disabled")
        self.log_box.grid(row=17, column=0, columnspan=2, sticky="nsew")

        if self.court_options and not self.court_var.get():
            self.court_var.set(self.court_options[0])

    def login_and_continue(self):
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()

        if not username or not password:
            messagebox.showerror("Login belum lengkap", "Username dan password wajib diisi.")
            return

        self.login_button.config(state="disabled")
        self.log("Login dan mengambil daftar court...")

        thread = threading.Thread(
            target=self.login_and_continue_worker,
            args=(username, password),
            daemon=True,
        )
        thread.start()

    def login_and_continue_worker(self, username, password):
        try:
            bot = BookingBot(logger=self.log, headless=False)
            courts = bot.get_court_options_with_login(username, password)

            if not courts:
                raise RuntimeError("Daftar court kosong.")

            self.court_options = courts
            self.court_var.set(courts[0])

            self.root.after(0, self.show_booking_page)
            self.root.after(0, lambda: messagebox.showinfo("Login berhasil", "Login berhasil. Silakan isi data booking."))

        except Exception as exc:
            self.log(f"Login gagal: {exc}")
            self.root.after(0, lambda: messagebox.showerror("Login gagal", str(exc)))
        finally:
            self.root.after(0, lambda: self.login_button.config(state="normal"))

    def refresh_court_options(self):
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()

        if not username or not password:
            messagebox.showerror("Login belum lengkap", "Isi username dan password dulu.")
            return

        self.refresh_court_button.config(state="disabled")
        self.log("Mengambil ulang daftar court...")

        thread = threading.Thread(
            target=self.refresh_court_options_worker,
            args=(username, password),
            daemon=True,
        )
        thread.start()

    def refresh_court_options_worker(self, username, password):
        try:
            bot = BookingBot(logger=self.log, headless=False)
            courts = bot.get_court_options_with_login(username, password)

            if not courts:
                raise RuntimeError("Daftar court kosong.")

            self.root.after(0, lambda: self.apply_court_options(courts))

        except Exception as exc:
            self.log(f"Gagal mengambil court: {exc}")
            self.root.after(0, lambda: messagebox.showerror("Gagal ambil court", str(exc)))
        finally:
            self.root.after(0, lambda: self.refresh_court_button.config(state="normal"))

    def apply_court_options(self, courts):
        self.court_options = courts
        self.court_combo.config(values=courts)

        current = self.court_var.get().strip()
        if current in courts:
            self.court_var.set(current)
        else:
            self.court_var.set(courts[0])

        self.log(f"Daftar court berhasil dimuat: {len(courts)} item")

    def get_form_data(self):
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()
        court = self.court_var.get().strip()
        booking_date = self.date_var.get().strip()
        start_time = self.time_var.get().strip()

        if not username or not password:
            messagebox.showerror("Login belum lengkap", "Username dan password wajib diisi.")
            return None

        if not court or not booking_date or not start_time:
            messagebox.showerror("Data belum lengkap", "Court, tanggal, dan jam booking wajib diisi.")
            return None

        try:
            datetime.strptime(booking_date, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Format tanggal salah", "Gunakan format YYYY-MM-DD.")
            return None

        try:
            start_dt = datetime.strptime(start_time, "%H:%M")
            end_dt = start_dt + timedelta(hours=1)
            booking_time = f"{start_dt.strftime('%H:%M')} - {end_dt.strftime('%H:%M')}"
        except ValueError:
            messagebox.showerror("Format jam salah", "Gunakan format HH:MM, contoh: 09:00.")
            return None

        return {
            "username": username,
            "password": password,
            "court": court,
            "booking_date": booking_date,
            "booking_time": booking_time,
        }

    def is_booking_execution_day_allowed(self, execute_at):
        # Monday = 0, Tuesday = 1
        return execute_at.weekday() in [0, 1]

    def get_execute_datetime(self):
        execute_date = self.execute_date_var.get().strip()
        execute_time = self.execute_time_var.get().strip()

        try:
            execute_at = datetime.strptime(
                f"{execute_date} {execute_time}",
                "%Y-%m-%d %H:%M:%S"
            )
        except ValueError:
            messagebox.showerror("Format jadwal salah", "Gunakan YYYY-MM-DD dan HH:MM:SS.")
            return None

        if execute_at <= datetime.now():
            messagebox.showerror("Jadwal tidak valid", "Waktu eksekusi harus lebih besar dari sekarang.")
            return None

        if not self.is_booking_execution_day_allowed(execute_at):
            messagebox.showerror(
                "Hari eksekusi tidak valid",
                "Booking hanya bisa dieksekusi pada hari Senin atau Selasa."
            )
            return None

        return execute_at

    def make_task_id(self, execute_at):
        return execute_at.strftime("%Y%m%d_%H%M%S")

    def create_booking_files(self, form_data, task_id):
        auth_file = TASKS_DIR / f"auth_{task_id}.json"
        config_file = TASKS_DIR / f"booking_{task_id}.json"

        self.log("Membuat session khusus booking ini...")

        bot = BookingBot(logger=self.log, headless=False)
        bot.save_session(
            username=form_data["username"],
            password=form_data["password"],
            auth_file=str(auth_file),
        )

        config = {
            "auth_file": str(auth_file),
            "court": form_data["court"],
            "booking_date": form_data["booking_date"],
            "booking_time": form_data["booking_time"],
        }

        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=4)

        self.log(f"Config booking dibuat: {config_file}")

        return config_file

    def get_runner_command(self, config_file):
        if is_frozen_app():
            runner_exe = BASE_DIR / "AutoBookingRunner.exe"
            if not runner_exe.exists():
                raise RuntimeError(f"AutoBookingRunner.exe tidak ditemukan: {runner_exe}")
            return [str(runner_exe), "--config", str(config_file)]

        python_exe = BASE_DIR / "venv" / "Scripts" / "python.exe"
        runner_py = BASE_DIR / "run_scheduler.py"

        if not python_exe.exists():
            raise RuntimeError(f"Python venv tidak ditemukan: {python_exe}")

        if not runner_py.exists():
            raise RuntimeError(f"run_scheduler.py tidak ditemukan: {runner_py}")

        return [str(python_exe), str(runner_py), "--config", str(config_file)]

    def create_windows_task(self, execute_at, config_file, task_id):
        runner_command = self.get_runner_command(config_file)
        task_command = " ".join(f'"{part}"' for part in runner_command)

        task_name = f"AutoBookingGrahaFourFun_{task_id}"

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

        result = subprocess.run(command, capture_output=True, text=True, shell=False)

        if result.returncode != 0:
            raise RuntimeError(result.stderr or result.stdout)

        self.log(f"Task Scheduler dibuat: {task_name}")

    def start_booking_now(self):
        if not self.is_booking_execution_day_allowed(datetime.now()):
            messagebox.showerror(
                "Hari eksekusi tidak valid",
                "Run Now hanya bisa dijalankan pada hari Senin atau Selasa."
            )
            return

        form_data = self.get_form_data()
        if not form_data:
            return

        task_id = datetime.now().strftime("%Y%m%d_%H%M%S")

        self.set_action_buttons_state("disabled")
        self.log("Menjalankan booking sekarang...")

        thread = threading.Thread(
            target=self.run_now_worker,
            args=(form_data, task_id),
            daemon=True,
        )
        thread.start()

    def run_now_worker(self, form_data, task_id):
        try:
            config_file = self.create_booking_files(form_data, task_id)
            runner_command = self.get_runner_command(config_file)

            result = subprocess.run(
                runner_command,
                cwd=str(BASE_DIR),
                capture_output=True,
                text=True,
                shell=False,
            )

            if result.stdout:
                self.log(result.stdout.strip())

            if result.returncode != 0:
                raise RuntimeError(result.stderr or result.stdout or "Runner gagal.")

            self.log("Booking selesai.")
        except Exception as exc:
            self.log(f"Gagal: {exc}")
            self.root.after(0, lambda: messagebox.showerror("Booking gagal", str(exc)))
        finally:
            self.root.after(0, lambda: self.set_action_buttons_state("normal"))

    def schedule_booking(self):
        form_data = self.get_form_data()
        if not form_data:
            return

        execute_at = self.get_execute_datetime()
        if not execute_at:
            return

        task_id = self.make_task_id(execute_at)

        self.set_action_buttons_state("disabled")
        self.log("Membuat schedule booking...")

        thread = threading.Thread(
            target=self.schedule_worker,
            args=(form_data, execute_at, task_id),
            daemon=True,
        )
        thread.start()

    def schedule_worker(self, form_data, execute_at, task_id):
        try:
            config_file = self.create_booking_files(form_data, task_id)
            self.create_windows_task(execute_at, config_file, task_id)

            self.root.after(
                0,
                lambda: messagebox.showinfo(
                    "Schedule berhasil",
                    "Booking berhasil dijadwalkan.\nAplikasi boleh ditutup."
                )
            )
        except Exception as exc:
            self.log(f"Gagal membuat schedule: {exc}")
            self.root.after(0, lambda: messagebox.showerror("Schedule gagal", str(exc)))
        finally:
            self.root.after(0, lambda: self.set_action_buttons_state("normal"))

    def set_action_buttons_state(self, state):
        self.run_now_button.config(state=state)
        self.schedule_button.config(state=state)
        self.refresh_court_button.config(state=state)
        self.back_button.config(state=state)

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