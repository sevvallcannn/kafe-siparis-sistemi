from flask import Flask, render_template, request, redirect, url_for, jsonify, session
import sqlite3
import os
from werkzeug.utils import secure_filename
import uuid
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(32)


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

    # SİPARİŞLER TABLOSU
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS siparisler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            siparis_no TEXT NOT NULL UNIQUE,
            masa_no INTEGER NOT NULL,
            toplam_tutar REAL NOT NULL,
            durum TEXT NOT NULL DEFAULT 'Yeni',
            olusturma_tarihi TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # SİPARİŞ ÜRÜNLERİ TABLOSU
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS siparis_urunleri (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            siparis_id INTEGER NOT NULL,
            urun_id INTEGER,
            urun_adi TEXT NOT NULL,
            birim_fiyat REAL NOT NULL,
            adet INTEGER NOT NULL,
            ara_toplam REAL NOT NULL,
            FOREIGN KEY (siparis_id)
                REFERENCES siparisler(id)
                ON DELETE CASCADE
        )
    """)

    # SİPARİŞ ÜRÜN SEÇENEKLERİ TABLOSU
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS siparis_urun_secenekleri (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            siparis_urun_id INTEGER NOT NULL,
            grup_adi TEXT NOT NULL,
            secenek_adi TEXT NOT NULL,
            fiyat_farki REAL NOT NULL DEFAULT 0,
            FOREIGN KEY (siparis_urun_id)
                REFERENCES siparis_urunleri(id)
                ON DELETE CASCADE
        )
    """)

    # MÜŞTERİLER TABLOSU
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS musteriler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ad TEXT NOT NULL,
            soyad TEXT NOT NULL,
            telefon TEXT NOT NULL UNIQUE,
            sifre_hash TEXT NOT NULL,
            olusturma_tarihi TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # MÜŞTERİ ALERJEN TERCİHLERİ TABLOSU
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS musteri_alerjenleri (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            musteri_id INTEGER NOT NULL,
            alerjen_id INTEGER NOT NULL,
            FOREIGN KEY (musteri_id)
                REFERENCES musteriler(id)
                ON DELETE CASCADE,
            FOREIGN KEY (alerjen_id)
                REFERENCES alerjen_tanimlari(id),
            UNIQUE (musteri_id, alerjen_id)
        )
    """)

    # SİPARİŞLERE MÜŞTERİ BAĞLANTISI EKLE
    cursor.execute("PRAGMA table_info(siparisler)")

    siparis_sutunlari = [
        sutun["name"] for sutun in cursor.fetchall()
    ]

    if "musteri_id" not in siparis_sutunlari:
        cursor.execute("""
            ALTER TABLE siparisler
            ADD COLUMN musteri_id INTEGER
            REFERENCES musteriler(id)
        """)

    # ÜRÜN DEĞERLENDİRMELERİ TABLOSU
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS urun_degerlendirmeleri (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            siparis_urun_id INTEGER NOT NULL UNIQUE,
            urun_id INTEGER NOT NULL,
            musteri_id INTEGER NOT NULL,
            puan INTEGER NOT NULL CHECK (puan BETWEEN 1 AND 5),
            yorum TEXT,
            olusturma_tarihi TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (siparis_urun_id)
                REFERENCES siparis_urunleri(id),
            FOREIGN KEY (urun_id)
                REFERENCES urunler(id),
            FOREIGN KEY (musteri_id)
                REFERENCES musteriler(id)
        )
    """)

    baglanti.commit()
    baglanti.close()


# ==================================================
# KATEGORİYE GÖRE OTOMATİK ÜRÜN SEÇENEKLERİ
# ==================================================

ICECEK_KATEGORILERI = [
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


def grup_olustur(
    cursor,
    urun_id,
    grup_adi,
    secim_tipi,
    zorunlu,
    secenekler
):
    """
    Üründe aynı isimli grup varsa tekrar oluşturmaz.
    Eksik seçenekleri tamamlar.
    """

    cursor.execute("""
        SELECT id, ad
        FROM secenek_gruplari
        WHERE urun_id = ?
    """, (urun_id,))

    mevcut_gruplar = cursor.fetchall()

    grup_id = None

    for grup in mevcut_gruplar:
        if metni_duzenle(grup["ad"]) == metni_duzenle(grup_adi):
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

    if kategori not in ICECEK_KATEGORILERI:
        return

    grup_olustur(
        cursor,
        urun_id,
        "Boyut",
        "tek",
        1,
        ["Küçük Boy", "Orta Boy", "Büyük Boy"]
    )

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

@app.route("/secenek-grubu-sil/<int:grup_id>")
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

@app.route("/secenek-sil/<int:secenek_id>")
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


# ==================================================
# SİPARİŞ OLUŞTUR
# ==================================================

@app.route("/api/siparis/onayla", methods=["POST"])
def siparis_onayla():

    musteri_id = session.get("musteri_id")

    if not musteri_id:
        return jsonify({
            "basarili": False,
            "mesaj": "Sipariş vermek için giriş yapmalısınız."
        }), 401

    masa_no = session.get("masa_no")

    if masa_no is None or masa_no < 1 or masa_no > 10:
        return jsonify({
            "basarili": False,
            "mesaj": "Masa bilgisi bulunamadı. QR kodu tekrar okutun."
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

        musteri_alerjenleri = {
            metni_duzenle(satir["ad"])
            for satir in cursor.fetchall()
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
# QR KOD İLE MASA SEÇİMİ
# ==================================================

@app.route("/masa/<int:masa_no>")
def masa_sec(masa_no):

    if masa_no < 1 or masa_no > 10:
        return "Geçersiz masa numarası!", 404

    session["masa_no"] = masa_no

    if session.get("musteri_id"):
        return redirect(url_for("musteri_menu"))

    return redirect(url_for("musteri_giris"))


# ==================================================
# MÜŞTERİ KAYIT SİSTEMİ
# ==================================================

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

    if masa_no is None or masa_no < 1 or masa_no > 10:
        return "Lütfen masanızdaki QR kodu okutarak menüye giriş yapın.", 403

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

        urunler = []

        for satir in cursor.fetchall():

            foto = satir["foto"]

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
                "degerlendirme_sayisi": satir["degerlendirme_sayisi"]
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

        # ÜRÜNÜN BU MÜŞTERİNİN SİPARİŞİNDE OLDUĞUNU KONTROL ET
        cursor.execute("""
            SELECT
                siparis_urunleri.id,
                siparis_urunleri.urun_id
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


# --------------------------------------------------
# UYGULAMAYI BAŞLAT
# --------------------------------------------------

veritabani_olustur()

mevcut_urunlere_otomatik_secenek_ekle()

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )