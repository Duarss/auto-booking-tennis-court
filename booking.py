from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

BASE_DIR = Path(__file__).resolve().parent
SCHEDULE_URL = "https://www.grahafourfun.com/Home/schedule"
AUTH_FILE = BASE_DIR / "auth.json"

class BookingBot:
    def __init__(self, logger=print, headless=False):
        self.logger = logger
        self.headless = headless

    def log(self, message: str):
        self.logger(message)

    def save_session(self, username: str, password: str):
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless, slow_mo=250)
            context = browser.new_context()
            page = context.new_page()

            try:
                self.log("Membuka halaman schedule...")
                page.goto(SCHEDULE_URL, wait_until="domcontentloaded")

                self.login(page, username, password)

                self.log("Menyimpan session ke auth.json...")
                context.storage_state(path=str(AUTH_FILE))

                self.log("Session berhasil disimpan.")
            finally:
                browser.close()

    def get_court_options(self):
        if not AUTH_FILE.exists():
            raise RuntimeError("auth.json belum ada. Silakan Login / Save Session dulu.")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless, slow_mo=250)
            context = browser.new_context(storage_state=str(AUTH_FILE))
            page = context.new_page()

            try:
                self.log("Mengambil daftar court dari website...")
                page.goto(SCHEDULE_URL, wait_until="domcontentloaded")

                if not self.is_logged_in(page):
                    raise RuntimeError("Session login expired. Silakan login ulang.")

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

    def run(self, court_label: str, date_text: str, time_text: str):
        if not AUTH_FILE.exists():
            raise RuntimeError("auth.json belum ada. Silakan login / save session dulu dari aplikasi.")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless, slow_mo=250)
            context = browser.new_context(storage_state=str(AUTH_FILE))
            page = context.new_page()

            try:
                self.log("Membuka halaman schedule...")
                page.goto(SCHEDULE_URL, wait_until="domcontentloaded")

                if not self.is_logged_in(page):
                    raise RuntimeError("Session login sudah expired. Silakan login ulang dari aplikasi.")

                self.log("Session masih aktif. Lanjut booking.")

                self.select_court(page, court_label)
                self.select_date(page, date_text)
                self.select_time(page, time_text)
                self.save_booking(page)

                self.log("Proses booking selesai dijalankan.")
            except Exception as exc:
                self.log(f"ERROR: {exc}")
                raise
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

        self.log("Menunggu field login muncul...")
        page.locator("#username").wait_for(state="visible", timeout=10000)
        page.locator("#password").wait_for(state="visible", timeout=10000)

        self.log("Mengisi username dan password...")
        page.fill("#username", username)
        page.fill("#password", password)

        self.log("Submit login...")
        page.locator("#login-btn").click()

        page.wait_for_load_state("networkidle")

        if not self.is_logged_in(page):
            raise RuntimeError("Login gagal. Cek username/password.")

        self.log("Login selesai.")

    def select_court(self, page, court_label: str):
        self.log(f"Memilih court: {court_label}")

        page.locator("#court").wait_for(state="visible", timeout=10000)
        page.locator("#court").select_option(label=court_label)

        self.log("Court berhasil dipilih.")

    def select_date(self, page, date_text: str):
        self.log(f"Memilih tanggal: {date_text}")

        selector = f'[data-tanggal="{date_text}"]'
        date_card = page.locator(selector).first()

        date_card.wait_for(state="visible", timeout=10000)
        date_card.click()

        self.log("Tanggal berhasil dipilih.")

    def select_time(self, page, time_text: str):
        self.log(f"Memilih jam: {time_text}")

        selector = f'[data-jam="{time_text}"]'
        slot_card = page.locator(selector).first()

        slot_card.wait_for(state="visible", timeout=10000)

        style = slot_card.get_attribute("style") or ""
        if "not-allowed" in style or "#aaa" in style:
            raise RuntimeError(f"Slot jam {time_text} tidak tersedia / sudah penuh.")

        slot_card.click()

        self.log("Jam berhasil dipilih.")

    def save_booking(self, page):
        self.log("Klik Simpan Booking...")
        page.get_by_text("Simpan Booking", exact=True).click()