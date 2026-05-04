import json
import subprocess
import threading
import sys
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
from pathlib import Path

import platform
import plistlib
import os

from tkcalendar import DateEntry
from booking import BookingBot

def is_frozen_app():
    return getattr(sys, "frozen", False)

def get_base_dir():
    if is_frozen_app():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent

def get_os_name():
    return platform.system().lower()

def is_windows():
    return get_os_name() == "windows"

def is_macos():
    return get_os_name() == "darwin"

def generate_time_options(interval_minutes=60):
    options = []
    current = datetime.strptime("00:00", "%H:%M")
    total_items = int((24 * 60) / interval_minutes)

    for _ in range(total_items):
        options.append(current.strftime("%H:%M"))
        current += timedelta(minutes=interval_minutes)

    return options

BASE_DIR = get_base_dir()
TASKS_DIR = BASE_DIR / "tasks"

BOOKING_TIME_OPTIONS = generate_time_options(interval_minutes=60)

class AutoBookingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Auto Booking")
        self.root.geometry("660x800")
        self.root.resizable(False, False)
        self.center_window(660, 800)

        TASKS_DIR.mkdir(parents=True, exist_ok=True)

        self.username_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.court_var = tk.StringVar()

        self.date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        self.time_var = tk.StringVar(value="00:00")

        self.run_mode_var = tk.StringVar(value="run_now")

        self.execute_date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        self.execute_hour_var = tk.StringVar(value="00")
        self.execute_minute_var = tk.StringVar(value="00")

        self.court_options = []
        self.schedule_widgets = []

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

    def show_error(self, title, message):
        self.root.after(
            0,
            lambda t=title, m=message: messagebox.showerror(t, m)
        )

    def show_info(self, title, message):
        self.root.after(
            0,
            lambda t=title, m=message: messagebox.showinfo(t, m)
        )

    def safe_set_widget_state(self, widget, state):
        try:
            if widget and widget.winfo_exists():
                widget.config(state=state)
        except tk.TclError:
            pass

    def create_log_box(self, row, height=12):
        log_frame = ttk.Frame(self.container)
        log_frame.grid(row=row, column=0, columnspan=2, sticky="nsew")

        self.log_box = tk.Text(
            log_frame,
            height=height,
            width=76,
            state="disabled",
            wrap="word"
        )
        self.log_box.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(
            log_frame,
            orient="vertical",
            command=self.log_box.yview
        )
        scrollbar.pack(side="right", fill="y")

        self.log_box.config(yscrollcommand=scrollbar.set)

    def show_login_page(self):
        self.clear_page()
        self.schedule_widgets = []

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

        self.create_log_box(row=7, height=18)

    def show_booking_page(self):
        self.clear_page()
        self.schedule_widgets = []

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
        self.booking_date_entry = DateEntry(
            self.container,
            textvariable=self.date_var,
            width=41,
            date_pattern="yyyy-mm-dd"
        )
        self.booking_date_entry.grid(row=4, column=1, sticky="w", pady=6)

        ttk.Label(
            self.container,
            text="Format otomatis: YYYY-MM-DD"
        ).grid(row=5, column=1, sticky="w")

        ttk.Label(self.container, text="Jam Mulai Booking").grid(row=6, column=0, sticky="w", pady=6)
        self.booking_time_combo = ttk.Combobox(
            self.container,
            textvariable=self.time_var,
            values=BOOKING_TIME_OPTIONS,
            width=41,
            state="readonly"
        )
        self.booking_time_combo.grid(row=6, column=1, sticky="w", pady=6)

        ttk.Label(
            self.container,
            text="Otomatis menjadi range 1 jam, contoh: 09:00 - 10:00"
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
            text="Mode Eksekusi",
            font=("Segoe UI", 11, "bold")
        ).grid(row=9, column=0, columnspan=2, sticky="w", pady=(0, 8))

        ttk.Radiobutton(
            self.container,
            text="Run Now",
            variable=self.run_mode_var,
            value="run_now",
            command=self.on_run_mode_changed
        ).grid(row=10, column=0, sticky="w", pady=4)

        ttk.Radiobutton(
            self.container,
            text="Scheduled Run",
            variable=self.run_mode_var,
            value="scheduled",
            command=self.on_run_mode_changed
        ).grid(row=10, column=1, sticky="w", pady=4)

        ttk.Label(
            self.container,
            text="Jadwal Eksekusi",
            font=("Segoe UI", 11, "bold")
        ).grid(row=11, column=0, columnspan=2, sticky="w", pady=(16, 8))

        self.execute_date_label = ttk.Label(self.container, text="Tanggal Eksekusi")
        self.execute_date_label.grid(row=12, column=0, sticky="w", pady=6)

        self.execute_date_entry = DateEntry(
            self.container,
            textvariable=self.execute_date_var,
            width=41,
            date_pattern="yyyy-mm-dd"
        )
        self.execute_date_entry.grid(row=12, column=1, sticky="w", pady=6)

        self.execute_date_hint = ttk.Label(
            self.container,
            text="Format otomatis: YYYY-MM-DD"
        )
        self.execute_date_hint.grid(row=13, column=1, sticky="w")

        self.execute_time_label = ttk.Label(self.container, text="Jam Eksekusi")
        self.execute_time_label.grid(row=14, column=0, sticky="w", pady=6)

        execute_time_frame = ttk.Frame(self.container)
        execute_time_frame.grid(row=14, column=1, sticky="w", pady=6)

        self.execute_hour_spinbox = ttk.Spinbox(
            execute_time_frame,
            from_=0,
            to=23,
            textvariable=self.execute_hour_var,
            width=6,
            wrap=True,
            format="%02.0f"
        )
        self.execute_hour_spinbox.pack(side="left")

        ttk.Label(execute_time_frame, text=" : ").pack(side="left")

        self.execute_minute_spinbox = ttk.Spinbox(
            execute_time_frame,
            from_=0,
            to=59,
            textvariable=self.execute_minute_var,
            width=6,
            wrap=True,
            format="%02.0f"
        )
        self.execute_minute_spinbox.pack(side="left")

        self.execute_time_hint = ttk.Label(
            self.container,
            text="Jam: 00-23, Menit: 00-59"
        )
        self.execute_time_hint.grid(row=15, column=1, sticky="w")

        self.schedule_widgets = [
            self.execute_date_label,
            self.execute_date_entry,
            self.execute_date_hint,
            self.execute_time_label,
            self.execute_hour_spinbox,
            self.execute_minute_spinbox,
            self.execute_time_hint,
        ]

        info_text = (
            "Catatan:\n"
            "- Run Now tidak membutuhkan tanggal/jam eksekusi.\n"
            "- Scheduled Run membutuhkan tanggal/jam eksekusi.\n"
            "- Booking hanya bisa dieksekusi pada hari Senin atau Selasa.\n"
            "- Setiap schedule punya config dan session sendiri."
        )
        ttk.Label(self.container, text=info_text).grid(
            row=16,
            column=0,
            columnspan=2,
            sticky="w",
            pady=(12, 4)
        )

        button_frame = ttk.Frame(self.container)
        button_frame.grid(row=17, column=0, columnspan=2, sticky="ew", pady=(16, 8))

        self.back_button = ttk.Button(button_frame, text="Back to Login", command=self.show_login_page)
        self.back_button.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.start_button = ttk.Button(button_frame, text="Start", command=self.start_action)
        self.start_button.pack(side="left", fill="x", expand=True, padx=(6, 0))

        ttk.Label(self.container, text="Log Status").grid(
            row=18,
            column=0,
            columnspan=2,
            sticky="w",
            pady=(12, 4)
        )

        self.create_log_box(row=19, height=12)

        if self.court_options and not self.court_var.get():
            self.court_var.set(self.court_options[0])

        if not self.time_var.get():
            self.time_var.set(BOOKING_TIME_OPTIONS[0])

        self.normalize_execute_time_fields()
        self.on_run_mode_changed()

    def normalize_execute_time_fields(self):
        try:
            hour = int(self.execute_hour_var.get())
        except ValueError:
            hour = 0

        try:
            minute = int(self.execute_minute_var.get())
        except ValueError:
            minute = 0

        hour = max(0, min(23, hour))
        minute = max(0, min(59, minute))

        self.execute_hour_var.set(f"{hour:02d}")
        self.execute_minute_var.set(f"{minute:02d}")

    def on_run_mode_changed(self):
        mode = self.run_mode_var.get()
        state = "normal" if mode == "scheduled" else "disabled"

        for widget in self.schedule_widgets:
            self.safe_set_widget_state(widget, state)

        if hasattr(self, "start_button"):
            if mode == "scheduled":
                self.start_button.config(text="Schedule Booking")
            else:
                self.start_button.config(text="Run Now")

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
        login_success = False

        try:
            bot = BookingBot(logger=self.log, headless=False)
            courts = bot.get_court_options_with_login(username, password)

            if not courts:
                raise RuntimeError("Daftar court kosong.")

            self.court_options = courts
            self.court_var.set(courts[0])

            login_success = True

            self.root.after(0, self.show_booking_page)
            self.show_info("Login berhasil", "Login berhasil. Silakan isi data booking.")

        except Exception as exc:
            error_message = str(exc)
            self.log(f"Login gagal: {error_message}")
            self.show_error("Login gagal", error_message)

        finally:
            if not login_success:
                self.root.after(
                    0,
                    lambda: self.safe_set_widget_state(self.login_button, "normal")
                )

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

            self.root.after(0, lambda c=courts: self.apply_court_options(c))

        except Exception as exc:
            error_message = str(exc)
            self.log(f"Gagal mengambil court: {error_message}")
            self.show_error("Gagal ambil court", error_message)

        finally:
            self.root.after(
                0,
                lambda: self.safe_set_widget_state(self.refresh_court_button, "normal")
            )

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
            messagebox.showerror("Format tanggal salah", "Tanggal booking tidak valid.")
            return None

        try:
            start_dt = datetime.strptime(start_time, "%H:%M")
            end_dt = start_dt + timedelta(hours=1)
            booking_time = f"{start_dt.strftime('%H:%M')} - {end_dt.strftime('%H:%M')}"
        except ValueError:
            messagebox.showerror("Format jam salah", "Jam booking tidak valid.")
            return None

        return {
            "username": username,
            "password": password,
            "court": court,
            "booking_date": booking_date,
            "booking_time": booking_time,
        }

    def is_booking_execution_day_allowed(self, execute_at):
        return execute_at.weekday() in [0, 1]

    def get_execute_datetime(self):
        execute_date = self.execute_date_var.get().strip()

        try:
            hour = int(self.execute_hour_var.get())
            minute = int(self.execute_minute_var.get())
        except ValueError:
            messagebox.showerror("Format jadwal salah", "Jam dan menit eksekusi harus berupa angka.")
            return None

        if hour < 0 or hour > 23:
            messagebox.showerror("Jam tidak valid", "Jam eksekusi harus berada di antara 00 sampai 23.")
            return None

        if minute < 0 or minute > 59:
            messagebox.showerror("Menit tidak valid", "Menit eksekusi harus berada di antara 00 sampai 59.")
            return None

        self.execute_hour_var.set(f"{hour:02d}")
        self.execute_minute_var.set(f"{minute:02d}")

        execute_time = f"{hour:02d}:{minute:02d}"

        try:
            execute_at = datetime.strptime(
                f"{execute_date} {execute_time}",
                "%Y-%m-%d %H:%M"
            )
        except ValueError:
            messagebox.showerror("Format jadwal salah", "Tanggal/jam eksekusi tidak valid.")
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
            if is_windows():
                runner_exe = BASE_DIR / "AutoBookingRunner.exe"
            elif is_macos():
                runner_exe = BASE_DIR / "AutoBookingRunner"
            else:
                raise RuntimeError("OS tidak didukung untuk executable mode.")

            if not runner_exe.exists():
                raise RuntimeError(f"Runner tidak ditemukan: {runner_exe}")

            return [str(runner_exe), "--config", str(config_file)]

        runner_py = BASE_DIR / "run_scheduler.py"

        if not runner_py.exists():
            raise RuntimeError(f"run_scheduler.py tidak ditemukan: {runner_py}")

        if is_windows():
            python_exe = BASE_DIR / ".venv" / "Scripts" / "python.exe"

            if not python_exe.exists():
                python_exe = Path(sys.executable)

        elif is_macos():
            python_exe = BASE_DIR / ".venv" / "bin" / "python"

            if not python_exe.exists():
                python_exe = Path(sys.executable)

        else:
            raise RuntimeError("OS tidak didukung. Saat ini hanya Windows dan macOS.")

        if not python_exe.exists():
            raise RuntimeError(f"Python executable tidak ditemukan: {python_exe}")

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
            "/SD", execute_at.strftime("%d/%m/%Y"),
            "/F",
        ]

        result = subprocess.run(command, capture_output=True, text=True, shell=False)

        if result.returncode != 0:
            raise RuntimeError(result.stderr or result.stdout)

        self.log(f"Windows Task Scheduler dibuat: {task_name}")

    def create_macos_task(self, execute_at, config_file, task_id):
        runner_command = self.get_runner_command(config_file)

        label = f"com.autobooking.grahafourfun.{task_id}"
        launch_agents_dir = Path.home() / "Library" / "LaunchAgents"
        launch_agents_dir.mkdir(parents=True, exist_ok=True)

        plist_path = launch_agents_dir / f"{label}.plist"

        log_dir = TASKS_DIR / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)

        stdout_log = log_dir / f"{task_id}.out.log"
        stderr_log = log_dir / f"{task_id}.err.log"

        plist_data = {
            "Label": label,
            "ProgramArguments": runner_command,
            "StartCalendarInterval": {
                "Year": execute_at.year,
                "Month": execute_at.month,
                "Day": execute_at.day,
                "Hour": execute_at.hour,
                "Minute": execute_at.minute,
            },
            "RunAtLoad": False,
            "StandardOutPath": str(stdout_log),
            "StandardErrorPath": str(stderr_log),
            "WorkingDirectory": str(BASE_DIR),
        }

        with open(plist_path, "wb") as f:
            plistlib.dump(plist_data, f)

        uid = os.getuid()

        unload_command = [
            "launchctl",
            "bootout",
            f"gui/{uid}",
            str(plist_path),
        ]

        subprocess.run(unload_command, capture_output=True, text=True)

        load_command = [
            "launchctl",
            "bootstrap",
            f"gui/{uid}",
            str(plist_path),
        ]

        result = subprocess.run(load_command, capture_output=True, text=True)

        if result.returncode != 0:
            raise RuntimeError(result.stderr or result.stdout)

        self.log(f"macOS LaunchAgent dibuat: {label}")
        self.log(f"Plist: {plist_path}")

    def create_scheduler_task(self, execute_at, config_file, task_id):
        if is_windows():
            self.create_windows_task(execute_at, config_file, task_id)
        elif is_macos():
            self.create_macos_task(execute_at, config_file, task_id)
        else:
            raise RuntimeError("OS tidak didukung. Saat ini hanya Windows dan macOS.")

    def start_action(self):
        mode = self.run_mode_var.get()

        if mode == "scheduled":
            self.schedule_booking()
        else:
            self.start_booking_now()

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
            error_message = str(exc)
            self.log(f"Gagal: {error_message}")
            self.show_error("Booking gagal", error_message)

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
            self.create_scheduler_task(execute_at, config_file, task_id)

            self.show_info(
                "Schedule berhasil",
                "Booking berhasil dijadwalkan.\nAplikasi boleh ditutup."
            )

        except Exception as exc:
            error_message = str(exc)
            self.log(f"Gagal membuat schedule: {error_message}")
            self.show_error("Schedule gagal", error_message)

        finally:
            self.root.after(0, lambda: self.set_action_buttons_state("normal"))

    def set_action_buttons_state(self, state):
        self.safe_set_widget_state(self.start_button, state)
        self.safe_set_widget_state(self.refresh_court_button, state)
        self.safe_set_widget_state(self.back_button, state)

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