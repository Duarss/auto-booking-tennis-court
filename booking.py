import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

def is_frozen_app():
    return getattr(sys, "frozen", False)

def get_app_dir():
    if is_frozen_app():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent

APP_DIR = get_app_dir()
LOCAL_PLAYWRIGHT_DIR = APP_DIR / "ms-playwright"

if LOCAL_PLAYWRIGHT_DIR.exists():
    os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(LOCAL_PLAYWRIGHT_DIR)

BASE_DIR = APP_DIR
SCHEDULE_URL = "https://www.grahafourfun.com/Home/schedule"

# True  = TEST MODE / DRY RUN, berhenti sebelum klik tombol konfirmasi akhir
# False = PRODUCTION MODE, klik tombol konfirmasi akhir dan booking benar-benar diproses
DEFAULT_DRY_RUN = False

class BookingBot:
    def __init__(self, logger=print, headless=False):
        self.logger = logger
        self.headless = headless

    def log(self, message: str):
        self.logger(message)

    def save_session(self, username: str, password: str, auth_file: str):
        auth_path = Path(auth_file)

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless, slow_mo=250)
            context = browser.new_context()
            page = context.new_page()

            try:
                self.log("Membuka halaman schedule...")
                page.goto(SCHEDULE_URL, wait_until="domcontentloaded")

                self.login(page, username, password)

                auth_path.parent.mkdir(parents=True, exist_ok=True)
                context.storage_state(path=str(auth_path))

                self.log(f"Session berhasil disimpan: {auth_path}")
            finally:
                browser.close()

    def get_court_options_with_login(self, username: str, password: str):
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless, slow_mo=250)
            context = browser.new_context()
            page = context.new_page()

            try:
                self.log("Login untuk mengambil daftar court...")
                page.goto(SCHEDULE_URL, wait_until="domcontentloaded")
                self.login(page, username, password)

                page.locator("#court").wait_for(state="visible", timeout=10000)

                options = page.locator("#court option").evaluate_all(
                    """
                    options => options
                        .filter(option => option.value && option.value !== 'selected')
                        .map(option => option.textContent.trim())
                    """
                )

                self.log(f"Daftar court ditemukan: {len(options)} item")
                return options
            finally:
                browser.close()

    def run(
        self,
        auth_file: str,
        court_label: str,
        date_text: str,
        time_text: str,
        dry_run: bool | None = None,
    ):
        if dry_run is None:
            dry_run = DEFAULT_DRY_RUN

        auth_path = Path(auth_file)

        if not auth_path.exists():
            raise RuntimeError(f"File session tidak ditemukan: {auth_path}")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless, slow_mo=250)
            context = browser.new_context(storage_state=str(auth_path))
            page = context.new_page()

            try:
                self.log("Membuka halaman schedule...")
                page.goto(SCHEDULE_URL, wait_until="domcontentloaded")

                if not self.is_logged_in(page):
                    raise RuntimeError("Session login expired. Booking ini perlu dibuat ulang.")

                if dry_run:
                    self.log("MODE: TEST / DRY RUN")
                    self.log("Booking final TIDAK akan dikonfirmasi.")
                else:
                    self.log("MODE: PRODUCTION")
                    self.log("Booking final AKAN dikonfirmasi.")

                self.select_court(page, court_label)
                self.select_date(page, date_text)
                self.select_time(page, time_text)
                self.save_booking(page, dry_run=dry_run)

                if dry_run:
                    self.log("Test mode selesai. Automation berhasil sampai modal Konfirmasi Booking.")
                else:
                    self.log("Proses booking selesai dijalankan.")

            finally:
                self.log("Browser tetap terbuka untuk pengecekan hasil.")
                # browser.close()

    def is_logged_in(self, page) -> bool:
        try:
            page.locator("#booking-btn").wait_for(state="visible", timeout=3000)
            return False
        except PlaywrightTimeoutError:
            return True

    def login(self, page, username: str, password: str):
        self.log("Membuka popup login...")

        page.locator("#booking-btn").click()

        page.locator("#username").wait_for(state="visible", timeout=10000)
        page.locator("#password").wait_for(state="visible", timeout=10000)

        page.fill("#username", username)
        page.fill("#password", password)

        self.log("Submit login...")
        page.locator("#login-btn").click()

        page.wait_for_load_state("networkidle")

        if not self.is_logged_in(page):
            raise RuntimeError("Login gagal. Cek username/password.")

        self.log("Login berhasil.")

    def select_court(self, page, court_label: str):
        self.log(f"Memilih court: {court_label}")

        page.locator("#court").wait_for(state="visible", timeout=10000)
        page.locator("#court").select_option(label=court_label)

        self.log("Court berhasil dipilih.")

    def select_date(self, page, date_text: str):
        self.log(f"Memilih tanggal: {date_text}")

        selector = f'[data-tanggal="{date_text}"]'
        date_card = page.locator(selector).first

        date_card.wait_for(state="visible", timeout=10000)
        date_card.click()

        self.log("Tanggal berhasil dipilih.")

    def select_time(self, page, time_text: str):
        self.log(f"Memilih jam: {time_text}")

        selector = f'[data-jam="{time_text}"]'
        slot_card = page.locator(selector).first

        slot_card.wait_for(state="visible", timeout=10000)

        style = slot_card.get_attribute("style") or ""
        if "not-allowed" in style or "#aaa" in style:
            raise RuntimeError(f"Slot jam {time_text} tidak tersedia / sudah penuh.")

        slot_card.click()

        self.log("Jam berhasil dipilih.")

    def save_booking(self, page, dry_run: bool = DEFAULT_DRY_RUN):
        self.log("Menunggu sidebar Booking List muncul...")

        page.locator("#keranjang-wrapper").wait_for(state="visible", timeout=10000)
        page.locator("#keranjang-booking").wait_for(state="visible", timeout=10000)

        self.log("Klik Simpan Booking...")
        submit_button = page.locator("#submit-booking")

        submit_button.wait_for(state="attached", timeout=10000)
        submit_button.wait_for(state="visible", timeout=10000)
        submit_button.click()

        self.log("Tombol Simpan Booking berhasil diklik.")
        self.confirm_booking_modal(page, dry_run=dry_run)

    def confirm_booking_modal(self, page, dry_run: bool = DEFAULT_DRY_RUN):
        self.log("Menunggu modal Konfirmasi Booking...")

        modal = page.locator(".swal2-popup.swal2-show")
        modal.wait_for(state="visible", timeout=10000)

        title_text = self.get_swal_title(page)
        self.log(f"Modal muncul: {title_text}")

        if "Konfirmasi Booking" not in title_text:
            raise RuntimeError(f"Modal konfirmasi tidak sesuai. Title: {title_text}")

        if dry_run:
            self.log("TEST MODE / DRY RUN aktif.")
            self.log("Automation berhenti sebelum klik tombol konfirmasi akhir.")
            self.log("Testing berhasil sampai tahap modal Konfirmasi Booking.")
            return

        self.log("Klik tombol konfirmasi booking...")

        confirm_button = page.locator(".swal2-confirm")
        confirm_button.wait_for(state="attached", timeout=10000)
        confirm_button.wait_for(state="visible", timeout=10000)
        confirm_button.click()

        self.log("Konfirmasi booking dikirim. Menunggu hasil...")
        self.wait_booking_result(page)

    def wait_booking_result(self, page):
        try:
            page.locator(".swal2-popup.swal2-show").wait_for(state="visible", timeout=15000)

            title = self.get_swal_title(page)
            message = self.get_swal_message(page)

            result_text = f"{title} {message}".strip()
            self.log(f"Hasil booking: {result_text}")

            lower_result = result_text.lower()

            success_keywords = [
                "berhasil",
                "success",
                "sukses",
                "booking berhasil",
            ]

            failure_keywords = [
                "gagal",
                "failed",
                "error",
                "penuh",
                "tidak tersedia",
                "sudah dibooking",
                "sudah di booking",
            ]

            if any(keyword in lower_result for keyword in success_keywords):
                self.log("Booking berhasil.")
                return

            if any(keyword in lower_result for keyword in failure_keywords):
                raise RuntimeError(f"Booking gagal: {result_text}")

            self.log("Status booking belum bisa dipastikan. Cek browser secara manual.")

        except PlaywrightTimeoutError:
            raise RuntimeError("Tidak ada hasil booking setelah konfirmasi. Perlu cek manual.")

    def get_swal_title(self, page) -> str:
        try:
            return page.locator("#swal2-title").inner_text(timeout=3000).strip()
        except Exception:
            return ""

    def get_swal_message(self, page) -> str:
        try:
            return page.locator("#swal2-html-container").inner_text(timeout=3000).strip()
        except Exception:
            return ""