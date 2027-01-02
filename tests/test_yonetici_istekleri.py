import io

import veritabani_yonetimi


# -------------------------------------------------
# TESTLERDE KULLANILACAK YARDIMCI FONKSİYONLAR
# -------------------------------------------------

def kategori_olustur(ad="Test Tatlıları"):
    conn = veritabani_yonetimi.veritabani_baglantisi()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO kategoriler (ad) VALUES (?)",
            (ad,)
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def urun_olustur(ad="Test Ürünü", fiyat=100, kategori_id=None):
    if kategori_id is None:
        kategori_id = kategori_olustur()

    conn = veritabani_yonetimi.veritabani_baglantisi()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO urunler (ad, fiyat, kategori_id, alerjenler, foto)
            VALUES (?, ?, ?, ?, ?)
            """,
            (ad, fiyat, kategori_id, "", None)
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def grup_olustur(urun_id, ad="Test Seçenek Grubu"):
    conn = veritabani_yonetimi.veritabani_baglantisi()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO secenek_gruplari
            (urun_id, ad, secim_tipi, zorunlu)
            VALUES (?, ?, ?, ?)
            """,
            (urun_id, ad, "tek", 0)
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def secenek_olustur(grup_id, ad="Test Seçeneği", fiyat_farki=10):
    conn = veritabani_yonetimi.veritabani_baglantisi()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO urun_secenekleri
            (grup_id, ad, fiyat_farki)
            VALUES (?, ?, ?)
            """,
            (grup_id, ad, fiyat_farki)
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


# -------------------------------------------------
# 1. MASA EKLEME
# -------------------------------------------------

def test_masa_ekle_basariyla(client):
    conn = veritabani_yonetimi.veritabani_baglantisi()
    cursor = conn.cursor()

    cursor.execute("SELECT MAX(masa_no) FROM masalar")
    eski_masa_no = cursor.fetchone()[0]

    conn.close()

    response = client.post("/masa-ekle")

    assert response.status_code == 302

    conn = veritabani_yonetimi.veritabani_baglantisi()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT aktif FROM masalar WHERE masa_no = ?",
        (eski_masa_no + 1,)
    )
    masa = cursor.fetchone()

    conn.close()

    assert masa is not None
    assert masa[0] == 1


# -------------------------------------------------
# 2. KATEGORİ EKLEME
# -------------------------------------------------

def test_kategori_ekle_basariyla(client):
    response = client.post(
        "/kategori-ekle",
        data={"ad": "Test Kategorisi"}
    )

    assert response.status_code == 302

    conn = veritabani_yonetimi.veritabani_baglantisi()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT ad FROM kategoriler WHERE ad = ?",
        ("Test Kategorisi",)
    )
    kategori = cursor.fetchone()

    conn.close()

    assert kategori is not None


def test_bos_kategori_eklenmez(client):
    conn = veritabani_yonetimi.veritabani_baglantisi()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT COUNT(*) FROM kategoriler WHERE ad = ''"
    )
    eski_sayi = cursor.fetchone()[0]

    conn.close()

    response = client.post(
        "/kategori-ekle",
        data={"ad": "   "}
    )

    assert response.status_code == 302

    conn = veritabani_yonetimi.veritabani_baglantisi()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT COUNT(*) FROM kategoriler WHERE ad = ''"
    )
    yeni_sayi = cursor.fetchone()[0]

    conn.close()

    assert yeni_sayi == eski_sayi


# -------------------------------------------------
# 3. ÜRÜN EKLEME
# -------------------------------------------------

def test_urun_ekle_basariyla(client):
    kategori_id = kategori_olustur()

    response = client.post(
        "/urun-ekle",
        data={
            "ad": "Test Kahvesi",
            "fiyat": "125,50",
            "kategori_id": str(kategori_id),
            "alerjenler": "Süt"
        }
    )

    assert response.status_code == 302

    conn = veritabani_yonetimi.veritabani_baglantisi()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT ad, fiyat, alerjenler
        FROM urunler
        WHERE ad = ?
        """,
        ("Test Kahvesi",)
    )
    urun = cursor.fetchone()

    conn.close()

    assert urun is not None
    assert urun[0] == "Test Kahvesi"
    assert urun[1] == 125.50
    assert urun[2] == "Süt"


