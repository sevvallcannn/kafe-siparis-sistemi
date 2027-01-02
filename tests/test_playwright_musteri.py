from threading import Thread

import pytest
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright


@pytest.fixture
def live_server(app):
    server = make_server("127.0.0.1", 0, app)

    thread = Thread(
        target=server.serve_forever,
        daemon=True
    )
    thread.start()

    yield f"http://127.0.0.1:{server.server_port}"

    server.shutdown()
    thread.join()


def test_musteri_qr_kayit_alerjen_ve_menu_akisi(live_server):

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()

        try:
            # 1. QR kod okutulmuş gibi masa 1'e gir.
            page.goto(f"{live_server}/masa/1")

            # Giriş sayfasına yönlendirilmelidir.
            assert "/musteri/giris" in page.url

            # 2. Kayıt sayfasını aç.
            page.goto(f"{live_server}/musteri/kayit")

            # 3. Müşteri bilgilerini doldur.
            page.locator('input[name="ad"]').fill("Playwright")
            page.locator('input[name="soyad"]').fill("Test")
            page.locator('input[name="telefon"]').fill("5550001234")
            page.locator('input[name="sifre"]').fill("TestSifre123")

            page.locator('button[type="submit"]').click()

            # 4. Kayıt sonrası alerjen sayfasına yönlendirilmelidir.
            page.wait_for_url("**/musteri/alerjen")
            assert "/musteri/alerjen" in page.url

            # 5. Bir alerjen seç.
            alerjenler = page.locator('input[name="alerjenler"]')
            assert alerjenler.count() > 0

            alerjenler.first.check()

            # 6. Tercihleri kaydet.
            page.get_by_role(
                "button",
                name="Tercihlerimi Kaydet"
            ).click()

            assert page.locator(".kayit-mesaji").is_visible()

            # 7. Menüye geç.
            page.get_by_role(
                "link",
                name="Menüye Geç"
            ).click()

            page.wait_for_url("**/menu", wait_until="domcontentloaded")

            # 8. Menü ve müşteri bilgilerini doğrula.
            assert "/menu" in page.url
            assert page.locator(".musteri-adi").is_visible()
            assert "Playwright" in page.locator(".musteri-adi").inner_text()

        finally:
            browser.close()
