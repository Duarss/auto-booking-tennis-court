import os
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

SCHEDULE_URL = "https://www.grahafourfun.com/Home/schedule"
AUTH_FILE = "auth.json"

class BookingBot:
    def __init__(self, logger=print, headless=False):
        self.logger = logger
        self.headless = headless

    def log(self, message: str):
        self.logger(message)

    def run(self, username: str, password: str, court_label: str, date_text: str, time_text: str):
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless, slow_mo=250)

            if os.path.exists(AUTH_FILE):
                self.log("Menggunakan session tersimpan dari auth.json...")
                context = browser.new_context(storage_state=AUTH_FILE)
            else:
                self.log("auth.json belum ada. Membuat browser context baru...")
                context = browser.new_context()

            page = context.new_page()

            try:
                self.log("Membuka halaman schedule...")
                page.goto(SCHEDULE_URL, wait_until="domcontentloaded")

                if self.is_logged_in(page):
                    self.log("Session masih aktif. Skip login.")
                else:
                    self.log("Session belum aktif / expired. Login ulang...")
                    self.login(page, username, password)

                    self.log("Menyimpan session ke auth.json...")
                    context.storage_state(path=AUTH_FILE)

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
            sign_in = page.get_by_text("Sign-in", exact=True)
            sign_in.wait_for(state="visible", timeout=3000)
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
            raise RuntimeError("Login gagal. Cek username/password atau selector tombol login.")

        self.log("Login selesai / lanjut ke halaman booking.")

    def select_court(self, page, court_label: str):
        self.log(f"Memilih court: {court_label}")

        select_locator = page.locator("select").first()

        try:
            select_locator.wait_for(state="visible", timeout=5000)
            select_locator.select_option(label=court_label)
            return
        except PlaywrightTimeoutError:
            pass
        except Exception:
            pass

        page.get_by_text("-- Select Court --").click()
        page.get_by_text(court_label, exact=True).click()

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

    def first_visible(self, page, selectors, label: str):
        for selector in selectors:
            locator = page.locator(selector).first()
            try:
                locator.wait_for(state="visible", timeout=2500)
                self.log(f"Selector ditemukan untuk {label}: {selector}")
                return locator
            except PlaywrightTimeoutError:
                continue

        raise RuntimeError(f"Tidak menemukan {label}. Perlu inspect element dan update selector.")