def test_urun_ekle_eksik_bilgilerde_400_doner(client):
    response = client.post(
        "/urun-ekle",
        data={
            "ad": "",
            "fiyat": "100",
            "kategori_id": "1"
        }
    )

    assert response.status_code == 400


def test_urun_ekle_gecersiz_fiyatta_400_doner(client):
    kategori_id = kategori_olustur()

    response = client.post(
        "/urun-ekle",
        data={
            "ad": "Test Ürünü",
            "fiyat": "gecersiz",
            "kategori_id": str(kategori_id)
        }
    )

    assert response.status_code == 400


def test_urun_ekle_negatif_fiyatta_400_doner(client):
    kategori_id = kategori_olustur()

    response = client.post(
        "/urun-ekle",
        data={
            "ad": "Test Ürünü",
            "fiyat": "-50",
            "kategori_id": str(kategori_id)
        }
    )

    assert response.status_code == 400


def test_urun_ekle_gecersiz_fotograf_formatinda_400_doner(client):
    kategori_id = kategori_olustur()

    response = client.post(
        "/urun-ekle",
        data={
            "ad": "Test Ürünü",
            "fiyat": "100",
            "kategori_id": str(kategori_id),
            "foto": (
                io.BytesIO(b"test dosyasi"),
                "test.exe"
            )
        },
        content_type="multipart/form-data"
    )

    assert response.status_code == 400


# -------------------------------------------------
# 4. ALERJEN EKLEME
# -------------------------------------------------

def test_alerjen_ekle_basariyla(client):
    response = client.post(
        "/alerjen-ekle",
        data={"ad": "Test Alerjeni"}
    )

    assert response.status_code == 302

    conn = veritabani_yonetimi.veritabani_baglantisi()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT ad FROM alerjen_tanimlari WHERE ad = ?",
        ("Test Alerjeni",)
    )
    alerjen = cursor.fetchone()

    conn.close()

    assert alerjen is not None


def test_bos_alerjen_eklenmez(client):
    response = client.post(
        "/alerjen-ekle",
        data={"ad": "   "}
    )

    assert response.status_code == 302

    conn = veritabani_yonetimi.veritabani_baglantisi()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT COUNT(*) FROM alerjen_tanimlari WHERE ad = ''"
    )
    sayi = cursor.fetchone()[0]

    conn.close()

    assert sayi == 0


def test_ayni_alerjen_iki_kez_eklenmez(client):
    client.post(
        "/alerjen-ekle",
        data={"ad": "Tekil Test Alerjeni"}
    )

    client.post(
        "/alerjen-ekle",
        data={"ad": "Tekil Test Alerjeni"}
    )

    conn = veritabani_yonetimi.veritabani_baglantisi()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT COUNT(*) FROM alerjen_tanimlari WHERE ad = ?",
        ("Tekil Test Alerjeni",)
    )
    sayi = cursor.fetchone()[0]

    conn.close()

    assert sayi == 1


# -------------------------------------------------
# 5. ÜRÜN GÜNCELLEME
# -------------------------------------------------

