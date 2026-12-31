import veritabani_yonetimi


def test_barista_siparis_durumunu_gunceller(client):
    baglanti = veritabani_yonetimi.veritabani_baglantisi()

    cursor = baglanti.cursor()
    cursor.execute("""
        INSERT INTO siparisler
        (siparis_no, masa_no, toplam_tutar, durum)
        VALUES (?, ?, ?, ?)
    """, ("TEST-001", 1, 150.0, "Yeni"))

    siparis_id = cursor.lastrowid
    baglanti.commit()
    baglanti.close()

    cevap = client.post(
        f"/api/barista/siparis-durum/{siparis_id}",
        json={"durum": "Hazırlanıyor"}
    )

    assert cevap.status_code == 200
    assert cevap.json["basarili"] is True

    baglanti = veritabani_yonetimi.veritabani_baglantisi()
    siparis = baglanti.execute(
        "SELECT durum FROM siparisler WHERE id = ?",
        (siparis_id,)
    ).fetchone()
    baglanti.close()

    assert siparis["durum"] == "Hazırlanıyor"


def test_barista_gecersiz_siparis_durumu(client):
    cevap = client.post(
        "/api/barista/siparis-durum/1",
        json={"durum": "Geçersiz Durum"}
    )

    assert cevap.status_code == 400
    assert cevap.json["basarili"] is False


def test_barista_olmayan_siparisi_guncelleyemez(client):
    cevap = client.post(
        "/api/barista/siparis-durum/999999",
        json={"durum": "Hazır"}
    )

    assert cevap.status_code == 404
    assert cevap.json["basarili"] is False