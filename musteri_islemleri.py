
import os
import sqlite3
from flask import render_template, request, redirect, url_for, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
from veritabani_yonetimi import veritabani_baglantisi, aktif_masa_mi


def kayit_ekle(app):

    @app.route("/musteri/kayit", methods=["GET", "POST"])
    def musteri_kayit():

        if request.method == "POST":

            ad = request.form.get("ad", "").strip()
            soyad = request.form.get("soyad", "").strip()
            telefon = request.form.get("telefon", "").strip()
            sifre = request.form.get("sifre", "")

            if not ad or not soyad or not telefon or not sifre:
                return "Lütfen bütün alanları doldurun."

            if len(sifre) < 8:
                return "Şifre en az 8 karakter olmalıdır."

            sifre_hash = generate_password_hash(sifre)

            baglanti = veritabani_baglantisi()

            try:

                cursor = baglanti.cursor()

                cursor.execute("""
                    INSERT INTO musteriler
                    (ad, soyad, telefon, sifre_hash)
                    VALUES (?, ?, ?, ?)
                """, (ad, soyad, telefon, sifre_hash))

                musteri_id = cursor.lastrowid
                baglanti.commit()

                session["musteri_id"] = musteri_id
                session["musteri_ad"] = ad
                session["kayit_basarili"] = True

                return redirect(url_for("musteri_alerjen"))

            except sqlite3.IntegrityError:
                return "Bu telefon numarası zaten kayıtlı."

            finally:
                baglanti.close()

        return render_template("musteri_kayit.html")


    # ==================================================
    # MÜŞTERİ GİRİŞ SİSTEMİ
    # ==================================================

    @app.route("/musteri/giris", methods=["GET", "POST"])
    def musteri_giris():

        if request.method == "POST":

            telefon = request.form.get("telefon", "").strip()
            sifre = request.form.get("sifre", "")

            baglanti = veritabani_baglantisi()

            try:

                cursor = baglanti.cursor()

                cursor.execute("""
                    SELECT id, ad, sifre_hash
                    FROM musteriler
                    WHERE telefon = ?
                """, (telefon,))

                musteri = cursor.fetchone()

                if musteri and check_password_hash(
                    musteri["sifre_hash"], sifre
                ):

                    session["musteri_id"] = musteri["id"]
                    session["musteri_ad"] = musteri["ad"]

                    return redirect(url_for("musteri_menu"))

                return render_template(
                    "musteri_giris.html",
                    hata="Telefon numarası veya şifre hatalı!"
                )

            finally:
                baglanti.close()

        return render_template("musteri_giris.html")


    # ==================================================
    # MÜŞTERİ ALERJEN TERCİHLERİ
    # ==================================================

    @app.route("/musteri/alerjen", methods=["GET", "POST"])
    def musteri_alerjen():

        musteri_id = session.get("musteri_id")

        if not musteri_id:
            return redirect(url_for("musteri_giris"))

        kaydedildi = False
        kayit_basarili = session.pop("kayit_basarili", False)

        baglanti = veritabani_baglantisi()

        try:

            cursor = baglanti.cursor()

            if request.method == "POST":

                secimler = request.form.getlist("alerjenler")

                try:
                    secili_idler = list(set(int(x) for x in secimler))
                except (ValueError, TypeError):
                    return "Geçersiz alerjen seçimi.", 400

                cursor.execute("SELECT id FROM alerjen_tanimlari")

                mevcut_idler = {
                    row["id"] for row in cursor.fetchall()
                }

                if not set(secili_idler).issubset(mevcut_idler):
                    return "Geçersiz alerjen seçimi.", 400

                cursor.execute("""
                    DELETE FROM musteri_alerjenleri
                    WHERE musteri_id = ?
                """, (musteri_id,))

                for alerjen_id in secili_idler:

                    cursor.execute("""
                        INSERT INTO musteri_alerjenleri
                        (musteri_id, alerjen_id)
                        VALUES (?, ?)
                    """, (musteri_id, alerjen_id))

                baglanti.commit()
                kaydedildi = True

            cursor.execute("""
                SELECT id, ad
                FROM alerjen_tanimlari
                ORDER BY id
            """)

            alerjenler = cursor.fetchall()

            cursor.execute("""
                SELECT alerjen_id
                FROM musteri_alerjenleri
                WHERE musteri_id = ?
            """, (musteri_id,))

            secili_alerjenler = [
                row["alerjen_id"] for row in cursor.fetchall()
            ]

            return render_template(
                "musteri_alerjen.html",
                alerjenler=alerjenler,
                secili_alerjenler=secili_alerjenler,
                kaydedildi=kaydedildi,
                kayit_basarili=kayit_basarili
            )

        finally:
            baglanti.close()


    # ==================================================
    # MÜŞTERİ DİJİTAL MENÜSÜ
    # ==================================================

    @app.route("/menu")
    def musteri_menu():

        if not session.get("musteri_id"):
            return redirect(url_for("musteri_giris"))

        masa_no = session.get("masa_no")

        if masa_no is None or not aktif_masa_mi(masa_no):
            session.pop("masa_no", None)
            return "Lütfen aktif bir masanın QR kodunu okutarak menüye giriş yapın.", 403

        return render_template(
            "menu.html",
            masa_no=masa_no,
            musteri_ad=session.get("musteri_ad", "Misafir")
        )


    # ==================================================
    # MÜŞTERİNİN ALERJEN TERCİHLERİNİ GETİR
    # ==================================================

    @app.route("/api/musteri/alerjenler")
    def musteri_alerjenlerini_getir():

        musteri_id = session.get("musteri_id")

        if not musteri_id:
            return jsonify({
                "basarili": False,
                "mesaj": "Giriş yapmanız gerekiyor."
            }), 401

        baglanti = veritabani_baglantisi()

        try:

            cursor = baglanti.cursor()

            cursor.execute("""
                SELECT a.ad
                FROM musteri_alerjenleri ma
                INNER JOIN alerjen_tanimlari a
                    ON a.id = ma.alerjen_id
                WHERE ma.musteri_id = ?
                ORDER BY a.id
            """, (musteri_id,))

            alerjenler = [
                satir["ad"] for satir in cursor.fetchall()
            ]

            return jsonify({
                "basarili": True,
                "alerjenler": alerjenler
            })

        finally:
            baglanti.close()

    # ==================================================
    # MENÜ VERİLERİNİ GETİR
    # ==================================================

    @app.route("/api/menu/veriler")
    def menu_verileri():

        if not session.get("musteri_id"):
            return jsonify({
                "basarili": False,
                "mesaj": "Giriş yapmanız gerekiyor."
            }), 401

        baglanti = veritabani_baglantisi()

        try:
            cursor = baglanti.cursor()

            # KATEGORİLERİ GETİR
            cursor.execute("""
                SELECT id, ad
                FROM kategoriler
                ORDER BY id
            """)

            kategoriler = [
                {
                    "id": satir["id"],
                    "ad": satir["ad"]
                }
                for satir in cursor.fetchall()
            ]

            # ÜRÜNLERİ GETİR
            cursor.execute("""
                SELECT
                    urunler.id,
                    urunler.ad,
                    urunler.fiyat,
                    urunler.kategori_id,
                    kategoriler.ad AS kategori_adi,
                    urunler.alerjenler,
                    urunler.foto,
                    COALESCE(degerlendirmeler.ortalama_puan, 0)
                        AS ortalama_puan,
                    COALESCE(degerlendirmeler.degerlendirme_sayisi, 0)
                        AS degerlendirme_sayisi

                FROM urunler

                LEFT JOIN kategoriler
                    ON kategoriler.id = urunler.kategori_id

                LEFT JOIN (
                    SELECT
                        urun_id,
                        ROUND(AVG(puan), 1) AS ortalama_puan,
                        COUNT(*) AS degerlendirme_sayisi
                    FROM urun_degerlendirmeleri
                    GROUP BY urun_id
                ) AS degerlendirmeler
                    ON degerlendirmeler.urun_id = urunler.id

                ORDER BY urunler.id
            """)

            urun_satirlari = cursor.fetchall()
            urunler = []

            for satir in urun_satirlari:

                # ÜRÜNÜN SEÇENEK GRUPLARINI GETİR
                cursor.execute("""
                    SELECT
                        id,
                        ad,
                        secim_tipi,
                        zorunlu
                    FROM secenek_gruplari
                    WHERE urun_id = ?
                    ORDER BY id
                """, (satir["id"],))

                grup_satirlari = cursor.fetchall()
                gruplar = []

                for grup in grup_satirlari:

                    # GRUBUN SEÇENEKLERİNİ GETİR
                    cursor.execute("""
                        SELECT
                            id,
                            ad,
                            fiyat_farki
                        FROM urun_secenekleri
                        WHERE grup_id = ?
                        ORDER BY id
                    """, (grup["id"],))

                    secenekler = [
                        {
                            "id": secenek["id"],
                            "ad": secenek["ad"],
                            "fiyat_farki": secenek["fiyat_farki"]
                        }
                        for secenek in cursor.fetchall()
                    ]

                    gruplar.append({
                        "id": grup["id"],
                        "ad": grup["ad"],
                        "secim_tipi": grup["secim_tipi"],
                        "zorunlu": grup["zorunlu"],
                        "secenekler": secenekler
                    })

                foto = satir["foto"]

                # ÜRÜNÜ LİSTEYE EKLE
                urunler.append({
                    "id": satir["id"],
                    "ad": satir["ad"],
                    "fiyat": satir["fiyat"],
                    "kategori_id": satir["kategori_id"],
                    "kategori_adi": satir["kategori_adi"],
                    "alerjenler": satir["alerjenler"] or "",
                    "foto": foto,
                    "foto_url": (
                        url_for(
                            "static",
                            filename="uploads/" + os.path.basename(foto)
                        )
                        if foto else None
                    ),
                    "ortalama_puan": float(satir["ortalama_puan"]),
                    "degerlendirme_sayisi": satir["degerlendirme_sayisi"],
                    "gruplar": gruplar
                })

            return jsonify({
                "kategoriler": kategoriler,
                "urunler": urunler
            })

        finally:
            baglanti.close()


    # ==================================================
    # ÜRÜN DEĞERLENDİRMELERİNİ GETİR
    # ==================================================

    @app.route("/api/urun/<int:urun_id>/degerlendirmeler")
    def urun_degerlendirmelerini_getir(urun_id):

        if not session.get("musteri_id"):
            return jsonify({
                "basarili": False,
                "mesaj": "Giriş yapmanız gerekiyor."
            }), 401

        baglanti = veritabani_baglantisi()

        try:

            cursor = baglanti.cursor()

            # ÜRÜNÜN VARLIĞINI KONTROL ET
            cursor.execute("""
                SELECT id
                FROM urunler
                WHERE id = ?
            """, (urun_id,))

            if not cursor.fetchone():
                return jsonify({
                    "basarili": False,
                    "mesaj": "Ürün bulunamadı."
                }), 404

            # ÜRÜNÜN DEĞERLENDİRMELERİNİ GETİR
            cursor.execute("""
                SELECT
                    urun_degerlendirmeleri.puan,
                    urun_degerlendirmeleri.yorum,
                    urun_degerlendirmeleri.olusturma_tarihi,
                    musteriler.ad,
                    musteriler.soyad

                FROM urun_degerlendirmeleri

                INNER JOIN musteriler
                    ON musteriler.id = urun_degerlendirmeleri.musteri_id

                WHERE urun_degerlendirmeleri.urun_id = ?

                ORDER BY urun_degerlendirmeleri.olusturma_tarihi DESC
            """, (urun_id,))

            degerlendirmeler = []

            for satir in cursor.fetchall():

                degerlendirmeler.append({
                    "puan": satir["puan"],
                    "yorum": satir["yorum"] or "",
                    "musteri_adi": satir["ad"] + " " + satir["soyad"],
                    "tarih": satir["olusturma_tarihi"]
                })

            # ORTALAMA PUANI HESAPLA
            cursor.execute("""
                SELECT
                    ROUND(AVG(puan), 1) AS ortalama_puan,
                    COUNT(*) AS degerlendirme_sayisi
                FROM urun_degerlendirmeleri
                WHERE urun_id = ?
            """, (urun_id,))

            sonuc = cursor.fetchone()

            return jsonify({
                "basarili": True,
                "ortalama_puan": float(sonuc["ortalama_puan"] or 0),
                "degerlendirme_sayisi": sonuc["degerlendirme_sayisi"],
                "degerlendirmeler": degerlendirmeler
            })

        finally:
            baglanti.close()


    # ==================================================
    # ÜRÜN DEĞERLENDİRMESİ KAYDET
    # ==================================================

    @app.route("/api/degerlendirme/ekle", methods=["POST"])
    def urun_degerlendirmesi_ekle():

        musteri_id = session.get("musteri_id")

        if not musteri_id:
            return jsonify({
                "basarili": False,
                "mesaj": "Değerlendirme yapmak için giriş yapmalısınız."
            }), 401

        veri = request.get_json(silent=True) or {}

        siparis_urun_id = veri.get("siparis_urun_id")
        puan = veri.get("puan")
        yorum = (veri.get("yorum") or "").strip()

        # ZORUNLU ALANLARI KONTROL ET
        try:

            if isinstance(siparis_urun_id, bool) or isinstance(puan, bool):
                raise ValueError

            siparis_urun_id = int(siparis_urun_id)
            puan = int(puan)

        except (TypeError, ValueError):

            return jsonify({
                "basarili": False,
                "mesaj": "Geçerli bir ürün ve puan seçmelisiniz."
            }), 400

        if siparis_urun_id <= 0 or puan < 1 or puan > 5:
            return jsonify({
                "basarili": False,
                "mesaj": "Puan 1 ile 5 arasında olmalıdır."
            }), 400

        if len(yorum) > 1000:
            return jsonify({
                "basarili": False,
                "mesaj": "Yorumunuz en fazla 1000 karakter olabilir."
            }), 400

        baglanti = veritabani_baglantisi()

        try:

            cursor = baglanti.cursor()

                        # ÜRÜNÜN BU MÜŞTERİNİN SİPARİŞİNDE
            # VE TESLİM EDİLMİŞ OLDUĞUNU KONTROL ET

            cursor.execute("""
                SELECT
                    siparis_urunleri.id,
                    siparis_urunleri.urun_id,
                    siparisler.durum AS siparis_durumu

                FROM siparis_urunleri

                INNER JOIN siparisler
                    ON siparisler.id = siparis_urunleri.siparis_id

                WHERE siparis_urunleri.id = ?
                  AND siparisler.musteri_id = ?
            """, (siparis_urun_id, musteri_id))

            siparis_urunu = cursor.fetchone()

            if not siparis_urunu:
                return jsonify({
                    "basarili": False,
                    "mesaj": "Bu ürünü değerlendirme yetkiniz bulunmuyor."
                }), 403

            if siparis_urunu["siparis_durumu"] != "Teslim Edildi":
                return jsonify({
                    "basarili": False,
                    "mesaj": "Sipariş teslim edilmeden değerlendirme yapamazsınız."
                }), 403

            urun_id = siparis_urunu["urun_id"]

            # DAHA ÖNCE DEĞERLENDİRİLMİŞ Mİ?
            cursor.execute("""
                SELECT id
                FROM urun_degerlendirmeleri
                WHERE siparis_urun_id = ?
            """, (siparis_urun_id,))

            if cursor.fetchone():
                return jsonify({
                    "basarili": False,
                    "mesaj": "Bu ürünü zaten değerlendirdiniz."
                }), 409

            # DEĞERLENDİRMEYİ KAYDET
            cursor.execute("""
                INSERT INTO urun_degerlendirmeleri
                (
                    siparis_urun_id,
                    urun_id,
                    musteri_id,
                    puan,
                    yorum
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                siparis_urun_id,
                urun_id,
                musteri_id,
                puan,
                yorum
            ))

            baglanti.commit()

            return jsonify({
                "basarili": True,
                "mesaj": "Değerlendirmeniz başarıyla kaydedildi."
            }), 201

        except sqlite3.IntegrityError:

            baglanti.rollback()

            return jsonify({
                "basarili": False,
                "mesaj": "Bu ürün için daha önce değerlendirme yapılmış olabilir."
            }), 409

        except sqlite3.Error:

            baglanti.rollback()

            return jsonify({
                "basarili": False,
                "mesaj": "Değerlendirme kaydedilirken hata oluştu."
            }), 500

        finally:
            baglanti.close()