def test_urun_guncelle_basariyla(client):
    urun_id = urun_olustur()

    kategori_id = kategori_olustur("Güncel Test Kategorisi")

    response = client.post(
        f"/urun-guncelle/{urun_id}",
        data={
            "ad": "Güncellenmiş Ürün",
            "fiyat": "175",
            "kategori_id": str(kategori_id),
            "alerjenler": "Gluten"
        }
    )

    assert response.status_code == 302

    conn = veritabani_yonetimi.veritabani_baglantisi()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT ad, fiyat, kategori_id, alerjenler
        FROM urunler
        WHERE id = ?
        """,
        (urun_id,)
    )
    urun = cursor.fetchone()

    conn.close()

    assert urun is not None
    assert urun[0] == "Güncellenmiş Ürün"
    assert urun[1] == 175
    assert urun[2] == kategori_id
    assert urun[3] == "Gluten"


def test_urun_guncelle_eksik_bilgilerde_400_doner(client):
    urun_id = urun_olustur()

    response = client.post(
        f"/urun-guncelle/{urun_id}",
        data={
            "ad": "",
            "fiyat": "100",
            "kategori_id": "1"
        }
    )

    assert response.status_code == 400


def test_urun_guncelle_negatif_fiyatta_400_doner(client):
    urun_id = urun_olustur()
    kategori_id = kategori_olustur()

    response = client.post(
        f"/urun-guncelle/{urun_id}",
        data={
            "ad": "Test Ürünü",
            "fiyat": "-10",
            "kategori_id": str(kategori_id)
        }
    )

    assert response.status_code == 400


def test_olmayan_urun_guncellenemez(client):
    kategori_id = kategori_olustur()

    response = client.post(
        "/urun-guncelle/99999",
        data={
            "ad": "Olmayan Ürün",
            "fiyat": "100",
            "kategori_id": str(kategori_id)
        }
    )

    assert response.status_code == 404


# -------------------------------------------------
# 6. SEÇENEK GRUBU EKLEME
# -------------------------------------------------

def test_secenek_grubu_ekle_basariyla(client):
    urun_id = urun_olustur()

    response = client.post(
        "/secenek-grubu-ekle",
        data={
            "urun_id": str(urun_id),
            "ad": "Boyut",
            "secim_tipi": "tek",
            "zorunlu": "1"
        }
    )

    assert response.status_code == 302

    conn = veritabani_yonetimi.veritabani_baglantisi()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT ad, secim_tipi, zorunlu
        FROM secenek_gruplari
        WHERE urun_id = ?
        """,
        (urun_id,)
    )
    grup = cursor.fetchone()

    conn.close()

    assert grup is not None
    assert grup[0] == "Boyut"
    assert grup[1] == "tek"
    assert grup[2] == 1


def test_secenek_grubu_ekle_eksik_bilgide_400_doner(client):
    response = client.post(
        "/secenek-grubu-ekle",
        data={
            "urun_id": "",
            "ad": ""
        }
    )

    assert response.status_code == 400


def test_secenek_grubu_ekle_gecersiz_secim_tipinde_400_doner(client):
    urun_id = urun_olustur()

    response = client.post(
        "/secenek-grubu-ekle",
        data={
            "urun_id": str(urun_id),
            "ad": "Boyut",
            "secim_tipi": "gecersiz"
        }
    )

    assert response.status_code == 400


# -------------------------------------------------
# 7. SEÇENEK GRUBU GÜNCELLEME
# -------------------------------------------------

