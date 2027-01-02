import veritabani_yonetimi


def musteri_kaydi_olustur(client):
    return client.post(
        "/musteri/kayit",
        data={
            "ad": "Test",
            "soyad": "Müşteri",
            "telefon": "05550000001",
            "sifre": "Test12345"
        }
    )


def test_musteri_basariyla_kayit_olabilir(client):
    cevap = musteri_kaydi_olustur(client)

    assert cevap.status_code == 302
    assert "/musteri/alerjen" in cevap.location

    with client.session_transaction() as oturum:
        assert oturum["musteri_id"] == 1
        assert oturum["musteri_ad"] == "Test"


def test_bos_kayit_alani_kabul_edilmez(client):
    cevap = client.post(
        "/musteri/kayit",
        data={
            "ad": "",
            "soyad": "Müşteri",
            "telefon": "05550000002",
            "sifre": "Test12345"
        }
    )

    assert cevap.status_code == 200
    assert "bütün alanları" in cevap.get_data(as_text=True)


def test_kisa_sifre_kabul_edilmez(client):
    cevap = client.post(
        "/musteri/kayit",
        data={
            "ad": "Test",
            "soyad": "Müşteri",
            "telefon": "05550000003",
            "sifre": "123"
        }
    )

    assert cevap.status_code == 200
    assert "en az 8 karakter" in cevap.get_data(as_text=True)


def test_ayni_telefonla_ikinci_kayit_yapilamaz(client):
    musteri_kaydi_olustur(client)

    cevap = client.post(
        "/musteri/kayit",
        data={
            "ad": "Başka",
            "soyad": "Müşteri",
            "telefon": "05550000001",
            "sifre": "Test12345"
        }
    )

    assert cevap.status_code == 200
    assert "zaten kayıtlı" in cevap.get_data(as_text=True)


def test_musteri_dogru_sifreyle_giris_yapabilir(client):
    musteri_kaydi_olustur(client)

    with client.session_transaction() as oturum:
        oturum.clear()

    cevap = client.post(
        "/musteri/giris",
        data={
            "telefon": "05550000001",
            "sifre": "Test12345"
        }
    )

    assert cevap.status_code == 302
    assert "/menu" in cevap.location

    with client.session_transaction() as oturum:
        assert oturum["musteri_id"] == 1


def test_yanlis_sifreyle_giris_yapilamaz(client):
    musteri_kaydi_olustur(client)

    with client.session_transaction() as oturum:
        oturum.clear()

    cevap = client.post(
        "/musteri/giris",
        data={
            "telefon": "05550000001",
            "sifre": "Yanlis123"
        }
    )

    assert cevap.status_code == 200
    assert "Telefon numarası veya şifre hatalı!" in cevap.get_data(as_text=True)


def test_musteri_alerjen_tercihini_kaydedebilir(client):
    musteri_kaydi_olustur(client)

    cevap = client.post(
        "/musteri/alerjen",
        data={
            "alerjenler": ["1", "2"]
        }
    )

    assert cevap.status_code == 200

    baglanti = veritabani_yonetimi.veritabani_baglantisi()

    try:
        kayitlar = baglanti.execute(
            """
            SELECT alerjen_id
            FROM musteri_alerjenleri
            WHERE musteri_id = 1
            ORDER BY alerjen_id
            """
        ).fetchall()

        assert [kayit["alerjen_id"] for kayit in kayitlar] == [1, 2]

    finally:
        baglanti.close()


def test_gecersiz_alerjen_kaydedilemez(client):
    musteri_kaydi_olustur(client)

    cevap = client.post(
        "/musteri/alerjen",
        data={
            "alerjenler": ["999"]
        }
    )

    assert cevap.status_code == 400
    assert "Geçersiz alerjen" in cevap.get_data(as_text=True)


def test_giris_yapmadan_alerjen_tercihi_kaydedilemez(client):
    cevap = client.post(
        "/musteri/alerjen",
        data={
            "alerjenler": ["1"]
        }
    )

    assert cevap.status_code == 302
    assert "/musteri/giris" in cevap.location