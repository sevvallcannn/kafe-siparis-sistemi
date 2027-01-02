import os
import sqlite3

DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kafe_siparis.db")

def veritabani_baglantisi():
    baglanti = sqlite3.connect(DATABASE)
    baglanti.row_factory = sqlite3.Row
    baglanti.execute("PRAGMA foreign_keys = ON")
    return baglanti

# --------------------------------------------------
# AKTİF MASA KONTROLÜ
# --------------------------------------------------

def aktif_masa_mi(masa_no):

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
    # MASALAR TABLOSU
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS masalar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            masa_no INTEGER NOT NULL UNIQUE,
            aktif INTEGER NOT NULL DEFAULT 1
        )
    """)

    # İlk kurulumda 10 masa oluştur.
    cursor.executemany("""
        INSERT OR IGNORE INTO masalar (masa_no, aktif)
        VALUES (?, 1)
    """, [(i,) for i in range(1, 11)])
    baglanti.commit()
    baglanti.close()

ICECEK_KATEGORILERI = [
    "sıcak kahveler",
    "soğuk kahveler",
    "soğuk içecekler"
]

KAHVE_KATEGORILERI = [
    "sıcak kahveler",
    "soğuk kahveler"
]

def metni_duzenle(metin):
    return (metin or "").strip().casefold().replace("i\u0307", "i")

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
