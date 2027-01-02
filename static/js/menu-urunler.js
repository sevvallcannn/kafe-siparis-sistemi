// ==========================================
// 8. KATEGORİLERİ GÖSTER
// ==========================================

function kategorileriGoster() {

    if (!kategoriButonAlani) {
        return;
    }

    kategoriButonAlani.innerHTML = "";

    kategoriler.forEach(function (kategori) {

        const yeniButon = document.createElement("button");

        yeniButon.type = "button";
        yeniButon.className = "kategori-kart";
        yeniButon.dataset.kategori = kategori.ad;

        const kategoriUrunu = urunler.find(function (urun) {

            return urun.kategori_adi === kategori.ad && urun.foto_url;

        });

        if (kategoriUrunu) {

            const foto = document.createElement("img");

            foto.src = kategoriUrunu.foto_url;
            foto.alt = kategori.ad;
            foto.loading = "lazy";

            yeniButon.appendChild(foto);

        }

        const katman = document.createElement("span");

        katman.className = "kategori-katman";

        yeniButon.appendChild(katman);

        const yazi = document.createElement("span");

        yazi.className = "kategori-yazi";
        yazi.textContent = kategori.ad;

        yeniButon.appendChild(yazi);

        kategoriButonAlani.appendChild(yeniButon);

    });

}


// ==========================================
// 9. MENÜYÜ KEŞFET
// ==========================================

// ==========================================
// 9. MENÜYÜ KEŞFET
// ==========================================

if (menuKesfet) {

    menuKesfet.addEventListener("click", async function () {

        // GÜNCEL MENÜ VERİLERİNİ YENİDEN YÜKLE
        await menuVerileriniYukle();

        // EKRANI AÇ
        karsilamaEkrani.classList.add("gizli");
        kategoriEkrani.classList.remove("gizli");

        window.scrollTo(0, 0);

    });

}


// ==========================================
// 10. KATEGORİ SEÇİMİ
// ==========================================

if (kategoriButonAlani) {

    kategoriButonAlani.addEventListener("click", function (event) {

        const buton = event.target.closest(".kategori-kart");

        if (!buton || buton.hidden) {
            return;
        }

        const kategoriAdi = buton.dataset.kategori;

        seciliKategori.textContent = kategoriAdi;

        urunleriGoster(kategoriAdi);

        kategoriEkrani.classList.add("gizli");
        urunEkrani.classList.remove("gizli");

        window.scrollTo(0, 0);

    });


    kategoriButonAlani.addEventListener("keydown", function (event) {

        if (event.key !== "Enter" && event.key !== " ") {
            return;
        }

        const buton = event.target.closest(".kategori-kart");

        if (buton && !buton.hidden) {

            event.preventDefault();
            buton.click();

        }

    });

}


// ==========================================
// 11. ÜRÜNLERİ GÖSTER
// ==========================================

function urunleriGoster(kategoriAdi) {

    const liste = urunler.filter(function (urun) {
        return urun.kategori_adi === kategoriAdi;
    });

    urunAlani.innerHTML = "";

    if (liste.length === 0) {

        urunAlani.innerHTML = `
            <div class="sepet-bos-alan">
                <h3>Bu kategoride henüz ürün bulunmuyor.</h3>
                <p>Diğer kategorilerimizi keşfedebilirsiniz.</p>
            </div>
        `;

        return;
    }


    liste.forEach(function (urun) {

        const kart = document.createElement("div");

        kart.className = "urun-kart";


        const fotoAlani = urun.foto_url
            ? `<img src="${guvenliMetin(urun.foto_url)}"
                    alt="${guvenliMetin(urun.ad)}">`
            : `<div class="urun-foto-yok">Fotoğraf bulunmuyor</div>`;


        // ==========================================
// ALERJEN KONTROLÜ
// ==========================================

// Alerjen bulunmamaktadır ifadesi gerçek alerjen değildir.
const alerjenYokEtiketi =
    "alerjen bulunmamaktadır";

const urunAlerjenMetni =
    String(urun.alerjenler || "").trim();


// ÜRÜNÜN GERÇEK ALERJENLERİ

const urunAlerjenleri = urunAlerjenMetni
    ? urunAlerjenMetni
        .split(",")
        .map(function (alerjen) {
            return alerjen.trim().toLocaleLowerCase("tr-TR");
        })
        .filter(function (alerjen) {
            return alerjen &&
                   alerjen !== alerjenYokEtiketi;
        })
    : [];


// MÜŞTERİNİN GERÇEK ALERJEN TERCİHLERİ

const secilenAlerjenler = musteriAlerjenleri
    .map(function (alerjen) {
        return alerjen.trim().toLocaleLowerCase("tr-TR");
    })
    .filter(function (alerjen) {
        return alerjen &&
               alerjen !== alerjenYokEtiketi;
    });


// EŞLEŞEN GERÇEK ALERJENLER

const eslesenAlerjenler = urunAlerjenleri.filter(
    function (alerjen) {
        return secilenAlerjenler.includes(alerjen);
    }
);


// ALERJEN BİLGİSİ KONTROLÜ

const alerjenBilgisiEksik = !urunAlerjenMetni;

const tercihlerYuklenemedi =
    !alerjenTercihleriYuklendi;

let alerjenBilgisi = "";
let butonDurumu = "";
let butonMetni = "Seçenekleri Gör";


// ALERJEN KONTROLÜ SONUCU

if (tercihlerYuklenemedi) {

    alerjenBilgisi = `
        <p class="alerjen-uyari">
            Alerjen tercihleriniz yüklenemedi.
            Lütfen sayfayı yenileyin.
        </p>
    `;

    butonDurumu = "disabled";
    butonMetni = "Şu anda eklenemiyor";

} else if (alerjenBilgisiEksik) {

    alerjenBilgisi = `
        <p class="alerjen-uyari">
            Alerjen bilgisi belirtilmemiş.
            Personelden bilgi alınız.
        </p>
    `;

    butonDurumu = "disabled";
    butonMetni = "Bilgi bekleniyor";

} else if (eslesenAlerjenler.length > 0) {

    alerjenBilgisi = `
        <p class="alerjen-uyari">
            ⚠️ Seçtiğiniz alerjenleri içeriyor.
        </p>
    `;

    butonDurumu = "disabled";
    butonMetni = "Alerjen nedeniyle eklenemiyor";

} else if (urunAlerjenleri.length === 0) {

    alerjenBilgisi = `
        <p class="alerjen-normal">
            ✓ Alerjen bulunmamaktadır.
        </p>
    `;

} else {

    alerjenBilgisi = `
        <p class="alerjen-normal">
            Alerjenler:
            ${guvenliMetin(urun.alerjenler)}
        </p>
    `;

}
        const ortalamaPuan = Number(urun.ortalama_puan || 0);
        const degerlendirmeSayisi = Number(
            urun.degerlendirme_sayisi || 0
        );

        let puanBilgisi = "";

        if (degerlendirmeSayisi > 0) {

            puanBilgisi = `
                <div class="urun-puan-bilgisi">
                    ⭐
                    <span class="puan-sayi">
                        ${ortalamaPuan.toFixed(1)} / 5
                    </span>

                    <span class="degerlendirme-sayisi">
                        (${degerlendirmeSayisi} değerlendirme)
                    </span>
                </div>
            `;

        } else {

            puanBilgisi = `
                <div class="urun-puan-bilgisi">
                    ⭐
                    <span class="degerlendirme-sayisi">
                        Henüz değerlendirme yok
                    </span>
                </div>
            `;

        }


        const yorumButonu = degerlendirmeSayisi > 0
            ? `
                <button
                    class="urun-yorumlari-gor"
                    type="button">
                    Yorumları Gör
                </button>
            `
            : "";


        kart.innerHTML = `

            ${fotoAlani}

            <div class="urun-bilgi">

                <h3>${guvenliMetin(urun.ad)}</h3>

                ${alerjenBilgisi}

                <span>${fiyatYaz(urun.fiyat)}</span>

                ${puanBilgisi}

                ${yorumButonu}

                <button
                    class="sepete-ekle"
                    type="button"
                    ${butonDurumu}>
                    ${butonMetni}
                </button>

            </div>

        `;


        const ekleButonu = kart.querySelector(".sepete-ekle");

        if (!ekleButonu.disabled) {

            ekleButonu.addEventListener("click", function () {

                urunSecenekleriniAc(urun);

            });

        }


        const yorumGorButonu = kart.querySelector(".urun-yorumlari-gor");

        if (yorumGorButonu) {

            yorumGorButonu.addEventListener("click", function () {

                urunYorumlariniGoster(urun.id, urun.ad);

            });

        }


        urunAlani.appendChild(kart);

    });

}


// ==========================================
// 12. ÜRÜN SEÇENEKLERİNİ AÇ
// ==========================================

function urunSecenekleriniAc(urun) {

    if (onayliSiparis) {

        alert(
            "Onaylanmış siparişiniz tamamlandı. " +
            "Yeni sipariş için sayfayı yenileyin."
        );

        return;

    }


    secilenUrun = urun;

    secenekUrunAdi.textContent = urun.ad;

    secenekUrunFiyati.textContent =
        "Ürün fiyatı: " + fiyatYaz(urun.fiyat);


    urunSecenekIcerik.innerHTML = "";
    const gruplar = urun.gruplar || [];

    secilenUrun.gruplar = gruplar;

    if (gruplar.length === 0) {

        urunSecenekIcerik.innerHTML = `
            <p>Bu ürün için ek seçenek bulunmuyor.</p>
        `;

    } else {

        gruplar.forEach(function (grup) {

            const grupAlani = document.createElement("div");

            grupAlani.className = "secenek-grup";


            const zorunluMu = Number(grup.zorunlu) === 1;

            const cokluMu = grup.secim_tipi === "coklu";


            grupAlani.innerHTML = `

                <div class="secenek-grup-baslik">

                    <h3>${guvenliMetin(grup.ad)}</h3>

                    <span>
                        ${zorunluMu ? "Zorunlu seçim" : "İsteğe bağlı"}
                    </span>

                </div>

                <div class="secenekler-listesi">

                    ${(grup.secenekler || []).map(function (secenek) {

                        const ekUcret = Number(secenek.fiyat_farki || 0);

                        return `

                            <label class="secenek-satiri">

                                <input
                                    type="${cokluMu ? "checkbox" : "radio"}"
                                    name="secenek-grup-${Number(grup.id)}"
                                    value="${Number(secenek.id)}"
                                    data-grup-id="${Number(grup.id)}"
                                    data-grup-adi="${guvenliMetin(grup.ad)}"
                                    data-secenek-adi="${guvenliMetin(secenek.ad)}"
                                    data-fiyat="${ekUcret}"
                                >

                                <span class="secenek-adi">
                                    ${guvenliMetin(secenek.ad)}
                                </span>

                                <span class="secenek-fiyat">
                                    ${
                                        ekUcret > 0
                                            ? "+" + fiyatYaz(ekUcret)
                                            : "Dahil"
                                    }
                                </span>

                            </label>

                        `;

                    }).join("")}

                </div>

            `;


            urunSecenekIcerik.appendChild(grupAlani);

        });

    }


    secenekToplaminiHesapla();

    urunSecenekPenceresi.classList.remove("gizli");

    document.body.style.overflow = "hidden";

}