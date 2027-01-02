import os
import sqlite3
import uuid
from flask import render_template, request, redirect, url_for, jsonify
from werkzeug.utils import secure_filename
from veritabani_yonetimi import veritabani_baglantisi, urune_otomatik_secenek_ekle

UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "uploads")
IZINLI_UZANTILAR = {"png", "jpg", "jpeg", "webp"}

def izinli_fotograf(dosya_adi):
    return (
        "." in dosya_adi
        and dosya_adi.rsplit(".", 1)[1].lower() in IZINLI_UZANTILAR
    )

def alerjenleri_metne_cevir():

    secilenler = request.form.getlist("alerjenler")

    return ", ".join(
        alerjen.strip()
        for alerjen in secilenler
        if alerjen.strip()
    )

def kayit_ekle(app):
    @app.route("/")
    def ana_sayfa():

        baglanti = veritabani_baglantisi()
        cursor = baglanti.cursor()

        cursor.execute("SELECT * FROM kategoriler ORDER BY ad")
        kategoriler = cursor.fetchall()

        cursor.execute("""
            SELECT urunler.*, kategoriler.ad AS kategori_adi
            FROM urunler
            LEFT JOIN kategoriler
                ON urunler.kategori_id = kategoriler.id
            ORDER BY kategoriler.ad, urunler.ad
        """)

        urunler = cursor.fetchall()

        cursor.execute("SELECT * FROM alerjen_tanimlari ORDER BY ad")
        alerjenler = cursor.fetchall()
        # AKTİF MASALARI GETİR
        cursor.execute("""
            SELECT *
            FROM masalar
            WHERE aktif = 1
            ORDER BY masa_no
        """)

        masalar = cursor.fetchall()

        baglanti.close()
        return render_template(
            "admin.html",
            kategoriler=kategoriler,
            urunler=urunler,
            alerjenler=alerjenler,
            masalar=masalar
        )
    # --------------------------------------------------
    # MASA EKLE
    # --------------------------------------------------

    @app.route("/masa-ekle", methods=["POST"])
    def masa_ekle():

        baglanti = veritabani_baglantisi()

        try:
            cursor = baglanti.cursor()

            cursor.execute("SELECT MAX(masa_no) FROM masalar")
            sonuc = cursor.fetchone()[0]

            yeni_masa_no = (sonuc or 0) + 1

            cursor.execute("""
                INSERT INTO masalar (masa_no, aktif)
                VALUES (?, 1)
            """, (yeni_masa_no,))

            baglanti.commit()

        except sqlite3.Error:
            baglanti.rollback()
            return "Masa eklenirken hata oluştu.", 500

        finally:
            baglanti.close()

        return redirect(url_for("ana_sayfa"))

    # --------------------------------------------------
    # KATEGORİ EKLE
    # --------------------------------------------------

    @app.route("/kategori-ekle", methods=["POST"])
    def kategori_ekle():

        ad = request.form.get("ad", "").strip()

        if ad:

            baglanti = veritabani_baglantisi()
            cursor = baglanti.cursor()

            cursor.execute(
                "INSERT INTO kategoriler (ad) VALUES (?)",
                (ad,)
            )

            baglanti.commit()
            baglanti.close()

        return redirect(url_for("ana_sayfa"))


    # --------------------------------------------------
    # ÜRÜN EKLE
    # --------------------------------------------------

    @app.route("/urun-ekle", methods=["POST"])
    def urun_ekle():

        ad = request.form.get("ad", "").strip()
        fiyat = request.form.get("fiyat", "").strip()
        kategori_id = request.form.get("kategori_id")
        alerjenler = alerjenleri_metne_cevir()

        if not ad or not fiyat or not kategori_id:
            return "Ürün adı, fiyat ve kategori zorunludur!", 400

        try:

            fiyat = float(fiyat.replace(",", "."))

            if fiyat < 0:
                return "Fiyat negatif olamaz!", 400

        except ValueError:
            return "Geçersiz fiyat!", 400

        foto = request.files.get("foto")
        foto_adi = None

        if foto and foto.filename:

            if not izinli_fotograf(foto.filename):
                return "Geçersiz fotoğraf formatı!", 400

            uzanti = foto.filename.rsplit(".", 1)[1].lower()
            foto_adi = secure_filename(uuid.uuid4().hex + "." + uzanti)

            foto.save(os.path.join(UPLOAD_FOLDER, foto_adi))

        baglanti = veritabani_baglantisi()
        cursor = baglanti.cursor()

        cursor.execute("""
            INSERT INTO urunler
            (ad, fiyat, kategori_id, alerjenler, foto)
            VALUES (?, ?, ?, ?, ?)
        """, (ad, fiyat, kategori_id, alerjenler, foto_adi))

        urun_id = cursor.lastrowid

        cursor.execute(
            "SELECT ad FROM kategoriler WHERE id = ?",
            (kategori_id,)
        )

        kategori = cursor.fetchone()

        if kategori:

            urune_otomatik_secenek_ekle(
                cursor,
                urun_id,
                kategori["ad"]
            )

        baglanti.commit()
        baglanti.close()

        return redirect(url_for("ana_sayfa"))

    # --------------------------------------------------
    # ÜRÜN SİL
    # --------------------------------------------------

    @app.route("/urun-sil/<int:id>")
    def urun_sil(id):

        baglanti = veritabani_baglantisi()
        cursor = baglanti.cursor()

        cursor.execute(
            "SELECT foto FROM urunler WHERE id = ?",
            (id,)
        )

        urun = cursor.fetchone()

        if urun and urun["foto"]:

            foto_yolu = os.path.join(
                UPLOAD_FOLDER,
                os.path.basename(urun["foto"])
            )

            if os.path.exists(foto_yolu):
                os.remove(foto_yolu)

        cursor.execute(
            "DELETE FROM urunler WHERE id = ?",
            (id,)
        )

        baglanti.commit()
        baglanti.close()

        return redirect(url_for("ana_sayfa"))


    # --------------------------------------------------
    # KATEGORİ SİL
    # --------------------------------------------------

    @app.route("/kategori-sil/<int:id>")
    def kategori_sil(id):

        baglanti = veritabani_baglantisi()
        cursor = baglanti.cursor()

        cursor.execute(
            "DELETE FROM kategoriler WHERE id = ?",
            (id,)
        )

        baglanti.commit()
        baglanti.close()

        return redirect(url_for("ana_sayfa"))


    # --------------------------------------------------
    # ALERJEN EKLE
    # --------------------------------------------------

    @app.route("/alerjen-ekle", methods=["POST"])
    def alerjen_ekle():

        ad = request.form.get("ad", "").strip()

        if ad:

            baglanti = veritabani_baglantisi()
            cursor = baglanti.cursor()

            cursor.execute("""
                INSERT OR IGNORE INTO alerjen_tanimlari (ad)
                VALUES (?)
            """, (ad,))

            baglanti.commit()
            baglanti.close()

        return redirect(url_for("ana_sayfa"))


    # --------------------------------------------------
    # ALERJEN SİL
    # --------------------------------------------------

    @app.route("/alerjen-sil/<int:id>")
    def alerjen_sil(id):

        baglanti = veritabani_baglantisi()
        cursor = baglanti.cursor()

        cursor.execute(
            "DELETE FROM musteri_alerjenleri WHERE alerjen_id = ?",
            (id,)
        )

        cursor.execute(
            "DELETE FROM alerjen_tanimlari WHERE id = ?",
            (id,)
        )

        baglanti.commit()
        baglanti.close()

        return redirect(url_for("ana_sayfa"))


    # --------------------------------------------------
    # ÜRÜN DÜZENLE SAYFASI
    # --------------------------------------------------

    @app.route("/urun-duzenle/<int:id>")
    def urun_duzenle(id):

        baglanti = veritabani_baglantisi()
        cursor = baglanti.cursor()

        cursor.execute(
            "SELECT * FROM urunler WHERE id = ?",
            (id,)
        )

        urun = cursor.fetchone()

        if not urun:
            baglanti.close()
            return "Ürün bulunamadı!", 404

        cursor.execute("SELECT * FROM kategoriler ORDER BY ad")
        kategoriler = cursor.fetchall()

        cursor.execute("SELECT * FROM alerjen_tanimlari ORDER BY ad")
        alerjenler = cursor.fetchall()

        secili_alerjenler = [
            a.strip()
            for a in (urun["alerjenler"] or "").split(",")
            if a.strip()
        ]

        baglanti.close()

        return render_template(
            "urun_duzenle.html",
            urun=urun,
            kategoriler=kategoriler,
            alerjenler=alerjenler,
            secili_alerjenler=secili_alerjenler
        )


    # --------------------------------------------------
    # ÜRÜN GÜNCELLE
    # --------------------------------------------------

    @app.route("/urun-guncelle/<int:id>", methods=["POST"])
    def urun_guncelle(id):

        ad = request.form.get("ad", "").strip()
        fiyat = request.form.get("fiyat", "").strip()
        kategori_id = request.form.get("kategori_id")
        alerjenler = alerjenleri_metne_cevir()

        if not ad or not fiyat or not kategori_id:
            return "Ürün adı, fiyat ve kategori zorunludur!", 400

        try:

            fiyat = float(fiyat.replace(",", "."))

            if fiyat < 0:
                return "Fiyat negatif olamaz!", 400

        except ValueError:
            return "Geçersiz fiyat!", 400

        baglanti = veritabani_baglantisi()
        cursor = baglanti.cursor()

        cursor.execute(
            "SELECT foto FROM urunler WHERE id = ?",
            (id,)
        )

        mevcut_urun = cursor.fetchone()

        if not mevcut_urun:
            baglanti.close()
            return "Ürün bulunamadı!", 404

        foto_adi = mevcut_urun["foto"]

        foto = request.files.get("foto")

        if foto and foto.filename:

            if not izinli_fotograf(foto.filename):
                baglanti.close()
                return "Geçersiz fotoğraf formatı!", 400

            uzanti = foto.filename.rsplit(".", 1)[1].lower()
            yeni_foto_adi = secure_filename(uuid.uuid4().hex + "." + uzanti)

            foto.save(os.path.join(UPLOAD_FOLDER, yeni_foto_adi))

            if foto_adi:

                eski_foto_yolu = os.path.join(
                    UPLOAD_FOLDER,
                    os.path.basename(foto_adi)
                )

                if os.path.exists(eski_foto_yolu):
                    os.remove(eski_foto_yolu)

            foto_adi = yeni_foto_adi

        elif request.form.get("fotograf_sil") == "1":

            if foto_adi:

                eski_foto_yolu = os.path.join(
                    UPLOAD_FOLDER,
                    os.path.basename(foto_adi)
                )

                if os.path.exists(eski_foto_yolu):
                    os.remove(eski_foto_yolu)

            foto_adi = None

        cursor.execute("""
            UPDATE urunler
            SET
                ad = ?,
                fiyat = ?,
                kategori_id = ?,
                alerjenler = ?,
                foto = ?
            WHERE id = ?
        """, (
            ad,
            fiyat,
            kategori_id,
            alerjenler,
            foto_adi,
            id
        ))

        cursor.execute(
            "SELECT ad FROM kategoriler WHERE id = ?",
            (kategori_id,)
        )

        kategori = cursor.fetchone()

        if kategori:

            urune_otomatik_secenek_ekle(
                cursor,
                id,
                kategori["ad"]
            )

        baglanti.commit()
        baglanti.close()

        return redirect(url_for("ana_sayfa"))


    # ==================================================
    # ÜRÜN SEÇENEKLERİ YÖNETİMİ
    # ==================================================

    @app.route("/urun-secenekleri/<int:urun_id>")
    def urun_secenekleri(urun_id):

        baglanti = veritabani_baglantisi()
        cursor = baglanti.cursor()

        cursor.execute(
            "SELECT * FROM urunler WHERE id = ?",
            (urun_id,)
        )

        urun = cursor.fetchone()

        if not urun:
            baglanti.close()
            return "Ürün bulunamadı!", 404

        cursor.execute("""
            SELECT *
            FROM secenek_gruplari
            WHERE urun_id = ?
            ORDER BY id
        """, (urun_id,))

        gruplar = cursor.fetchall()

        secenekler = {}

        for grup in gruplar:

            cursor.execute("""
                SELECT *
                FROM urun_secenekleri
                WHERE grup_id = ?
                ORDER BY id
            """, (grup["id"],))

            secenekler[grup["id"]] = cursor.fetchall()

        baglanti.close()

        return render_template(
            "urun_secenekleri.html",
            urun=urun,
            gruplar=gruplar,
            secenekler=secenekler
        )


    # --------------------------------------------------
    # SEÇENEK GRUBU EKLE
    # --------------------------------------------------

    @app.route("/secenek-grubu-ekle", methods=["POST"])
    def secenek_grubu_ekle():

        urun_id = request.form.get("urun_id")
        ad = request.form.get("ad", "").strip()
        secim_tipi = request.form.get("secim_tipi", "tek")
        zorunlu = 1 if request.form.get("zorunlu") else 0

        if not urun_id or not ad:
            return "Grup adı ve ürün zorunludur!", 400

        if secim_tipi not in ("tek", "coklu"):
            return "Geçersiz seçim tipi!", 400

        baglanti = veritabani_baglantisi()
        cursor = baglanti.cursor()

        cursor.execute("""
            INSERT INTO secenek_gruplari
            (urun_id, ad, secim_tipi, zorunlu)
            VALUES (?, ?, ?, ?)
        """, (urun_id, ad, secim_tipi, zorunlu))

        baglanti.commit()
        baglanti.close()

        return redirect(
            url_for("urun_secenekleri", urun_id=urun_id)
        )


    # --------------------------------------------------
    # SEÇENEK GRUBU GÜNCELLE
    # --------------------------------------------------

    @app.route("/secenek-grubu-guncelle", methods=["POST"])
    def secenek_grubu_guncelle():

        grup_id = request.form.get("grup_id")
        ad = request.form.get("ad", "").strip()
        secim_tipi = request.form.get("secim_tipi", "tek")
        zorunlu = 1 if request.form.get("zorunlu") else 0

        if not grup_id or not ad:
            return "Grup bilgileri eksik!", 400

        if secim_tipi not in ("tek", "coklu"):
            return "Geçersiz seçim tipi!", 400

        baglanti = veritabani_baglantisi()
        cursor = baglanti.cursor()

        cursor.execute("""
            SELECT urun_id
            FROM secenek_gruplari
            WHERE id = ?
        """, (grup_id,))

        grup = cursor.fetchone()

        if not grup:
            baglanti.close()
            return "Seçenek grubu bulunamadı!", 404

        cursor.execute("""
            UPDATE secenek_gruplari
            SET ad = ?, secim_tipi = ?, zorunlu = ?
            WHERE id = ?
        """, (ad, secim_tipi, zorunlu, grup_id))

        baglanti.commit()
        baglanti.close()

        return redirect(
            url_for("urun_secenekleri", urun_id=grup["urun_id"])
        )


    # --------------------------------------------------
    # SEÇENEK GRUBU SİL
    # --------------------------------------------------

    @app.route("/secenek-grubu-sil/<int:grup_id>", methods=["POST"])
    def secenek_grubu_sil(grup_id):

        baglanti = veritabani_baglantisi()
        cursor = baglanti.cursor()

        cursor.execute("""
            SELECT urun_id
            FROM secenek_gruplari
            WHERE id = ?
        """, (grup_id,))

        grup = cursor.fetchone()

        if not grup:
            baglanti.close()
            return "Seçenek grubu bulunamadı!", 404

        urun_id = grup["urun_id"]

        cursor.execute(
            "DELETE FROM urun_secenekleri WHERE grup_id = ?",
            (grup_id,)
        )

        cursor.execute(
            "DELETE FROM secenek_gruplari WHERE id = ?",
            (grup_id,)
        )

        baglanti.commit()
        baglanti.close()

        return redirect(
            url_for("urun_secenekleri", urun_id=urun_id)
        )


    # --------------------------------------------------
    # SEÇENEK EKLE
    # --------------------------------------------------

    @app.route("/secenek-ekle", methods=["POST"])
    def secenek_ekle():

        grup_id = request.form.get("grup_id")
        ad = request.form.get("ad", "").strip()
        fiyat_farki = request.form.get("fiyat_farki", "0")

        if not grup_id or not ad:
            return "Seçenek bilgileri eksik!", 400

        try:
            fiyat_farki = float(fiyat_farki.replace(",", "."))
        except ValueError:
            return "Geçersiz fiyat farkı!", 400

        baglanti = veritabani_baglantisi()
        cursor = baglanti.cursor()

        cursor.execute("""
            INSERT INTO urun_secenekleri
            (grup_id, ad, fiyat_farki)
            VALUES (?, ?, ?)
        """, (grup_id, ad, fiyat_farki))

        cursor.execute("""
            SELECT urun_id
            FROM secenek_gruplari
            WHERE id = ?
        """, (grup_id,))

        grup = cursor.fetchone()

        baglanti.commit()
        baglanti.close()

        if not grup:
            return "Seçenek grubu bulunamadı!", 404

        return redirect(
            url_for("urun_secenekleri", urun_id=grup["urun_id"])
        )


    # --------------------------------------------------
    # SEÇENEK GÜNCELLE
    # --------------------------------------------------

    @app.route("/secenek-guncelle", methods=["POST"])
    def secenek_guncelle():

        secenek_id = request.form.get("secenek_id")
        ad = request.form.get("ad", "").strip()
        fiyat_farki = request.form.get("fiyat_farki", "0")

        if not secenek_id or not ad:
            return "Seçenek bilgileri eksik!", 400

        try:
            fiyat_farki = float(fiyat_farki.replace(",", "."))
        except ValueError:
            return "Geçersiz fiyat farkı!", 400

        baglanti = veritabani_baglantisi()
        cursor = baglanti.cursor()

        cursor.execute("""
            SELECT sg.urun_id
            FROM urun_secenekleri us
            INNER JOIN secenek_gruplari sg
                ON sg.id = us.grup_id
            WHERE us.id = ?
        """, (secenek_id,))

        secenek = cursor.fetchone()

        if not secenek:
            baglanti.close()
            return "Seçenek bulunamadı!", 404

        cursor.execute("""
            UPDATE urun_secenekleri
            SET ad = ?, fiyat_farki = ?
            WHERE id = ?
        """, (ad, fiyat_farki, secenek_id))

        baglanti.commit()
        baglanti.close()

        return redirect(
            url_for("urun_secenekleri", urun_id=secenek["urun_id"])
        )


    # --------------------------------------------------
    # SEÇENEK SİL
    # --------------------------------------------------

    @app.route("/secenek-sil/<int:secenek_id>", methods=["POST"])
    def secenek_sil(secenek_id):

        baglanti = veritabani_baglantisi()
        cursor = baglanti.cursor()

        cursor.execute("""
            SELECT sg.urun_id
            FROM urun_secenekleri us
            INNER JOIN secenek_gruplari sg
                ON sg.id = us.grup_id
            WHERE us.id = ?
        """, (secenek_id,))

        secenek = cursor.fetchone()

        if not secenek:
            baglanti.close()
            return "Seçenek bulunamadı!", 404

        cursor.execute(
            "DELETE FROM urun_secenekleri WHERE id = ?",
            (secenek_id,)
        )

        baglanti.commit()
        baglanti.close()

        return redirect(
            url_for("urun_secenekleri", urun_id=secenek["urun_id"])
        )


    # ==================================================
    # ÜRÜN SEÇENEKLERİNİ API İLE GETİR
    # ==================================================

    @app.route("/api/urunler/<int:urun_id>/secenekler")
    def urun_seceneklerini_getir(urun_id):

        baglanti = veritabani_baglantisi()
        cursor = baglanti.cursor()

        try:

            cursor.execute("""
                SELECT id, ad, fiyat
                FROM urunler
                WHERE id = ?
            """, (urun_id,))

            urun = cursor.fetchone()

            if not urun:
                return jsonify({
                    "basarili": False,
                    "mesaj": "Ürün bulunamadı."
                }), 404

            cursor.execute("""
                SELECT id, ad, secim_tipi, zorunlu
                FROM secenek_gruplari
                WHERE urun_id = ?
                ORDER BY id
            """, (urun_id,))

            gruplar = []

            for grup in cursor.fetchall():

                cursor.execute("""
                    SELECT id, ad, fiyat_farki
                    FROM urun_secenekleri
                    WHERE grup_id = ?
                    ORDER BY id
                """, (grup["id"],))

                gruplar.append({
                    "id": grup["id"],
                    "ad": grup["ad"],
                    "secim_tipi": grup["secim_tipi"],
                    "zorunlu": grup["zorunlu"],
                    "secenekler": [
                        {
                            "id": secenek["id"],
                            "ad": secenek["ad"],
                            "fiyat_farki": secenek["fiyat_farki"]
                        }
                        for secenek in cursor.fetchall()
                    ]
                })

            return jsonify({
                "basarili": True,
                "urun": {
                    "id": urun["id"],
                    "ad": urun["ad"],
                    "fiyat": urun["fiyat"]
                },
                "gruplar": gruplar
            })

        finally:
            baglanti.close()
