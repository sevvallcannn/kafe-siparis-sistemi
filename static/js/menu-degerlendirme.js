// =========================================
// 29. ÜRÜN DEĞERLENDİRME PENCERESİ
// =========================================

if (urunleriDegerlendir) {

    urunleriDegerlendir.addEventListener("click", function () {

        if (!onayliSiparis || !sepet.length) {
            alert("Değerlendirebileceğiniz bir sipariş bulunamadı.");
            return;
        }

        degerlendirmeFormlariniOlustur();

        degerlendirmePenceresi.classList.remove("gizli");

        document.body.style.overflow = "hidden";

    });

}


// =========================================
// 30. DEĞERLENDİRME FORMLARINI OLUŞTUR
// =========================================

function degerlendirmeFormlariniOlustur() {

    degerlendirmeUrunleri.innerHTML = "";

    sepet.forEach(function (urun) {

        const urunId = Number(urun.siparis_urun_id);

        const kart = document.createElement("div");

        kart.className = "degerlendirme-urun-kart";

        if (degerlendirilenUrunler.has(urunId)) {

            kart.innerHTML = `
                <h3>${guvenliMetin(urun.ad)}</h3>

                <div class="degerlendirme-tamamlandi">
                    ✓ Bu ürünü zaten değerlendirdiniz.
                </div>
            `;

        } else {

            kart.innerHTML = `

                <h3>${guvenliMetin(urun.ad)}</h3>

                <p>Bu ürüne kaç yıldız verirsiniz?</p>

                <div class="yildiz-secimi"
                     data-id="${urunId}">

                    ${[1, 2, 3, 4, 5].map(function (puan) {

                        return `
                            <button
                                type="button"
                                class="yildiz-buton"
                                data-puan="${puan}">
                                ★
                            </button>
                        `;

                    }).join("")}

                </div>

                <textarea
                    class="degerlendirme-yorum"
                    placeholder="Ürün hakkındaki düşüncelerinizi yazabilirsiniz..."
                    maxlength="1000"></textarea>

                <button
                    type="button"
                    class="degerlendirme-gonder"
                    data-id="${urunId}">
                    Değerlendirmeyi Gönder
                </button>

            `;

        }

        degerlendirmeUrunleri.appendChild(kart);

    });

}


// =========================================
// 31. YILDIZ SEÇİMİ
// =========================================

degerlendirmeUrunleri.addEventListener("click", function (event) {

    const yildizButonu = event.target.closest(".yildiz-buton");

    if (!yildizButonu) {
        return;
    }

    const yildizAlani = yildizButonu.closest(".yildiz-secimi");

    const urunId = Number(yildizAlani.dataset.id);

    const puan = Number(yildizButonu.dataset.puan);

    secilenPuanlar[urunId] = puan;

    const yildizlar = yildizAlani.querySelectorAll(".yildiz-buton");

    yildizlar.forEach(function (buton) {

        const butonPuani = Number(buton.dataset.puan);

        buton.classList.toggle("aktif", butonPuani <= puan);

    });

});


// =========================================
// 32. DEĞERLENDİRMEYİ GÖNDER
// =========================================

