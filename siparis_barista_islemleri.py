import sqlite3
import uuid
from flask import request, session, jsonify, render_template, redirect, url_for
from veritabani_yonetimi import veritabani_baglantisi, aktif_masa_mi, metni_duzenle

def kayit_ekle(app):
    @app.route("/api/siparis/onayla", methods=["POST"])
    def siparis_onayla():

        musteri_id = session.get("musteri_id")

        if not musteri_id:
            return jsonify({
                "basarili": False,
                "mesaj": "Sipariş vermek için giriş yapmalısınız."
            }), 401
    
        masa_no = session.get("masa_no")

        if masa_no is None or not aktif_masa_mi(masa_no):
            return jsonify({
                "basarili": False,
                "mesaj": "Masa bilgisi bulunamadı veya masa kullanım dışı. QR kodu tekrar okutun."
            }), 400
    
        veri = request.get_json(silent=True) or {}
        urunler = veri.get("urunler", [])

        if not isinstance(urunler, list) or len(urunler) == 0:
            return jsonify({
                "basarili": False,
                "mesaj": "Sepetiniz boş."
            }), 400

        # ÜRÜNLERİ VE SEÇENEKLERİ KONTROL ET
        urun_adetleri = {}

        try:

            for urun in urunler:

                urun_id = urun.get("id")
                adet = urun.get("adet")
                secenekler = urun.get("secenekler", [])

                if isinstance(urun_id, bool) or isinstance(adet, bool):
                    raise ValueError

                urun_id = int(urun_id)
                adet = int(adet)

                if urun_id <= 0 or adet <= 0 or adet > 99:
                    raise ValueError

                if not isinstance(secenekler, list):
                    raise ValueError

                secenek_idleri = []

                for secenek in secenekler:

                    if isinstance(secenek, dict):
                        secenek_id = secenek.get("id")
                    else:
                        secenek_id = secenek

                    if isinstance(secenek_id, bool):
                        raise ValueError

                    secenek_id = int(secenek_id)

                    if secenek_id <= 0:
                        raise ValueError

                    secenek_idleri.append(secenek_id)

                if len(secenek_idleri) != len(set(secenek_idleri)):
                    raise ValueError

                # AYNI ÜRÜNÜ AYNI SEÇENEKLERLE BİRLEŞTİR
                secenek_idleri.sort()

                anahtar = (urun_id, tuple(secenek_idleri))

                urun_adetleri[anahtar] = (
                    urun_adetleri.get(anahtar, 0) + adet
                )

                if urun_adetleri[anahtar] > 99:
                    raise ValueError

        except (ValueError, TypeError, AttributeError):
            return jsonify({
                "basarili": False,
                "mesaj": "Ürün veya adet bilgisi geçersiz."
            }), 400

        baglanti = veritabani_baglantisi()

        try:

            cursor = baglanti.cursor()

            # MÜŞTERİNİN ALERJEN TERCİHLERİNİ AL
            cursor.execute("""
                SELECT a.ad
                FROM musteri_alerjenleri ma
                INNER JOIN alerjen_tanimlari a
                    ON a.id = ma.alerjen_id
                WHERE ma.musteri_id = ?
            """, (musteri_id,))

            alerjen_yok_etiketi = metni_duzenle(
                "Alerjen bulunmamaktadır"
            )

            musteri_alerjenleri = {
               metni_duzenle(satir["ad"])
               for satir in cursor.fetchall()
               if metni_duzenle(satir["ad"]) != alerjen_yok_etiketi
}

            siparis_urunleri = []
            toplam_tutar = 0

            # ÜRÜNLERİ KONTROL ET
            for (urun_id, secenek_idleri), adet in urun_adetleri.items():

                cursor.execute("""
                    SELECT id, ad, fiyat, alerjenler
                    FROM urunler
                    WHERE id = ?
                """, (urun_id,))

                urun = cursor.fetchone()

                if urun is None:
                    return jsonify({
                        "basarili": False,
                        "mesaj": "Sepetinizde bulunmayan bir ürün var."
                    }), 400

                # ALERJEN KONTROLÜ
                urun_alerjenleri = {
    metni_duzenle(a)
    for a in (urun["alerjenler"] or "").split(",")
    if a.strip()
    and metni_duzenle(a) != alerjen_yok_etiketi
}

                eslesen_alerjenler = (
                    musteri_alerjenleri.intersection(urun_alerjenleri)
                )

                if eslesen_alerjenler:
                    return jsonify({
                        "basarili": False,
                        "mesaj": (
                            f"{urun['ad']} ürünü seçtiğiniz "
                            "alerjenlerden birini içeriyor. "
                            "Bu ürün siparişe eklenemez."
                        )
                    }), 400

                # ÜRÜNÜN SEÇENEK GRUPLARINI AL
                cursor.execute("""
                    SELECT id, ad, secim_tipi, zorunlu
                    FROM secenek_gruplari
                    WHERE urun_id = ?
                """, (urun_id,))

                gruplar = cursor.fetchall()

                # SEÇİLEN SEÇENEKLERİ VERİTABANINDAN AL
                secilen_secenekler = []

                if secenek_idleri:

                    placeholders = ",".join(
                        "?" for _ in secenek_idleri
                    )

                    cursor.execute(f"""
                        SELECT
                            us.id,
                            us.ad,
                            us.fiyat_farki,
                            sg.id AS grup_id,
                            sg.ad AS grup_adi,
                            sg.secim_tipi
                        FROM urun_secenekleri us
                        INNER JOIN secenek_gruplari sg
                            ON sg.id = us.grup_id
                        WHERE us.id IN ({placeholders})
                        AND sg.urun_id = ?
                    """, (*secenek_idleri, urun_id))

                    secilen_secenekler = cursor.fetchall()

                # SEÇENEKLERİN GEÇERLİLİĞİNİ KONTROL ET
                if len(secilen_secenekler) != len(secenek_idleri):
                    return jsonify({
                        "basarili": False,
                        "mesaj": "Geçersiz ürün seçeneği bulundu."
                    }), 400

                secim_gruplari = {}

                for secenek in secilen_secenekler:

                    grup_id = secenek["grup_id"]

                    secim_gruplari[grup_id] = (
                        secim_gruplari.get(grup_id, 0) + 1
                    )

                for grup in gruplar:

                    grup_id = grup["id"]
                    secim_sayisi = secim_gruplari.get(grup_id, 0)

                    if grup["zorunlu"] and secim_sayisi == 0:
                        return jsonify({
                            "basarili": False,
                            "mesaj": (
                                f"{grup['ad']} seçeneğini "
                                "belirtmelisiniz."
                            )
                        }), 400

                    if grup["secim_tipi"] == "tek" and secim_sayisi > 1:
                        return jsonify({
                            "basarili": False,
                            "mesaj": (
                                f"{grup['ad']} grubundan "
                                "yalnızca bir seçenek seçebilirsiniz."
                            )
                        }), 400

                # SEÇENEKLERİN GRUPLARINI KONTROL ET
                secilen_grup_idleri = {
                    secenek["grup_id"]
                    for secenek in secilen_secenekler
                }

                mevcut_grup_idleri = {
                    grup["id"]
                    for grup in gruplar
                }

                if not secilen_grup_idleri.issubset(mevcut_grup_idleri):
                    return jsonify({
                        "basarili": False,
                        "mesaj": "Geçersiz ürün seçeneği bulundu."
                    }), 400

                # FİYATLARI HESAPLA
                birim_fiyat = float(urun["fiyat"])

                secenek_fiyatlari = sum(
                    float(secenek["fiyat_farki"])
                    for secenek in secilen_secenekler
                )

                gercek_birim_fiyat = round(
                    birim_fiyat + secenek_fiyatlari,
                    2
                )

                ara_toplam = round(
                    gercek_birim_fiyat * adet,
                    2
                )

                toplam_tutar += ara_toplam

                siparis_urunleri.append({
                    "id": urun["id"],
                    "ad": urun["ad"],
                    "birim_fiyat": gercek_birim_fiyat,
                    "adet": adet,
                    "ara_toplam": ara_toplam,
                    "secenekler": [
                        {
                            "id": secenek["id"],
                            "ad": secenek["ad"],
                            "grup_adi": secenek["grup_adi"],
                            "fiyat_farki": float(secenek["fiyat_farki"])
                        }
                        for secenek in secilen_secenekler
                    ]
                })

            toplam_tutar = round(toplam_tutar, 2)

            # BENZERSİZ SİPARİŞ NUMARASI
            siparis_no = "KFE-" + uuid.uuid4().hex[:8].upper()

            # SİPARİŞİ VERİTABANINA KAYDET
            with baglanti:

                cursor.execute("""
                    INSERT INTO siparisler
                    (siparis_no, masa_no, toplam_tutar, durum, musteri_id)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    siparis_no,
                    masa_no,
                    toplam_tutar,
                    "Yeni",
                    musteri_id
                ))

                siparis_id = cursor.lastrowid

                # SİPARİŞİN ÜRÜNLERİNİ KAYDET
                for urun in siparis_urunleri:

                    cursor.execute("""
                        INSERT INTO siparis_urunleri
                        (
                            siparis_id,
                            urun_id,
                            urun_adi,
                            birim_fiyat,
                            adet,
                            ara_toplam
                        )
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        siparis_id,
                        urun["id"],
                        urun["ad"],
                        urun["birim_fiyat"],
                        urun["adet"],
                        urun["ara_toplam"]
                    ))

                    siparis_urun_id = cursor.lastrowid

                    # ÜRÜNÜN SİPARİŞ SATIRI ID'SİNİ SAKLA
                    urun["siparis_urun_id"] = siparis_urun_id

                    # SİPARİŞ SEÇENEKLERİNİ KAYDET
                    for secenek in urun["secenekler"]:

                        cursor.execute("""
                            INSERT INTO siparis_urun_secenekleri
                            (
                                siparis_urun_id,
                                grup_adi,
                                secenek_adi,
                                fiyat_farki
                            )
                            VALUES (?, ?, ?, ?)
                        """, (
                            siparis_urun_id,
                            secenek["grup_adi"],
                            secenek["ad"],
                            secenek["fiyat_farki"]
                        ))

            return jsonify({
                "basarili": True,
                "mesaj": "Siparişiniz başarıyla alındı.",
                "siparis_no": siparis_no,
                "masa_no": masa_no,
                "toplam_tutar": toplam_tutar,
                "urunler": siparis_urunleri
            }), 201

        except sqlite3.Error:

            baglanti.rollback()

            return jsonify({
                "basarili": False,
                "mesaj": "Sipariş kaydedilirken veritabanı hatası oluştu."
            }), 500

        finally:
            baglanti.close()

        # ==================================================
    # MÜŞTERİ - GEÇMİŞ SİPARİŞLERİ GETİR
    # ==================================================

    @app.route("/api/musteri/gecmis-siparisler")
    def musteri_gecmis_siparisleri():

        musteri_id = session.get("musteri_id")

        if not musteri_id:
            return jsonify({
                "basarili": False,
                "mesaj": "Giriş yapmanız gerekiyor."
            }), 401

        baglanti = veritabani_baglantisi()

        try:

            cursor = baglanti.cursor()

            # MÜŞTERİNİN SİPARİŞLERİNİ GETİR
            cursor.execute("""
                SELECT
                    id,
                    siparis_no,
                    masa_no,
                    toplam_tutar,
                    durum,
                    olusturma_tarihi
                FROM siparisler
                WHERE musteri_id = ?
                ORDER BY id DESC
            """, (musteri_id,))

            siparisler = []

            for siparis in cursor.fetchall():

                siparis_verisi = dict(siparis)

                # SİPARİŞİN ÜRÜNLERİNİ VE DEĞERLENDİRME BİLGİLERİNİ GETİR
                cursor.execute("""
                    SELECT
                        su.id AS siparis_urun_id,
                        su.urun_id,
                        su.urun_adi,
                        su.birim_fiyat,
                        su.adet,
                        su.ara_toplam,
                        ud.id AS degerlendirme_id,
                        ud.puan AS degerlendirme_puani,
                        ud.yorum AS degerlendirme_yorumu

                    FROM siparis_urunleri su

                    LEFT JOIN urun_degerlendirmeleri ud
                        ON ud.siparis_urun_id = su.id
                        AND ud.musteri_id = ?

                    WHERE su.siparis_id = ?

                    ORDER BY su.id
                """, (musteri_id, siparis["id"]))

                urunler = []

                for urun in cursor.fetchall():

                    urun_verisi = dict(urun)

                    degerlendirildi = (
                        urun["degerlendirme_id"] is not None
                    )

                    urun_verisi["degerlendirildi"] = degerlendirildi

                    urun_verisi["degerlendirebilir"] = (
                        siparis["durum"] == "Teslim Edildi"
                        and not degerlendirildi
                    )

                    urun_verisi["degerlendirme_yorumu"] = (
                        urun["degerlendirme_yorumu"] or ""
                    )

                    # ÜRÜNÜN SEÇENEKLERİNİ GETİR
                    cursor.execute("""
                        SELECT
                            grup_adi,
                            secenek_adi,
                            fiyat_farki
                        FROM siparis_urun_secenekleri
                        WHERE siparis_urun_id = ?
                    """, (urun["siparis_urun_id"],))

                    urun_verisi["secenekler"] = [
                        dict(secenek)
                        for secenek in cursor.fetchall()
                    ]

                    urunler.append(urun_verisi)

                siparis_verisi["urunler"] = urunler

                siparisler.append(siparis_verisi)

            return jsonify({
                "basarili": True,
                "siparisler": siparisler
            })

        finally:
            baglanti.close()
            
    # ==================================================
    # QR KOD İLE MASA SEÇİMİ
    # ==================================================
    @app.route("/masa/<int:masa_no>")
    def masa_sec(masa_no):

        # Masanın mevcut ve aktif olduğunu kontrol et.
        if not aktif_masa_mi(masa_no):
            return "Geçersiz veya kullanım dışı masa!", 404

        session["masa_no"] = masa_no

        if session.get("musteri_id"):
            return redirect(url_for("musteri_menu"))

        return redirect(url_for("musteri_giris"))
    @app.route("/barista")
    def barista_paneli():

        baglanti = veritabani_baglantisi()

        try:
            cursor = baglanti.cursor()

            cursor.execute("""
                SELECT masa_no
                FROM masalar
                WHERE aktif = 1
                ORDER BY masa_no
            """)

            masalar = [
                satir["masa_no"]
                for satir in cursor.fetchall()
            ]

            return render_template(
                "barista.html",
                masalar=masalar
            )

        finally:
            baglanti.close()


    # ==================================================
    # BARISTA - SİPARİŞ DURUMU GÜNCELLE
    # ==================================================

    @app.route(
        "/api/barista/siparis-durum/<int:siparis_id>",
        methods=["POST"]
    )
    def barista_siparis_durum_guncelle(siparis_id):

        veri = request.get_json(silent=True) or {}
        yeni_durum = veri.get("durum")

        izin_verilen_durumlar = [
            "Hazırlanıyor",
            "Hazır",
            "Teslim Edildi"
        ]

        if yeni_durum not in izin_verilen_durumlar:
            return jsonify({
                "basarili": False,
                "mesaj": "Geçersiz sipariş durumu."
            }), 400

        baglanti = veritabani_baglantisi()

        try:
            cursor = baglanti.cursor()

            cursor.execute("""
                UPDATE siparisler
                SET durum = ?
                WHERE id = ?
            """, (yeni_durum, siparis_id))

            if cursor.rowcount == 0:
                return jsonify({
                    "basarili": False,
                    "mesaj": "Sipariş bulunamadı."
                }), 404

            baglanti.commit()

            return jsonify({
                "basarili": True,
                "mesaj": "Sipariş durumu güncellendi."
            })

        finally:
            baglanti.close()


    # ==================================================
    # BARISTA - AKTİF SİPARİŞLERİ GETİR
    # ==================================================

    @app.route("/api/barista/siparisler")
    def barista_siparisleri():

        baglanti = veritabani_baglantisi()

        try:
            cursor = baglanti.cursor()

            cursor.execute("""
                SELECT *
                FROM siparisler
                WHERE durum != 'Teslim Edildi'
                ORDER BY id DESC
            """)

            siparisler = []

            for siparis in cursor.fetchall():

                siparis_verisi = dict(siparis)

                cursor.execute("""
                    SELECT *
                    FROM siparis_urunleri
                    WHERE siparis_id = ?
                """, (siparis["id"],))

                urunler = []

                for urun in cursor.fetchall():

                    urun_verisi = dict(urun)

                    cursor.execute("""
                        SELECT
                            grup_adi,
                            secenek_adi,
                            fiyat_farki
                        FROM siparis_urun_secenekleri
                        WHERE siparis_urun_id = ?
                    """, (urun["id"],))

                    urun_verisi["secenekler"] = [
                        dict(secenek)
                        for secenek in cursor.fetchall()
                    ]

                    urunler.append(urun_verisi)

                siparis_verisi["urunler"] = urunler
                siparisler.append(siparis_verisi)

            return jsonify({
                "basarili": True,
                "siparisler": siparisler
            })

        finally:
            baglanti.close()
        