def test_secenek_grubu_guncelle_basariyla(client):
    urun_id = urun_olustur()
    grup_id = grup_olustur(urun_id)

    response = client.post(
        "/secenek-grubu-guncelle",
        data={
            "grup_id": str(grup_id),
            "ad": "Güncel Boyut",
            "secim_tipi": "coklu",
            "zorunlu": "1"
        }
    )

    assert response.status_code == 302

    conn = veritabani_yonetimi.veritabani_baglantisi()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT ad, secim_tipi, zorunlu
        FROM secenek_gruplari
        WHERE id = ?
        """,
        (grup_id,)
    )
    grup = cursor.fetchone()

    conn.close()

    assert grup is not None
    assert grup[0] == "Güncel Boyut"
    assert grup[1] == "coklu"
    assert grup[2] == 1


def test_secenek_grubu_guncelle_eksik_bilgide_400_doner(client):
    response = client.post(
        "/secenek-grubu-guncelle",
        data={
            "grup_id": "",
            "ad": ""
        }
    )

    assert response.status_code == 400


def test_secenek_grubu_guncelle_gecersiz_tipte_400_doner(client):
    urun_id = urun_olustur()
    grup_id = grup_olustur(urun_id)

    response = client.post(
        "/secenek-grubu-guncelle",
        data={
            "grup_id": str(grup_id),
            "ad": "Boyut",
            "secim_tipi": "yanlis"
        }
    )

    assert response.status_code == 400


def test_olmayan_secenek_grubu_guncellenemez(client):
    response = client.post(
        "/secenek-grubu-guncelle",
        data={
            "grup_id": "99999",
            "ad": "Boyut",
            "secim_tipi": "tek"
        }
    )

    assert response.status_code == 404


# -------------------------------------------------
# 8. SEÇENEK EKLEME
# -------------------------------------------------

def test_secenek_ekle_basariyla(client):
    urun_id = urun_olustur()
    grup_id = grup_olustur(urun_id)

    response = client.post(
        "/secenek-ekle",
        data={
            "grup_id": str(grup_id),
            "ad": "Büyük",
            "fiyat_farki": "20"
        }
    )

    assert response.status_code == 302

    conn = veritabani_yonetimi.veritabani_baglantisi()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT ad, fiyat_farki
        FROM urun_secenekleri
        WHERE grup_id = ?
        """,
        (grup_id,)
    )
    secenek = cursor.fetchone()

    conn.close()

    assert secenek is not None
    assert secenek[0] == "Büyük"
    assert secenek[1] == 20


def test_secenek_ekle_eksik_bilgide_400_doner(client):
    response = client.post(
        "/secenek-ekle",
        data={
            "grup_id": "",
            "ad": ""
        }
    )

    assert response.status_code == 400


def test_secenek_ekle_gecersiz_fiyatta_400_doner(client):
    urun_id = urun_olustur()
    grup_id = grup_olustur(urun_id)

    response = client.post(
        "/secenek-ekle",
        data={
            "grup_id": str(grup_id),
            "ad": "Büyük",
            "fiyat_farki": "gecersiz"
        }
    )

    assert response.status_code == 400


# -------------------------------------------------
# 9. SEÇENEK GÜNCELLEME
# -------------------------------------------------

def test_secenek_guncelle_basariyla(client):
    urun_id = urun_olustur()
    grup_id = grup_olustur(urun_id)
    secenek_id = secenek_olustur(grup_id)

    response = client.post(
        "/secenek-guncelle",
        data={
            "secenek_id": str(secenek_id),
            "ad": "Ekstra Büyük",
            "fiyat_farki": "30"
        }
    )

    assert response.status_code == 302

    conn = veritabani_yonetimi.veritabani_baglantisi()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT ad, fiyat_farki
        FROM urun_secenekleri
        WHERE id = ?
        """,
        (secenek_id,)
    )
    secenek = cursor.fetchone()

    conn.close()

    assert secenek is not None
    assert secenek[0] == "Ekstra Büyük"
    assert secenek[1] == 30


def test_secenek_guncelle_eksik_bilgide_400_doner(client):
    response = client.post(
        "/secenek-guncelle",
        data={
            "secenek_id": "",
            "ad": ""
        }
    )

    assert response.status_code == 400


def test_secenek_guncelle_gecersiz_fiyatta_400_doner(client):
    urun_id = urun_olustur()
    grup_id = grup_olustur(urun_id)
    secenek_id = secenek_olustur(grup_id)

    response = client.post(
        "/secenek-guncelle",
        data={
            "secenek_id": str(secenek_id),
            "ad": "Büyük",
            "fiyat_farki": "gecersiz"
        }
    )

    assert response.status_code == 400


def test_olmayan_secenek_guncellenemez(client):
    response = client.post(
        "/secenek-guncelle",
        data={
            "secenek_id": "99999",
            "ad": "Büyük",
            "fiyat_farki": "20"
        }
    )

    assert response.status_code == 404