degerlendirmeUrunleri.addEventListener("click", async function (event) {

    const gonderButonu = event.target.closest(".degerlendirme-gonder");

    if (!gonderButonu) {
        return;
    }

    const urunId = Number(gonderButonu.dataset.id);

    const puan = secilenPuanlar[urunId];

    if (!puan) {

        alert("Lütfen yıldız puanı seçin.");

        return;

    }

    const kart = gonderButonu.closest(".degerlendirme-urun-kart");

    const yorumAlani = kart.querySelector(".degerlendirme-yorum");

    const yorum = yorumAlani.value.trim();

    gonderButonu.disabled = true;

    gonderButonu.textContent = "Gönderiliyor...";

    try {

        const cevap = await fetch("/api/degerlendirme/ekle", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({

                siparis_urun_id: urunId,

                puan: puan,

                yorum: yorum

            })

        });

        const veri = await cevap.json();

        if (!cevap.ok || !veri.basarili) {

            throw new Error(veri.mesaj || "Değerlendirme gönderilemedi.");

        }

        degerlendirilenUrunler.add(urunId);

        delete secilenPuanlar[urunId];

        alert("Değerlendirmeniz başarıyla kaydedildi. Teşekkür ederiz!");

        degerlendirmeFormlariniOlustur();

        if (typeof menuVerileriniYukle === "function") {
            await menuVerileriniYukle();
        }

    } catch (hata) {

        alert(hata.message);

        gonderButonu.disabled = false;

        gonderButonu.textContent = "Değerlendirmeyi Gönder";

    }

});


// =========================================
// 33. DEĞERLENDİRME PENCERESİNİ KAPAT
// =========================================

degerlendirmeKapat.addEventListener("click", function () {

    degerlendirmePenceresi.classList.add("gizli");

    document.body.style.overflow = "";

});


// =========================================
// 34. ÜRÜN YORUMLARINI GÖRÜNTÜLE
// =========================================

async function urunYorumlariniGoster(urunId, urunAdi) {

    yorumlarUrunAdi.textContent = urunAdi;

    yorumlarOrtalama.textContent = "Yorumlar yükleniyor...";

    yorumlarIcerik.innerHTML = "";

    yorumlarPenceresi.classList.remove("gizli");

    document.body.style.overflow = "hidden";

    try {

        const cevap = await fetch(
            `/api/urun/${urunId}/degerlendirmeler`
        );

        const veri = await cevap.json();

        if (!cevap.ok || !veri.basarili) {

            throw new Error(
                veri.mesaj || "Yorumlar yüklenemedi."
            );

        }

        const yorumlar = veri.degerlendirmeler || [];

        const ortalama = Number(veri.ortalama_puan || 0);

        const sayi = Number(veri.degerlendirme_sayisi || 0);

        yorumlarOrtalama.textContent =
            `⭐ ${ortalama.toFixed(1)} / 5 (${sayi} değerlendirme)`;


        if (yorumlar.length === 0) {

            yorumlarIcerik.innerHTML = `
                <div class="yorumlar-bos">
                    Bu ürün için henüz yorum yapılmamış.
                </div>
            `;

            return;

        }


        yorumlar.forEach(function (yorum) {

            const kart = document.createElement("div");

            kart.className = "yorum-kart";

            const baslik = document.createElement("div");

            baslik.className = "yorum-kart-baslik";

            const musteriAdi = document.createElement("strong");

            musteriAdi.textContent = yorum.musteri_adi || "Müşteri";

            const puan = document.createElement("span");

            puan.className = "yorum-puan";

            puan.textContent =
                "★".repeat(Number(yorum.puan)) +
                "☆".repeat(5 - Number(yorum.puan));

            baslik.appendChild(musteriAdi);

            baslik.appendChild(puan);

            kart.appendChild(baslik);


            if (yorum.yorum) {

                const yorumMetni = document.createElement("p");

                yorumMetni.className = "yorum-metni";

                yorumMetni.textContent = yorum.yorum;

                kart.appendChild(yorumMetni);

            }


            const tarih = document.createElement("span");

            tarih.className = "yorum-tarih";

            tarih.textContent = yorum.tarih || "";

            kart.appendChild(tarih);

            yorumlarIcerik.appendChild(kart);

        });

    } catch (hata) {

        yorumlarOrtalama.textContent = "Yorumlar yüklenemedi.";

        yorumlarIcerik.textContent = hata.message;

    }

}


// =========================================
// 35. YORUMLAR PENCERESİNİ KAPAT
// =========================================

yorumlarKapat.addEventListener("click", function () {

    yorumlarPenceresi.classList.add("gizli");

    document.body.style.overflow = "";

});