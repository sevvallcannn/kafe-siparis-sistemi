from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3
import os
from werkzeug.utils import secure_filename
import uuid

app = Flask(__name__)

# --------------------------------------------------
# AYARLAR
# --------------------------------------------------

UPLOAD_FOLDER = os.path.join(app.root_path, "static", "uploads")
DATABASE = os.path.join(app.root_path, "kafe_siparis.db")

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

IZINLI_UZANTILAR = {"png", "jpg", "jpeg", "webp"}


# --------------------------------------------------
# VERİTABANI BAĞLANTISI
# --------------------------------------------------

def veritabani_baglantisi():
    baglanti = sqlite3.connect(DATABASE)
    baglanti.row_factory = sqlite3.Row
    baglanti.execute("PRAGMA foreign_keys = ON")
    return baglanti


# --------------------------------------------------
# FOTOĞRAF KONTROLÜ
# --------------------------------------------------

def izinli_fotograf(dosya_adi):
    return (
        "." in dosya_adi
        and dosya_adi.rsplit(".", 1)[1].lower() in IZINLI_UZANTILAR
    )


# --------------------------------------------------
# VERİTABANI TABLOLARI
# --------------------------------------------------

def veritabani_olustur():
    baglanti = veritabani_baglantisi()
    cursor = baglanti.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS kategoriler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ad TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS urunler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ad TEXT NOT NULL,
            fiyat REAL NOT NULL,
            kategori_id INTEGER,
            alerjenler TEXT,
            foto TEXT,
            FOREIGN KEY (kategori_id)
                REFERENCES kategoriler(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alerjen_tanimlari (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ad TEXT NOT NULL UNIQUE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS secenek_gruplari (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            urun_id INTEGER NOT NULL,
            ad TEXT NOT NULL,
            secim_tipi TEXT NOT NULL DEFAULT 'tek',
            zorunlu INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (urun_id)
                REFERENCES urunler(id)
                ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS urun_secenekleri (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            grup_id INTEGER NOT NULL,
            ad TEXT NOT NULL,
            fiyat_farki REAL NOT NULL DEFAULT 0,
            FOREIGN KEY (grup_id)
                REFERENCES secenek_gruplari(id)
                ON DELETE CASCADE
        )
    """)

    baglanti.commit()
    baglanti.close()


# ==================================================
# KATEGORİYE GÖRE OTOMATİK ÜRÜN SEÇENEKLERİ
# ==================================================

IÇECEK_KATEGORILERI = [
    "sıcak kahveler",
    "soğuk kahveler",
    "sıcak içecekler",
    "soğuk içecekler"
]

KAHVE_KATEGORILERI = [
    "sıcak kahveler",
    "soğuk kahveler"
]


def metni_duzenle(metin):
    return (metin or "").strip().casefold()


def grup_olustur(cursor, urun_id, grup_adi, secim_tipi, zorunlu, secenekler):
    """
    Üründe aynı isimli grup varsa tekrar oluşturmaz.
    Eksik seçenekleri tamamlar.
    """

    cursor.execute("""
        SELECT id
        FROM secenek_gruplari
        WHERE urun_id = ?
    """, (urun_id,))

    mevcut_gruplar = cursor.fetchall()

    grup_id = None

    for grup in mevcut_gruplar:
        cursor.execute(
            "SELECT ad FROM secenek_gruplari WHERE id = ?",
            (grup["id"],)
        )

        bulunan = cursor.fetchone()

        if bulunan and metni_duzenle(bulunan["ad"]) == metni_duzenle(grup_adi):
            grup_id = grup["id"]
            break

    if grup_id is None:
        cursor.execute("""
            INSERT INTO secenek_gruplari
            (urun_id, ad, secim_tipi, zorunlu)
            VALUES (?, ?, ?, ?)
        """, (urun_id, grup_adi, secim_tipi, zorunlu))

        grup_id = cursor.lastrowid

    else:
        cursor.execute("""
            UPDATE secenek_gruplari
            SET secim_tipi = ?, zorunlu = ?
            WHERE id = ?
        """, (secim_tipi, zorunlu, grup_id))

    cursor.execute("""
        SELECT ad
        FROM urun_secenekleri
        WHERE grup_id = ?
    """, (grup_id,))

    mevcut_secenekler = {
        metni_duzenle(row["ad"])
        for row in cursor.fetchall()
    }

    for secenek_adi in secenekler:
        if metni_duzenle(secenek_adi) not in mevcut_secenekler:
            cursor.execute("""
                INSERT INTO urun_secenekleri
                (grup_id, ad, fiyat_farki)
                VALUES (?, ?, 0)
            """, (grup_id, secenek_adi))


def urune_otomatik_secenek_ekle(cursor, urun_id, kategori_adi):
    kategori = metni_duzenle(kategori_adi)

    if kategori not in IÇECEK_KATEGORILERI:
        return

    # Bütün içeceklerde boyut seçeneği
    grup_olustur(
        cursor,
        urun_id,
        "Boyut",
        "tek",
        1,
        ["Küçük Boy", "Orta Boy", "Büyük Boy"]
    )

    # Süt ve şurup sadece kahvelerde
    if kategori in KAHVE_KATEGORILERI:

        grup_olustur(
            cursor,
            urun_id,
            "Süt Tercihi",
            "tek",
            0,
            [
                "Normal Süt",
                "Laktozsuz Süt",
                "Badem Sütü",
                "Yulaf Sütü"
            ]
        )

        grup_olustur(
            cursor,
            urun_id,
            "Şurup",
            "coklu",
            0,
            [
                "Vanilya Şurubu",
                "Karamel Şurubu",
                "Fındık Şurubu",
                "Çikolata Şurubu"
            ]
        )


def mevcut_urunlere_otomatik_secenek_ekle():
    """
    Uygulama ilk açıldığında mevcut içecekleri kontrol eder.
    Eksik otomatik seçenekleri tamamlar.
    """

    baglanti = veritabani_baglantisi()
    cursor = baglanti.cursor()

    cursor.execute("""
        SELECT
            urunler.id,
            kategoriler.ad AS kategori_adi
        FROM urunler
        LEFT JOIN kategoriler
            ON urunler.kategori_id = kategoriler.id
    """)

    urunler = cursor.fetchall()

    for urun in urunler:
        urune_otomatik_secenek_ekle(
            cursor,
            urun["id"],
            urun["kategori_adi"]
        )

    baglanti.commit()
    baglanti.close()


# --------------------------------------------------
# ALERJENLERİ METNE DÖNÜŞTÜR
# --------------------------------------------------

def alerjenleri_metne_cevir():
    secilenler = request.form.getlist("alerjenler")

    return ", ".join(
        alerjen.strip()
        for alerjen in secilenler
        if alerjen.strip()
    )


# --------------------------------------------------
# ANA SAYFA
# --------------------------------------------------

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

    baglanti.close()

    return render_template(
        "admin.html",
        kategoriler=kategoriler,
        urunler=urunler,
        alerjenler=alerjenler
    )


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

@app.route("/urun-sil/<int:id>", methods=["GET", "POST"])
def urun_sil(id):
    baglanti = veritabani_baglantisi()
    cursor = baglanti.cursor()

    cursor.execute(
        "SELECT foto FROM urunler WHERE id = ?",
        (id,)
    )

    sonuc = cursor.fetchone()

    cursor.execute(
        "DELETE FROM urunler WHERE id = ?",
        (id,)
    )

    baglanti.commit()
    baglanti.close()

    if sonuc and sonuc["foto"]:
        yol = os.path.join(
            UPLOAD_FOLDER,
            os.path.basename(sonuc["foto"])
        )

        if os.path.exists(yol):
            os.remove(yol)

    return redirect(url_for("ana_sayfa"))


# --------------------------------------------------
# KATEGORİ SİL
# --------------------------------------------------

@app.route("/kategori-sil/<int:id>")
def kategori_sil(id):
    baglanti = veritabani_baglantisi()
    cursor = baglanti.cursor()

    cursor.execute(
        "SELECT COUNT(*) FROM urunler WHERE kategori_id = ?",
        (id,)
    )

    urun_sayisi = cursor.fetchone()[0]

    if urun_sayisi > 0:
        baglanti.close()

        return """
        <script>
        alert('Bu kategoride ürünler var. Önce ürünleri başka kategoriye taşımalısın!');
        window.location.href = '/';
        </script>
        """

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

        cursor.execute(
            "INSERT OR IGNORE INTO alerjen_tanimlari (ad) VALUES (?)",
            (ad,)
        )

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
        "SELECT ad FROM alerjen_tanimlari WHERE id = ?",
        (id,)
    )

    sonuc = cursor.fetchone()

    if sonuc:
        silinecek_alerjen = sonuc["ad"]

        cursor.execute("SELECT id, alerjenler FROM urunler")
        urunler = cursor.fetchall()

        for urun in urunler:
            mevcut = [
                a.strip()
                for a in (urun["alerjenler"] or "").split(",")
                if a.strip()
            ]

            yeni = [
                a for a in mevcut
                if a.casefold() != silinecek_alerjen.casefold()
            ]

            cursor.execute(
                "UPDATE urunler SET alerjenler = ? WHERE id = ?",
                (", ".join(yeni), urun["id"])
            )

        cursor.execute(
            "DELETE FROM alerjen_tanimlari WHERE id = ?",
            (id,)
        )

    baglanti.commit()
    baglanti.close()

    return redirect(url_for("ana_sayfa"))


# --------------------------------------------------
# ÜRÜN DÜZENLEME SAYFASI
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

    cursor.execute("SELECT * FROM kategoriler ORDER BY ad")
    kategoriler = cursor.fetchall()

    cursor.execute("SELECT * FROM alerjen_tanimlari ORDER BY ad")
    alerjenler = cursor.fetchall()

    baglanti.close()

    if urun is None:
        return "Ürün bulunamadı!", 404

    secili_alerjenler = [
        a.strip()
        for a in (urun["alerjenler"] or "").split(",")
        if a.strip()
    ]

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

    foto = request.files.get("foto")
    foto_sil = request.form.get("foto_sil") == "1"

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

    sonuc = cursor.fetchone()

    if sonuc is None:
        baglanti.close()
        return "Ürün bulunamadı!", 404

    eski_foto = sonuc["foto"]
    foto_adi = None if foto_sil else eski_foto

    if foto and foto.filename:
        if not izinli_fotograf(foto.filename):
            baglanti.close()
            return "Geçersiz fotoğraf formatı!", 400

        uzanti = foto.filename.rsplit(".", 1)[1].lower()
        foto_adi = secure_filename(uuid.uuid4().hex + "." + uzanti)

        foto.save(os.path.join(UPLOAD_FOLDER, foto_adi))

    cursor.execute("""
        UPDATE urunler
        SET ad = ?,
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

    if eski_foto and eski_foto != foto_adi:
        eski_yol = os.path.join(
            UPLOAD_FOLDER,
            os.path.basename(eski_foto)
        )

        if os.path.exists(eski_yol):
            os.remove(eski_yol)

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

    if urun is None:
        baglanti.close()
        return "Ürün bulunamadı!", 404

    cursor.execute("""
        SELECT *
        FROM secenek_gruplari
        WHERE urun_id = ?
        ORDER BY id
    """, (urun_id,))

    grup_kayitlari = cursor.fetchall()
    gruplar = []

    for grup in grup_kayitlari:
        cursor.execute("""
            SELECT *
            FROM urun_secenekleri
            WHERE grup_id = ?
            ORDER BY id
        """, (grup["id"],))

        secenekler = cursor.fetchall()

        gruplar.append({
            "id": grup["id"],
            "ad": grup["ad"],
            "secim_tipi": grup["secim_tipi"],
            "zorunlu": grup["zorunlu"],
            "secenekler": secenekler
        })

    baglanti.close()

    return render_template(
        "urun_secenekleri.html",
        urun=urun,
        gruplar=gruplar
    )


# --------------------------------------------------
# SEÇENEK GRUBU EKLE
# --------------------------------------------------

@app.route("/secenek-grubu-ekle/<int:urun_id>", methods=["POST"])
def secenek_grubu_ekle(urun_id):
    ad = request.form.get("ad", "").strip()
    secim_tipi = request.form.get("secim_tipi", "tek")
    zorunlu = 1 if request.form.get("zorunlu") == "1" else 0

    if not ad:
        return "Seçenek grubu adı boş olamaz!", 400

    if secim_tipi not in ("tek", "coklu"):
        return "Geçersiz seçim tipi!", 400

    baglanti = veritabani_baglantisi()
    cursor = baglanti.cursor()

    cursor.execute(
        "SELECT id FROM urunler WHERE id = ?",
        (urun_id,)
    )

    if cursor.fetchone() is None:
        baglanti.close()
        return "Ürün bulunamadı!", 404

    cursor.execute("""
        INSERT INTO secenek_gruplari
        (urun_id, ad, secim_tipi, zorunlu)
        VALUES (?, ?, ?, ?)
    """, (urun_id, ad, secim_tipi, zorunlu))

    baglanti.commit()
    baglanti.close()

    return redirect(url_for("urun_secenekleri", urun_id=urun_id))


# --------------------------------------------------
# SEÇENEK GRUBU GÜNCELLE
# --------------------------------------------------

@app.route("/secenek-grubu-guncelle/<int:grup_id>", methods=["POST"])
def secenek_grubu_guncelle(grup_id):
    ad = request.form.get("ad", "").strip()
    secim_tipi = request.form.get("secim_tipi", "tek")
    zorunlu = 1 if request.form.get("zorunlu") == "1" else 0

    if not ad:
        return "Seçenek grubu adı boş olamaz!", 400

    if secim_tipi not in ("tek", "coklu"):
        return "Geçersiz seçim tipi!", 400

    baglanti = veritabani_baglantisi()
    cursor = baglanti.cursor()

    cursor.execute(
        "SELECT urun_id FROM secenek_gruplari WHERE id = ?",
        (grup_id,)
    )

    grup = cursor.fetchone()

    if grup is None:
        baglanti.close()
        return "Seçenek grubu bulunamadı!", 404

    urun_id = grup["urun_id"]

    cursor.execute("""
        UPDATE secenek_gruplari
        SET ad = ?, secim_tipi = ?, zorunlu = ?
        WHERE id = ?
    """, (ad, secim_tipi, zorunlu, grup_id))

    baglanti.commit()
    baglanti.close()

    return redirect(url_for("urun_secenekleri", urun_id=urun_id))


# --------------------------------------------------
# SEÇENEK GRUBU SİL
# --------------------------------------------------

@app.route("/secenek-grubu-sil/<int:grup_id>", methods=["POST"])
def secenek_grubu_sil(grup_id):
    baglanti = veritabani_baglantisi()
    cursor = baglanti.cursor()

    cursor.execute(
        "SELECT urun_id FROM secenek_gruplari WHERE id = ?",
        (grup_id,)
    )

    grup = cursor.fetchone()

    if grup is None:
        baglanti.close()
        return redirect(url_for("ana_sayfa"))

    urun_id = grup["urun_id"]

    cursor.execute(
        "DELETE FROM secenek_gruplari WHERE id = ?",
        (grup_id,)
    )

    baglanti.commit()
    baglanti.close()

    return redirect(url_for("urun_secenekleri", urun_id=urun_id))


# --------------------------------------------------
# SEÇENEK EKLE
# --------------------------------------------------

@app.route("/secenek-ekle/<int:grup_id>", methods=["POST"])
def secenek_ekle(grup_id):
    ad = request.form.get("ad", "").strip()
    fiyat_farki = request.form.get("fiyat_farki", "0").strip()

    if not ad:
        return "Seçenek adı boş olamaz!", 400

    try:
        fiyat_farki = float(fiyat_farki.replace(",", "."))

        if fiyat_farki < 0:
            return "Fiyat farkı negatif olamaz!", 400

    except ValueError:
        return "Geçersiz fiyat farkı!", 400

    baglanti = veritabani_baglantisi()
    cursor = baglanti.cursor()

    cursor.execute(
        "SELECT urun_id FROM secenek_gruplari WHERE id = ?",
        (grup_id,)
    )

    grup = cursor.fetchone()

    if grup is None:
        baglanti.close()
        return "Seçenek grubu bulunamadı!", 404

    urun_id = grup["urun_id"]

    cursor.execute("""
        INSERT INTO urun_secenekleri
        (grup_id, ad, fiyat_farki)
        VALUES (?, ?, ?)
    """, (grup_id, ad, fiyat_farki))

    baglanti.commit()
    baglanti.close()

    return redirect(url_for("urun_secenekleri", urun_id=urun_id))


# --------------------------------------------------
# SEÇENEK GÜNCELLE
# --------------------------------------------------

@app.route("/secenek-guncelle/<int:secenek_id>", methods=["POST"])
def secenek_guncelle(secenek_id):
    ad = request.form.get("ad", "").strip()
    fiyat_farki = request.form.get("fiyat_farki", "0").strip()

    if not ad:
        return "Seçenek adı boş olamaz!", 400

    try:
        fiyat_farki = float(fiyat_farki.replace(",", "."))

        if fiyat_farki < 0:
            return "Fiyat farkı negatif olamaz!", 400

    except ValueError:
        return "Geçersiz fiyat farkı!", 400

    baglanti = veritabani_baglantisi()
    cursor = baglanti.cursor()

    cursor.execute("""
        SELECT secenek_gruplari.urun_id
        FROM urun_secenekleri
        JOIN secenek_gruplari
            ON secenek_gruplari.id = urun_secenekleri.grup_id
        WHERE urun_secenekleri.id = ?
    """, (secenek_id,))

    sonuc = cursor.fetchone()

    if sonuc is None:
        baglanti.close()
        return "Seçenek bulunamadı!", 404

    urun_id = sonuc["urun_id"]

    cursor.execute("""
        UPDATE urun_secenekleri
        SET ad = ?, fiyat_farki = ?
        WHERE id = ?
    """, (ad, fiyat_farki, secenek_id))

    baglanti.commit()
    baglanti.close()

    return redirect(url_for("urun_secenekleri", urun_id=urun_id))


# --------------------------------------------------
# SEÇENEK SİL
# --------------------------------------------------

@app.route("/secenek-sil/<int:secenek_id>", methods=["POST"])
def secenek_sil(secenek_id):
    baglanti = veritabani_baglantisi()
    cursor = baglanti.cursor()

    cursor.execute("""
        SELECT secenek_gruplari.urun_id
        FROM urun_secenekleri
        JOIN secenek_gruplari
            ON secenek_gruplari.id = urun_secenekleri.grup_id
        WHERE urun_secenekleri.id = ?
    """, (secenek_id,))

    sonuc = cursor.fetchone()

    if sonuc is None:
        baglanti.close()
        return redirect(url_for("ana_sayfa"))

    urun_id = sonuc["urun_id"]

    cursor.execute(
        "DELETE FROM urun_secenekleri WHERE id = ?",
        (secenek_id,)
    )

    baglanti.commit()
    baglanti.close()

    return redirect(url_for("urun_secenekleri", urun_id=urun_id))


# ==================================================
# MÜŞTERİ PANELİ İÇİN SEÇENEK API'Sİ
# ==================================================

@app.route("/api/urunler/<int:urun_id>/secenekler")
def urun_secenekleri_api(urun_id):
    baglanti = veritabani_baglantisi()
    cursor = baglanti.cursor()

    cursor.execute(
        "SELECT id, ad, fiyat FROM urunler WHERE id = ?",
        (urun_id,)
    )

    urun = cursor.fetchone()

    if urun is None:
        baglanti.close()
        return jsonify({"hata": "Ürün bulunamadı"}), 404

    cursor.execute("""
        SELECT *
        FROM secenek_gruplari
        WHERE urun_id = ?
        ORDER BY id
    """, (urun_id,))

    grup_kayitlari = cursor.fetchall()
    gruplar = []

    for grup in grup_kayitlari:
        cursor.execute("""
            SELECT id, ad, fiyat_farki
            FROM urun_secenekleri
            WHERE grup_id = ?
            ORDER BY id
        """, (grup["id"],))

        secenekler = cursor.fetchall()

        gruplar.append({
            "id": grup["id"],
            "ad": grup["ad"],
            "secim_tipi": grup["secim_tipi"],
            "zorunlu": bool(grup["zorunlu"]),
            "secenekler": [
                {
                    "id": secenek["id"],
                    "ad": secenek["ad"],
                    "fiyat_farki": secenek["fiyat_farki"]
                }
                for secenek in secenekler
            ]
        })

    sonuc = {
        "urun_id": urun["id"],
        "urun_adi": urun["ad"],
        "urun_fiyati": urun["fiyat"],
        "gruplar": gruplar
    }

    baglanti.close()

    return jsonify(sonuc)


# --------------------------------------------------
# UYGULAMAYI BAŞLAT
# --------------------------------------------------

veritabani_olustur()

# Mevcut içecek ürünlerine eksik otomatik seçenekleri ekle.
mevcut_urunlere_otomatik_secenek_ekle()


if __name__ == "__main__":
    app.run(debug=True)