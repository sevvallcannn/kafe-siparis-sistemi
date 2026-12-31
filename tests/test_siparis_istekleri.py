import veritabani_yonetimi


def test_uygulama_girisi_olmadan_siparis_verilemez(client):
    cevap = client.post(
        "/api/siparis/onayla",
        json={"urunler": [{"id": 1, "adet": 1}]}
    )

    assert cevap.status_code == 401
    assert cevap.json["basarili"] is False


def test_masa_bilgisi_olmadan_siparis_verilemez(client):
    with client.session_transaction() as oturum:
        oturum["musteri_id"] = 1

    cevap = client.post(
        "/api/siparis/onayla",
        json={"urunler": [{"id": 1, "adet": 1}]}
    )

    assert cevap.status_code == 400
    assert "Masa bilgisi" in cevap.json["mesaj"]


def test_bos_sepetle_siparis_verilemez(client):
    with client.session_transaction() as oturum:
        oturum["musteri_id"] = 1
        oturum["masa_no"] = 1

    cevap = client.post(
        "/api/siparis/onayla",
        json={"urunler": []}
    )

    assert cevap.status_code == 400
    assert "Sepetiniz boş" in cevap.json["mesaj"]


def test_gecersiz_adetle_siparis_verilemez(client):
    with client.session_transaction() as oturum:
        oturum["musteri_id"] = 1
        oturum["masa_no"] = 1

    cevap = client.post(
        "/api/siparis/onayla",
        json={"urunler": [{"id": 1, "adet": 100}]}
    )

    assert cevap.status_code == 400
    assert "geçersiz" in cevap.json["mesaj"].lower()


def test_siparis_basariyla_olusturulur(client):
    baglanti = veritabani_yonetimi.veritabani_baglantisi()

    try:
        baglanti.execute(
            """
            INSERT INTO musteriler
            (ad, soyad, telefon, sifre_hash)
            VALUES (?, ?, ?, ?)
            """,
            ("Test", "Müşteri", "05550000010", "test-hash")
        )

        baglanti.execute(
            """
            INSERT INTO urunler (ad, fiyat, alerjenler)
            VALUES (?, ?, ?)
            """,
            ("Test Kahvesi", 100, "")
        )

        baglanti.commit()

    finally:
        baglanti.close()

    with client.session_transaction() as oturum:
        oturum["musteri_id"] = 1
        oturum["masa_no"] = 1

    cevap = client.post(
        "/api/siparis/onayla",
        json={"urunler": [{"id": 1, "adet": 2}]}
    )

    assert cevap.status_code == 201
    assert cevap.json["basarili"] is True
    assert cevap.json["masa_no"] == 1
    assert cevap.json["toplam_tutar"] == 200

    baglanti = veritabani_yonetimi.veritabani_baglantisi()

    try:
        siparis = baglanti.execute(
            "SELECT * FROM siparisler"
        ).fetchone()

        assert siparis is not None
        assert siparis["durum"] == "Yeni"
        assert siparis["masa_no"] == 1

        urun = baglanti.execute(
            "SELECT * FROM siparis_urunleri"
        ).fetchone()

        assert urun["urun_adi"] == "Test Kahvesi"
        assert urun["adet"] == 2

    finally:
        baglanti.close()


def test_musterinin_alerjen_tercihine_uygun_olmayan_urun_siparis_edilemez(client):
    baglanti = veritabani_yonetimi.veritabani_baglantisi()

    try:
        baglanti.execute(
            """
            INSERT INTO musteriler
            (ad, soyad, telefon, sifre_hash)
            VALUES (?, ?, ?, ?)
            """,
            ("Test", "Müşteri", "05550000011", "test-hash")
        )

        baglanti.execute(
            """
            INSERT INTO urunler (ad, fiyat, alerjenler)
            VALUES (?, ?, ?)
            """,
            ("Sütlü Kahve", 120, "Süt")
        )

        baglanti.execute(
            """
            INSERT INTO musteri_alerjenleri
            (musteri_id, alerjen_id)
            VALUES (?, ?)
            """,
            (1, 1)
        )

        baglanti.commit()

    finally:
        baglanti.close()

    with client.session_transaction() as oturum:
        oturum["musteri_id"] = 1
        oturum["masa_no"] = 1

    cevap = client.post(
        "/api/siparis/onayla",
        json={"urunler": [{"id": 1, "adet": 1}]}
    )

    assert cevap.status_code == 400
    assert "alerjen" in cevap.json["mesaj"].lower()