from flask import Flask, render_template, request, redirect, url_for
import mysql.connector
import os
from werkzeug.utils import secure_filename
import uuid

app = Flask(__name__)
UPLOAD_FOLDER = os.path.join(app.root_path, "static", "uploads")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

IZINLI_UZANTILAR = {"png", "jpg", "jpeg", "webp"}

def izinli_fotograf(dosya_adi):
    return (
        "." in dosya_adi
        and dosya_adi.rsplit(".", 1)[1].lower() in IZINLI_UZANTILAR
    )

def veritabani_baglantisi():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="35093509",
        database="kafe_siparis"
    )

@app.route("/")
def ana_sayfa():
    baglanti = veritabani_baglantisi()
    cursor = baglanti.cursor(dictionary=True)

    cursor.execute("SELECT * FROM kategoriler")
    kategoriler = cursor.fetchall()

    cursor.execute("""
    SELECT urunler.*, kategoriler.ad AS kategori_adi
    FROM urunler
    LEFT JOIN kategoriler ON urunler.kategori_id = kategoriler.id
""")
    urunler = cursor.fetchall()

    cursor.close()
    baglanti.close()

    return render_template("admin.html", kategoriler=kategoriler, urunler=urunler)

@app.route("/kategori-ekle", methods=["POST"])
def kategori_ekle():
    ad = request.form["ad"]

    baglanti = veritabani_baglantisi()
    cursor = baglanti.cursor()

    cursor.execute("INSERT INTO kategoriler (ad) VALUES (%s)", (ad,))
    baglanti.commit()

    cursor.close()
    baglanti.close()

    return redirect(url_for("ana_sayfa"))

@app.route("/urun-ekle", methods=["POST"])
def urun_ekle():
    ad = request.form["ad"]
    fiyat = request.form["fiyat"]
    kategori_id = request.form["kategori_id"]
    alerjenler = request.form["alerjenler"]

    foto = request.files.get("foto")
    foto_adi = None

    if foto and foto.filename:
        if not izinli_fotograf(foto.filename):
            return "Geçersiz fotoğraf formatı!", 400

        uzanti = foto.filename.rsplit(".", 1)[1].lower()
        foto_adi = secure_filename(uuid.uuid4().hex + "." + uzanti)

        foto.save(os.path.join(app.config["UPLOAD_FOLDER"], foto_adi))

    baglanti = veritabani_baglantisi()
    cursor = baglanti.cursor()

    cursor.execute(
        """INSERT INTO urunler
        (ad, fiyat, kategori_id, alerjenler, foto)
        VALUES (%s, %s, %s, %s, %s)""",
        (ad, fiyat, kategori_id, alerjenler, foto_adi)
    )

    baglanti.commit()
    cursor.close()
    baglanti.close()

    return redirect(url_for("ana_sayfa"))

@app.route("/urun-sil/<int:id>")
def urun_sil(id):
    baglanti = veritabani_baglantisi()
    cursor = baglanti.cursor()

    cursor.execute("DELETE FROM urunler WHERE id = %s", (id,))
    baglanti.commit()

    cursor.close()
    baglanti.close()

    return redirect(url_for("ana_sayfa"))
@app.route("/kategori-sil/<int:id>")
def kategori_sil(id):
    baglanti = veritabani_baglantisi()
    cursor = baglanti.cursor()

    cursor.execute(
        "SELECT COUNT(*) FROM urunler WHERE kategori_id = %s",
        (id,)
    )
    urun_sayisi = cursor.fetchone()[0]

    if urun_sayisi > 0:
        cursor.close()
        baglanti.close()
        return """
        <script>
        alert('Bu kategoride ürünler var. Önce ürünleri başka kategoriye taşımalısın!');
        window.location.href = '/';
        </script>
        """

    cursor.execute("DELETE FROM kategoriler WHERE id = %s", (id,))
    baglanti.commit()

    cursor.close()
    baglanti.close()

    return redirect(url_for("ana_sayfa"))
@app.route("/urun-duzenle/<int:id>")
def urun_duzenle(id):
    baglanti = veritabani_baglantisi()
    cursor = baglanti.cursor(dictionary=True)

    cursor.execute("SELECT * FROM urunler WHERE id = %s", (id,))
    urun = cursor.fetchone()

    cursor.execute("SELECT * FROM kategoriler")
    kategoriler = cursor.fetchall()

    cursor.close()
    baglanti.close()

    if urun is None:
        return "Ürün bulunamadı!", 404

    return render_template(
        "urun_duzenle.html",
        urun=urun,
        kategoriler=kategoriler
    )


@app.route("/urun-guncelle/<int:id>", methods=["POST"])
def urun_guncelle(id):
    ad = request.form["ad"]
    fiyat = request.form["fiyat"]
    kategori_id = request.form["kategori_id"]
    alerjenler = request.form["alerjenler"]

    foto = request.files.get("foto")
    foto_sil = request.form.get("foto_sil") == "1"

    baglanti = veritabani_baglantisi()
    cursor = baglanti.cursor()

    # Ürünün mevcut fotoğrafını bul
    cursor.execute("SELECT foto FROM urunler WHERE id = %s", (id,))
    sonuc = cursor.fetchone()

    if sonuc is None:
        cursor.close()
        baglanti.close()
        return "Ürün bulunamadı!", 404

    eski_foto = sonuc[0]
    foto_adi = eski_foto

    # Fotoğraf silme işlemi
    if foto_sil:
        foto_adi = None

    # Yeni fotoğraf yükleme işlemi
    if foto and foto.filename:
        if not izinli_fotograf(foto.filename):
            cursor.close()
            baglanti.close()
            return "Geçersiz fotoğraf formatı!", 400

        uzanti = foto.filename.rsplit(".", 1)[1].lower()
        foto_adi = secure_filename(uuid.uuid4().hex + "." + uzanti)

        foto.save(os.path.join(app.config["UPLOAD_FOLDER"], foto_adi))

    # Ürün bilgilerini güncelle
    cursor.execute("""
        UPDATE urunler
        SET ad = %s,
            fiyat = %s,
            kategori_id = %s,
            alerjenler = %s,
            foto = %s
        WHERE id = %s
    """, (ad, fiyat, kategori_id, alerjenler, foto_adi, id))

    baglanti.commit()

    cursor.close()
    baglanti.close()

    # Eski fotoğrafı artık kullanılmıyorsa klasörden sil
    if eski_foto and eski_foto != foto_adi:
        eski_yol = os.path.join(
            app.config["UPLOAD_FOLDER"],
            os.path.basename(eski_foto)
        )

        if os.path.exists(eski_yol):
            os.remove(eski_yol)

    return redirect(url_for("ana_sayfa"))
@app.route("/menu")
def musteri_menu():
    return render_template("menu.html")


if __name__ == "__main__":
    app.run(debug=True)
