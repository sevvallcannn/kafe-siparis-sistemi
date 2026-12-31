import os
from flask import Flask

import yonetici_islemleri
import musteri_islemleri
import siparis_barista_islemleri


app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(32)

UPLOAD_FOLDER = os.path.join(app.root_path, "static", "uploads")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# MODÜLLERİN ROTALARINI KAYDET
yonetici_islemleri.kayit_ekle(app)
musteri_islemleri.kayit_ekle(app)
siparis_barista_islemleri.kayit_ekle(app)


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )