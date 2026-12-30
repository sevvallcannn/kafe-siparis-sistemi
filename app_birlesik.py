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
# MASA KONTROLÜ
# --------------------------------------------------

def aktif_masa_mi(masa_no):
    """
    Verilen masa numarasının veritabanında aktif olup
    olmadığını kontrol eder.
    """

    baglanti = veritabani_baglantisi()

    try:
        cursor = baglanti.cursor()

        cursor.execute("""
            SELECT id
            FROM masalar
            WHERE masa_no = ?
            AND aktif = 1
        """, (masa_no,))

        return cursor.fetchone() is not None

    finally:
        baglanti.close()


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

    # ==========================================
    # MASALAR TABLOSU
    # ==========================================

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS masalar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            masa_no INTEGER NOT NULL UNIQUE,
            aktif INTEGER NOT NULL DEFAULT 1
        )
    """)

    # İlk kurulumda 10 masa oluştur.
    # Daha önce eklenmiş masalara dokunulmaz.

    cursor.execute("SELECT COUNT(*) FROM masalar")
    masa_sayisi = cursor.fetchone()[0]

    if masa_sayisi == 0:

        for masa_no in range(1, 11):

            cursor.execute("""
                INSERT INTO masalar (masa_no, aktif)
                VALUES (?, 1)
            """, (masa_no,))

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

    try:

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

    finally:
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

        foto_adi = secure_filename(
            uuid.uuid4().hex + "." + uzanti
        )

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

    if sonuc is None:

        baglanti.close()
        return "Ürün bulunamadı!", 404

    foto_adi = mevcut_urun["foto"]

    foto = request.files.get("foto")

    if foto and foto.filename:

        if not izinli_fotograf(foto.filename):

            baglanti.close()
            return "Geçersiz fotoğraf formatı!", 400

        uzanti = foto.filename.rsplit(".", 1)[1].lower()

        foto_adi = secure_filename(
            uuid.uuid4().hex + "." + uzanti
        )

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

    gruplar = cursor.fetchall()

    secenekler = {}

    for grup in gruplar:

    for grup in grup_kayitlari:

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

@app.route("/secenek-grubu-ekle/<int:urun_id>", methods=["POST"])
def secenek_grubu_ekle(urun_id):

    ad = request.form.get("ad", "").strip()
    secim_tipi = request.form.get("secim_tipi", "tek")
    zorunlu = 1 if request.form.get("zorunlu") else 0

    if not urun_id or not ad:
        return "Grup adı ve ürün zorunludur!", 400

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

    return redirect(
        url_for("urun_secenekleri", urun_id=urun_id)
    )


# --------------------------------------------------
# SEÇENEK GRUBU GÜNCELLE
# --------------------------------------------------

@app.route("/secenek-grubu-guncelle/<int:grup_id>", methods=["POST"])
def secenek_grubu_guncelle(grup_id):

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

    if grup is None:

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

    if grup is None:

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

@app.route("/secenek-ekle/<int:grup_id>", methods=["POST"])
def secenek_ekle(grup_id):

    ad = request.form.get("ad", "").strip()
    fiyat_farki = request.form.get("fiyat_farki", "0").strip()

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

@app.route("/secenek-guncelle/<int:secenek_id>", methods=["POST"])
def secenek_guncelle(secenek_id):

    ad = request.form.get("ad", "").strip()
    fiyat_farki = request.form.get("fiyat_farki", "0").strip()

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

    if sonuc is None:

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

    if sonuc is None:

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
def urun_secenekleri_api(urun_id):

    baglanti = veritabani_baglantisi()
    cursor = baglanti.cursor()

    try:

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

    veri = request.get_json(silent=True)

    if not veri:

        return jsonify({
            "basarili": False,
            "mesaj": "Sipariş bilgileri alınamadı."
        }), 400

    masa_no = session.get("masa_no")

    try:

        if isinstance(masa_no, bool):
            raise ValueError

        masa_no = int(masa_no)

        if not aktif_masa_mi(masa_no):
            raise ValueError

    except (ValueError, TypeError):

        return jsonify({
            "basarili": False,
            "mesaj": "Masa bilgisi bulunamadı. QR kodu tekrar okutun."
        }), 400

    if not isinstance(urunler, list) or not urunler:

        return jsonify({
            "basarili": False,
            "mesaj": "Sepetiniz boş."
        }), 400

    # SEPET BİLGİLERİNİ KONTROL ET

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

            if len(secenekler) > 30:
                raise ValueError

            secenek_idleri = []

            for secenek_id in secenekler:

                if isinstance(secenek_id, bool):
                    raise ValueError

                secenek_id = int(secenek_id)

                if secenek_id <= 0:
                    raise ValueError

                secenek_idleri.append(secenek_id)

            if len(secenek_idleri) != len(set(secenek_idleri)):
                raise ValueError

            urun["id"] = urun_id
            urun["adet"] = adet
            urun["secenekler"] = secenek_idleri

    except (ValueError, TypeError, AttributeError):

        return jsonify({
            "basarili": False,
            "mesaj": "Ürün veya seçenek bilgisi geçersiz."
        }), 400

    baglanti = veritabani_baglantisi()

    try:

        cursor = baglanti.cursor()

        # MÜŞTERİNİN ALERJEN TERCİHLERİ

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

        # HER SEPET SATIRINI AYRI AYRI İŞLE

        for sepet_urunu in urunler:

            urun_id = sepet_urunu["id"]
            adet = sepet_urunu["adet"]
            secenek_idleri = sepet_urunu["secenekler"]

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

            if musteri_alerjenleri.intersection(urun_alerjenleri):

                return jsonify({
                    "basarili": False,
                    "mesaj": (
                        f"{urun['ad']} ürününü seçtiğiniz "
                        "alerjenlerden biri içeriyor."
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

            # FİYATLARI HESAPLA

            birim_fiyat = float(urun["fiyat"])

            for secenek in secilen_secenekler:

                birim_fiyat += float(secenek["fiyat_farki"])

            birim_fiyat = round(birim_fiyat, 2)

            ara_toplam = round(birim_fiyat * adet, 2)

            toplam_tutar += ara_toplam

            siparis_urunleri.append({
                "id": urun["id"],
                "ad": urun["ad"],
                "birim_fiyat": gercek_birim_fiyat,
                "adet": adet,
                "ara_toplam": ara_toplam,
                "secenekler": [
                    {
                        "id": s["id"],
                        "ad": s["ad"],
                        "grup_adi": s["grup_adi"],
                        "fiyat_farki": float(s["fiyat_farki"])
                    }
                    for s in secilen_secenekler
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

            # SİPARİŞ ÜRÜNLERİNİ VE SEÇENEKLERİNİ KAYDET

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

    except sqlite3.Error as hata:

        baglanti.rollback()

        print("SİPARİŞ VERİTABANI HATASI:", hata)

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

    if not aktif_masa_mi(masa_no):
        return "Geçersiz veya aktif olmayan masa numarası!", 404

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

    if masa_no is None or not aktif_masa_mi(masa_no):

        return (
            "Lütfen masanızdaki QR kodu okutarak menüye giriş yapın.",
            403
        )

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
# BARISTA PANELİ
# ==================================================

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