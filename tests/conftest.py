import pytest

import veritabani_yonetimi
from uygulama import app as flask_app


@pytest.fixture
def app(tmp_path, monkeypatch):

    # Gerçek veritabanından bağımsız geçici veritabanı
    test_db = tmp_path / "test_kafe_siparis.db"

    monkeypatch.setattr(
        veritabani_yonetimi,
        "DATABASE",
        str(test_db)
    )

    # Test veritabanının tablolarını oluştur
    veritabani_yonetimi.veritabani_olustur()

    # Test için örnek alerjenleri ekle
    baglanti = veritabani_yonetimi.veritabani_baglantisi()

    baglanti.executemany(
        "INSERT INTO alerjen_tanimlari (ad) VALUES (?)",
        [
            ("Süt",),
            ("Gluten",),
            ("Yumurta",),
            ("Fındık",)
        ]
    )

    baglanti.commit()
    baglanti.close()

    flask_app.config.update(
        TESTING=True,
        SECRET_KEY="test-secret-key"
    )

    yield flask_app


@pytest.fixture
def client(app):
    return app.test_client()