// ==========================================
// 1. EKRANLARI SEÇ
// ==========================================

const karsilamaEkrani = document.getElementById("karsilamaEkrani");
const kategoriEkrani = document.getElementById("kategoriEkrani");
const urunEkrani = document.getElementById("urunEkrani");
const sepetEkrani = document.getElementById("sepetEkrani");


// ==========================================
// 2. BUTONLARI VE ALANLARI SEÇ
// ==========================================

const menuKesfet = document.getElementById("menuKesfet");
const geriDon = document.getElementById("geriDon");

const seciliKategori = document.getElementById("seciliKategori");
const urunAlani = document.getElementById("urunAlani");

const sepetAc = document.getElementById("sepetAc");
const sepetGeriDon = document.getElementById("sepetGeriDon");

const sepetAdet = document.getElementById("sepetAdet");
const sepetListe = document.getElementById("sepetListe");
const sepetToplam = document.getElementById("sepetToplam");

const siparisiOnayla = document.getElementById("siparisiOnayla");

const fisOlustur = document.getElementById("fisOlustur");
const fisPenceresi = document.getElementById("fisPenceresi");
const fisKapat = document.getElementById("fisKapat");
const fisIcerik = document.getElementById("fisIcerik");
const fisYazdir = document.getElementById("fisYazdir");
// ÜRÜN DEĞERLENDİRME ELEMENTLERİ

const urunleriDegerlendir = document.getElementById("urunleriDegerlendir");

const degerlendirmePenceresi = document.getElementById("degerlendirmePenceresi");
const degerlendirmeKapat = document.getElementById("degerlendirmeKapat");
const degerlendirmeUrunleri = document.getElementById("degerlendirmeUrunleri");

const yorumlarPenceresi = document.getElementById("yorumlarPenceresi");
const yorumlarKapat = document.getElementById("yorumlarKapat");
const yorumlarUrunAdi = document.getElementById("yorumlarUrunAdi");
const yorumlarOrtalama = document.getElementById("yorumlarOrtalama");
const yorumlarIcerik = document.getElementById("yorumlarIcerik");


// ÜRÜN SEÇENEK PENCERESİ

const urunSecenekPenceresi =
    document.getElementById("urunSecenekPenceresi");

const secenekKapat =
    document.getElementById("secenekKapat");

const secenekUrunAdi =
    document.getElementById("secenekUrunAdi");

const secenekUrunFiyati =
    document.getElementById("secenekUrunFiyati");

const urunSecenekIcerik =
    document.getElementById("urunSecenekIcerik");

const secenekToplamFiyat =
    document.getElementById("secenekToplamFiyat");

const secenekSepeteEkle =
    document.getElementById("secenekSepeteEkle");


const ilkKategoriButonu = document.querySelector(".kategori-kart");

const kategoriButonAlani = ilkKategoriButonu
    ? ilkKategoriButonu.parentElement
    : null;


// ==========================================
// 3. VERİLER
// ==========================================

let kategoriler = [];
let urunler = [];
let sepet = [];

let musteriAlerjenleri = [];
let alerjenTercihleriYuklendi = false;

let siparisNumarasi = null;
let onayliSiparis = null;
let siparisOnaylaniyor = false;

// ŞU ANDA SEÇİM YAPILAN ÜRÜN

let secilenUrun = null;
// DEĞERLENDİRME DURUMU

let secilenPuanlar = {};
let degerlendirilenUrunler = new Set();

// URL'DEN MASA NUMARASINI AL

const masaNo = Number(window.MASA_NO);


// ==========================================
// 4. GÜVENLİ METİN
// ==========================================

function guvenliMetin(metin) {

    return String(metin ?? "").replace(/[&<>"']/g, function (karakter) {

        const karakterler = {
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        };

        return karakterler[karakter];

    });

}


// ==========================================
// 5. FİYAT BİÇİMLENDİRME
// ==========================================

function fiyatYaz(fiyat) {

    return Number(fiyat || 0).toLocaleString("tr-TR", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }) + " TL";

}


// ==========================================
// 6. MÜŞTERİNİN ALERJEN TERCİHLERİNİ GETİR
// ==========================================

async function musteriAlerjenleriniYukle() {

    try {

        const cevap = await fetch("/api/musteri/alerjenler");

        if (!cevap.ok) {
            throw new Error("Müşteri alerjen tercihleri alınamadı.");
        }

        const veri = await cevap.json();

        musteriAlerjenleri = veri.alerjenler || [];
        alerjenTercihleriYuklendi = true;

        console.log(
            "Müşterinin alerjen tercihleri:",
            musteriAlerjenleri
        );

    } catch (hata) {

        console.error("Alerjen yükleme hatası:", hata);

        musteriAlerjenleri = [];
        alerjenTercihleriYuklendi = false;

    }

}


// ==========================================
// 7. VERİTABANINDAN MENÜ VERİLERİNİ AL
// ==========================================

async function menuVerileriniYukle() {

    try {

        const cevap = await fetch("/api/menu/veriler");

        if (!cevap.ok) {
            throw new Error("Menü verileri alınamadı.");
        }

        const veri = await cevap.json();

        kategoriler = veri.kategoriler || [];
        urunler = veri.urunler || [];

        // MÜŞTERİNİN ALERJEN TERCİHLERİNİ YÜKLE

        await musteriAlerjenleriniYukle();

        kategorileriGoster();

    } catch (hata) {

        console.error("Menü yükleme hatası:", hata);

        if (urunAlani) {
            urunAlani.textContent =
                "Menü yüklenemedi. Lütfen sayfayı yenileyin.";
        }

        if (kategoriButonAlani) {
            kategoriButonAlani.textContent =
                "Kategoriler yüklenemedi. Lütfen sayfayı yenileyin.";
        }

    }

}


// ==========================================
// 8. KATEGORİLERİ GÖSTER
// ==========================================

// ==========================================
// 8. KATEGORİLERİ GÖSTER
// ==========================================

function kategorileriGoster() {

    if (!kategoriButonAlani) {
        return;
    }

    // KATEGORİ ALANINI TEMİZLE
    kategoriButonAlani.innerHTML = "";

    // KATEGORİLERİ VERİTABANINDAN OLUŞTUR
    kategoriler.forEach(function (kategori) {

        const yeniButon = document.createElement("button");

        yeniButon.type = "button";
        yeniButon.className = "kategori-kart";
        yeniButon.dataset.kategori = kategori.ad;

        // KATEGORİYE AİT İLK FOTOĞRAFLI ÜRÜNÜ BUL
        const kategoriUrunu = urunler.find(function (urun) {

            return urun.kategori_adi === kategori.ad && urun.foto_url;

        });

        // KATEGORİ İÇİN FOTOĞRAF ALANI
        if (kategoriUrunu) {

            const foto = document.createElement("img");

            foto.src = kategoriUrunu.foto_url;
            foto.alt = kategori.ad;
            foto.loading = "lazy";

            yeniButon.appendChild(foto);

        }

        // KATEGORİ KATMANI
        const katman = document.createElement("span");

        katman.className = "kategori-katman";

        yeniButon.appendChild(katman);

        // KATEGORİ ADI
        const yazi = document.createElement("span");

        yazi.className = "kategori-yazi";
        yazi.textContent = kategori.ad;

        yeniButon.appendChild(yazi);

        // KATEGORİ KARTINI EKRANA EKLE
        kategoriButonAlani.appendChild(yeniButon);

    });

}


// ==========================================
// 9. MENÜYÜ KEŞFET
// ==========================================

if (menuKesfet) {

    menuKesfet.addEventListener("click", function () {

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


        // ÜRÜNÜN ALERJEN BİLGİLERİNİ AYRIŞTIR

        const urunAlerjenleri = typeof urun.alerjenler === "string"
            ? urun.alerjenler
                .split(",")
                .map(function (alerjen) {
                    return alerjen.trim().toLocaleLowerCase("tr-TR");
                })
                .filter(Boolean)
            : [];


        // MÜŞTERİNİN SEÇTİĞİ ALERJENLER

        const secilenAlerjenler = musteriAlerjenleri.map(function (alerjen) {
            return alerjen.trim().toLocaleLowerCase("tr-TR");
        });


        // EŞLEŞEN ALERJENLERİ BUL

        const eslesenAlerjenler = urunAlerjenleri.filter(function (alerjen) {
            return secilenAlerjenler.includes(alerjen);
        });


        // ALERJEN İÇEREN ÜRÜNLERİ GİZLE

        if (eslesenAlerjenler.length > 0) {
            return;
        }


        const alerjenBilgisiEksik = urunAlerjenleri.length === 0;

        const tercihlerYuklenemedi = !alerjenTercihleriYuklendi;

        let alerjenBilgisi = "";
        let butonDurumu = "";
        let butonMetni = "Seçenekleri Gör";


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

        } else {

            alerjenBilgisi = `
                <p class="alerjen-normal">
                    Alerjenler:
                    ${guvenliMetin(urun.alerjenler)}
                </p>
            `;

        }


        // ÜRÜN PUAN BİLGİSİ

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


        // YORUMLARI GÖR BUTONU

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


        // SEÇENEKLERİ GÖR BUTONU

        const ekleButonu = kart.querySelector(".sepete-ekle");

        if (!ekleButonu.disabled) {

            ekleButonu.addEventListener("click", function () {

                urunSecenekleriniAc(urun);

            });

        }


        // YORUMLARI GÖR BUTONU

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

async function urunSecenekleriniAc(urun) {

    if (onayliSiparis) {
        alert("Onaylanmış siparişiniz tamamlandı. Yeni sipariş için sayfayı yenileyin.");
        return;
    }

    secilenUrun = urun;

    secenekUrunAdi.textContent = urun.ad;
    secenekUrunFiyati.textContent = "Ürün fiyatı: " + fiyatYaz(urun.fiyat);

    urunSecenekIcerik.innerHTML = "<p>Seçenekler yükleniyor...</p>";

    urunSecenekPenceresi.classList.remove("gizli");
    document.body.style.overflow = "hidden";

    try {

        const cevap = await fetch(`/api/urunler/${urun.id}/secenekler`);

        if (!cevap.ok) {
            throw new Error("Seçenekler alınamadı.");
        }

        const veri = await cevap.json();
        const gruplar = veri.gruplar || [];

        urunSecenekIcerik.innerHTML = "";

        if (gruplar.length === 0) {

            urunSecenekIcerik.innerHTML =
                "<p>Bu ürün için ek seçenek bulunmuyor.</p>";

        } else {

            gruplar.forEach(function (grup) {

                const grupAlani = document.createElement("div");
                grupAlani.className = "secenek-grup";

                const zorunluMu = Number(grup.zorunlu) === 1;
                const cokluMu = grup.secim_tipi === "coklu";

                grupAlani.innerHTML = `
                    <div class="secenek-grup-baslik">
                        <h3>${guvenliMetin(grup.ad)}</h3>
                        <span>${zorunluMu ? "Zorunlu seçim" : "İsteğe bağlı"}</span>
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
                                        ${ekUcret > 0 ? "+" + fiyatYaz(ekUcret) : "Dahil"}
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

    } catch (hata) {

        console.error("Seçenek yükleme hatası:", hata);

        urunSecenekIcerik.innerHTML =
            "<p>Ürün seçenekleri yüklenirken hata oluştu.</p>";

    }
}


// ==========================================
// 13. SEÇENEKLERİN TOPLAM FİYATINI HESAPLA
// ==========================================

function secenekToplaminiHesapla() {

    if (!secilenUrun) {
        return;
    }

    let toplam = Number(secilenUrun.fiyat);


    const seciliKutular = urunSecenekIcerik.querySelectorAll(
        "input:checked"
    );


    seciliKutular.forEach(function (kutu) {

        toplam += Number(kutu.dataset.fiyat || 0);

    });


    secenekToplamFiyat.textContent = fiyatYaz(toplam);

}


// SEÇENEK DEĞİŞİNCE FİYATI YENİLE

if (urunSecenekIcerik) {

    urunSecenekIcerik.addEventListener("change", function () {

        secenekToplaminiHesapla();

    });

}


// ==========================================
// 14. SEÇİLEN SEÇENEKLERİ AL
// ==========================================

function secilenSecenekleriGetir() {

    const secilenler = [];

    const seciliKutular = urunSecenekIcerik.querySelectorAll(
        "input:checked"
    );


    seciliKutular.forEach(function (kutu) {

        secilenler.push({

            id: Number(kutu.value),

            grup_id: Number(kutu.dataset.grupId),

            grup_adi: kutu.dataset.grupAdi,

            ad: kutu.dataset.secenekAdi,

            fiyat_farki: Number(kutu.dataset.fiyat || 0)

        });

    });


    return secilenler;

}


// ==========================================
// 15. ZORUNLU SEÇENEKLERİ KONTROL ET
// ==========================================

function zorunluSecenekleriKontrolEt() {

    if (!secilenUrun) {
        return false;
    }


    const gruplar = secilenUrun.gruplar || [];


    for (const grup of gruplar) {

        if (Number(grup.zorunlu) !== 1) {
            continue;
        }


        const secilenler = urunSecenekIcerik.querySelectorAll(
            `input[data-grup-id="${Number(grup.id)}"]:checked`
        );


        if (secilenler.length === 0) {

            alert(
                grup.ad +
                " seçeneği zorunludur. Lütfen bir seçim yapın."
            );

            return false;

        }

    }


    return true;

}


// ==========================================
// 16. ÜRÜN SEÇENEK PENCERESİNİ KAPAT
// ==========================================

function urunSecenekleriniKapat() {

    urunSecenekPenceresi.classList.add("gizli");

    document.body.style.overflow = "";

    secilenUrun = null;

}


if (secenekKapat) {

    secenekKapat.addEventListener("click", function () {

        urunSecenekleriniKapat();

    });

}


if (urunSecenekPenceresi) {

    urunSecenekPenceresi.addEventListener("click", function (event) {

        if (event.target === urunSecenekPenceresi) {

            urunSecenekleriniKapat();

        }

    });

}


// ==========================================
// 17. SEÇENEKLERİYLE BİRLİKTE SEPETE EKLE
// ==========================================

function sepeteEkle(urun, secenekler) {

    if (onayliSiparis) {

        alert(
            "Onaylanmış siparişiniz tamamlandı. " +
            "Yeni sipariş için sayfayı yenileyin."
        );

        return;

    }


    let birimFiyat = Number(urun.fiyat);


    secenekler.forEach(function (secenek) {

        birimFiyat += Number(secenek.fiyat_farki || 0);

    });


    // SEÇENEK ID'LERİNİ SIRALA

    const yeniSecenekIdleri = secenekler
        .map(function (secenek) {
            return secenek.id;
        })
        .sort(function (a, b) {
            return a - b;
        });


    // AYNI ÜRÜN VE AYNI SEÇENEKLER VAR MI?

    const mevcutUrun = sepet.find(function (item) {

        if (item.id !== urun.id) {
            return false;
        }


        const mevcutSecenekIdleri = item.secenekler
            .map(function (secenek) {
                return secenek.id;
            })
            .sort(function (a, b) {
                return a - b;
            });


        return JSON.stringify(mevcutSecenekIdleri) ===
            JSON.stringify(yeniSecenekIdleri);

    });


    if (mevcutUrun) {

        mevcutUrun.adet++;

    } else {

        sepet.push({

            id: urun.id,

            ad: urun.ad,

            fiyat: birimFiyat,

            temelFiyat: Number(urun.fiyat),

            foto: urun.foto_url,

            alerjenler: urun.alerjenler,

            secenekler: secenekler,

            adet: 1

        });

    }


    sepetiGuncelle();

}


// ==========================================
// 18. SEÇENEKLERİ ONAYLA VE SEPETE EKLE
// ==========================================

if (secenekSepeteEkle) {

    secenekSepeteEkle.addEventListener("click", function () {

        if (!secilenUrun) {
            return;
        }


        if (!zorunluSecenekleriKontrolEt()) {
            return;
        }


        const secenekler = secilenSecenekleriGetir();


        sepeteEkle(secilenUrun, secenekler);


        urunSecenekleriniKapat();


        // MÜŞTERİYE GERİ BİLDİRİM

        const eskiMetin = secenekSepeteEkle.textContent;

        secenekSepeteEkle.textContent = "✓ Eklendi";

        setTimeout(function () {

            secenekSepeteEkle.textContent = eskiMetin;

        }, 1000);

    });

}


// ==========================================
// 19. SEPETİ GÜNCELLE
// ==========================================

function sepetiGuncelle() {

    let toplamAdet = 0;
    let genelToplam = 0;


    sepet.forEach(function (urun) {

        toplamAdet += urun.adet;

        genelToplam += urun.fiyat * urun.adet;

    });


    sepetAdet.textContent = toplamAdet;

    sepetToplam.textContent = fiyatYaz(genelToplam);


    if (sepet.length === 0) {

        sepetListe.innerHTML = `

            <div class="sepet-bos-alan">

                <h3>Sepetiniz henüz boş.</h3>

                <p>
                    Birbirinden güzel lezzetlerimizi keşfetmeye başlayın.
                </p>

            </div>

        `;


        if (siparisiOnayla) {
            siparisiOnayla.disabled = true;
        }

        return;

    }


    sepetListe.innerHTML = "";


    sepet.forEach(function (urun, index) {

        const urunSatiri = document.createElement("div");

        urunSatiri.className = "sepet-satir";


        const fotoAlani = urun.foto
            ? `<img src="${guvenliMetin(urun.foto)}"
                    alt="${guvenliMetin(urun.ad)}">`
            : "";


        const secenekSatirlari = (urun.secenekler || [])
            .map(function (secenek) {

                const ekUcret = Number(secenek.fiyat_farki || 0);

                return `
                    <p class="sepet-secenek">
                        ${guvenliMetin(secenek.grup_adi)}:
                        ${guvenliMetin(secenek.ad)}
                        ${
                            ekUcret > 0
                                ? "(+" + fiyatYaz(ekUcret) + ")"
                                : ""
                        }
                    </p>
                `;

            }).join("");


        urunSatiri.innerHTML = `

            ${fotoAlani}

            <div class="sepet-satir-bilgi">

                <h3>${guvenliMetin(urun.ad)}</h3>

                ${secenekSatirlari}

                <p>
                    Birim fiyat:
                    ${fiyatYaz(urun.fiyat)}
                </p>

                <strong>
                    Ara toplam:
                    ${fiyatYaz(urun.fiyat * urun.adet)}
                </strong>

            </div>

            <div class="sepet-satir-islem">

                <button
                    class="adet-azalt"
                    data-index="${index}"
                    ${onayliSiparis ? "disabled" : ""}>
                    −
                </button>

                <span>${urun.adet}</span>

                <button
                    class="adet-artir"
                    data-index="${index}"
                    ${onayliSiparis ? "disabled" : ""}>
                    +
                </button>

                <button
                    class="urun-sil"
                    data-index="${index}"
                    ${onayliSiparis ? "disabled" : ""}>
                    ✕
                </button>

            </div>

        `;


        sepetListe.appendChild(urunSatiri);

    });


    // ADET AZALT

    document.querySelectorAll(".adet-azalt").forEach(function (buton) {

        buton.addEventListener("click", function () {

            if (onayliSiparis) return;

            const index = Number(buton.dataset.index);

            sepet[index].adet--;

            if (sepet[index].adet <= 0) {
                sepet.splice(index, 1);
            }

            sepetiGuncelle();

        });

    });


    // ADET ARTIR

    document.querySelectorAll(".adet-artir").forEach(function (buton) {

        buton.addEventListener("click", function () {

            if (onayliSiparis) return;

            const index = Number(buton.dataset.index);

            sepet[index].adet++;

            sepetiGuncelle();

        });

    });


    // ÜRÜNÜ SEPETTEN SİL

    document.querySelectorAll(".urun-sil").forEach(function (buton) {

        buton.addEventListener("click", function () {

            if (onayliSiparis) return;

            const index = Number(buton.dataset.index);

            sepet.splice(index, 1);

            sepetiGuncelle();

        });

    });


    if (siparisiOnayla) {

        siparisiOnayla.disabled =
            Boolean(onayliSiparis) || siparisOnaylaniyor;

    }

}
// ==========================================
// 20. SEPET SAYFASINI AÇ
// ==========================================

if (sepetAc) {

    sepetAc.addEventListener("click", function () {

        karsilamaEkrani.classList.add("gizli");
        kategoriEkrani.classList.add("gizli");
        urunEkrani.classList.add("gizli");

        sepetEkrani.classList.remove("gizli");

        document.body.classList.add("sepet-acik");

        window.scrollTo(0, 0);

        sepetiGuncelle();

    });

}


// ==========================================
// 21. SEPETTEN ALIŞVERİŞE GERİ DÖN
// ==========================================

if (sepetGeriDon) {

    sepetGeriDon.addEventListener("click", function () {

        sepetEkrani.classList.add("gizli");

        kategoriEkrani.classList.remove("gizli");

        document.body.classList.remove("sepet-acik");

        window.scrollTo(0, 0);

    });

}


// ==========================================
// 22. ÜRÜNLERDEN KATEGORİLERE GERİ DÖN
// ==========================================

if (geriDon) {

    geriDon.addEventListener("click", function () {

        urunEkrani.classList.add("gizli");

        kategoriEkrani.classList.remove("gizli");

        window.scrollTo(0, 0);

    });

}


// ==========================================
// 23. SEPETİ ONAYLA VE VERİTABANINA KAYDET
// ==========================================

if (siparisiOnayla) {

    siparisiOnayla.addEventListener("click", async function () {

        if (siparisOnaylaniyor || onayliSiparis) {
            return;
        }

        if (sepet.length === 0) {

            alert("Sepetiniz boş. Önce ürün eklemelisiniz.");

            return;

        }

        if (!Number.isInteger(masaNo) || masaNo <= 0) {

            alert(
                "Masa numarası bulunamadı. " +
                "Lütfen masanıza ait QR kodu okutun."
            );

            return;

        }


        siparisOnaylaniyor = true;

        siparisiOnayla.disabled = true;

        siparisiOnayla.textContent = "Siparişiniz Kaydediliyor...";


        try {

            const cevap = await fetch("/api/siparis/onayla", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({

                    masa_no: masaNo,

                    urunler: sepet.map(function (urun) {

                        return {

                            id: urun.id,

                            adet: urun.adet,

                            // SEÇİLEN SEÇENEKLERİN ID'LERİ

                            secenekler: (urun.secenekler || [])
                                .map(function (secenek) {
                                    return secenek.id;
                                })

                        };

                    })

                })

            });


            const veri = await cevap.json();


            if (!cevap.ok || !veri.basarili) {

                throw new Error(
                    veri.mesaj || "Sipariş kaydedilemedi."
                );

            }


            siparisNumarasi = veri.siparis_no;

            onayliSiparis = veri;


            // FİŞTE VERİTABANINDAN GELEN GERÇEK FİYATLARI KULLAN

            sepet = veri.urunler.map(function (urun) {

                return {

                    id: urun.id,
                    siparis_urun_id: urun.siparis_urun_id,

                    ad: urun.ad,

                    fiyat: Number(urun.birim_fiyat),

                    adet: Number(urun.adet),

                    araToplam: Number(urun.ara_toplam),

                    secenekler: urun.secenekler || []

                };

            });


            siparisiOnayla.classList.add("gizli");

            fisOlustur.classList.remove("gizli");
            if (urunleriDegerlendir) {
    urunleriDegerlendir.classList.remove("gizli");
}


            sepetiGuncelle();


            // SİPARİŞ BAŞARI MESAJI

            const siparisMesaji = document.createElement("div");

            siparisMesaji.className = "siparis-basari-mesaji";


            siparisMesaji.innerHTML = `

                <strong>✓ Siparişiniz başarıyla alındı!</strong>

                <p>
                    Siparişiniz mutfağa iletildi.
                    Sipariş detaylarınızı görmek için
                    fişinizi oluşturabilirsiniz.
                </p>

            `;


            siparisMesaji.style.background = "#e8f5ed";

            siparisMesaji.style.color = "#193c30";

            siparisMesaji.style.border = "1px solid #b8dcc5";

            siparisMesaji.style.borderRadius = "12px";

            siparisMesaji.style.padding = "16px";

            siparisMesaji.style.margin = "15px 0";

            siparisMesaji.style.lineHeight = "1.6";


            siparisMesaji.querySelector("strong").style.display = "block";

            siparisMesaji.querySelector("p").style.margin = "6px 0 0";


            fisOlustur.parentElement.insertBefore(
                siparisMesaji,
                fisOlustur
            );


        } catch (hata) {

            console.error("Sipariş onaylama hatası:", hata);

            alert(
                hata.message ||
                "Sipariş kaydedilirken hata oluştu."
            );


            siparisiOnayla.disabled = false;

            siparisiOnayla.textContent = "✓ Sepeti Onayla";


        } finally {

            siparisOnaylaniyor = false;

        }

    });

}


// ==========================================
// 24. FİŞ OLUŞTUR
// ==========================================

if (fisOlustur) {

    fisOlustur.addEventListener("click", function () {

        if (!onayliSiparis) {

            alert("Önce sepetinizi onaylamalısınız.");

            return;

        }

        fisIcerikOlustur();

        fisPenceresi.classList.remove("gizli");

    });

}


// ==========================================
// 25. FİŞ İÇERİĞİNİ OLUŞTUR
// ==========================================

function fisIcerikOlustur() {

    const simdi = new Date();

    const tarih = simdi.toLocaleDateString("tr-TR");

    const saat = simdi.toLocaleTimeString("tr-TR", {
        hour: "2-digit",
        minute: "2-digit"
    });


    const toplam = Number(onayliSiparis.toplam_tutar);

    let urunSatirlari = "";


    sepet.forEach(function (urun) {

        const araToplam = Number(urun.araToplam);


        const secenekSatirlari = (urun.secenekler || [])
            .map(function (secenek) {

                const ekUcret = Number(
                    secenek.fiyat_farki || 0
                );

                return `

                    <span class="fis-secenek">

                        ${guvenliMetin(secenek.grup_adi || "")}:

                        ${guvenliMetin(secenek.ad || secenek.secenek_adi || "")}

                        ${
                            ekUcret > 0
                                ? "(+" + fiyatYaz(ekUcret) + ")"
                                : ""
                        }

                    </span>

                `;

            }).join("");


        urunSatirlari += `

            <div class="fis-urun-satiri">

                <div>

                    <strong>${guvenliMetin(urun.ad)}</strong>

                    <span>
                        ${urun.adet} adet × ${fiyatYaz(urun.fiyat)}
                    </span>

                    ${secenekSatirlari}

                </div>

                <strong>${fiyatYaz(araToplam)}</strong>

            </div>

        `;

    });


    fisIcerik.innerHTML = `

        <div class="fis-kafe-bilgi">

            <div class="fis-logo">☕</div>

            <h2>KAFE</h2>

            <p>Bir fincan mutluluk</p>

            <span>SİPARİŞ FİŞİ</span>

        </div>


        <div class="fis-ayrac"></div>


        <div class="fis-detay">

            <p>

                <span>Sipariş No:</span>

                <strong>
                    ${guvenliMetin(siparisNumarasi)}
                </strong>

            </p>


            <p>

                <span>Masa No:</span>

                <strong>${masaNo}</strong>

            </p>


            <p>

                <span>Tarih:</span>

                <strong>${tarih}</strong>

            </p>


            <p>

                <span>Saat:</span>

                <strong>${saat}</strong>

            </p>

        </div>


        <div class="fis-ayrac"></div>


        <h3 class="fis-urun-baslik">
            SİPARİŞ DETAYLARI
        </h3>


        <div class="fis-urunler">

            ${urunSatirlari}

        </div>


        <div class="fis-ayrac"></div>


        <div class="fis-genel-toplam">

            <span>GENEL TOPLAM</span>

            <strong>${fiyatYaz(toplam)}</strong>

        </div>


        <div class="fis-tesekkur">

            <p>Bizi tercih ettiğiniz için teşekkür ederiz.</p>

            <strong>Yine bekleriz! ☕</strong>

        </div>


        <div class="fis-alt-yazi">

            Bu belge sipariş özetidir, ödeme makbuzu değildir.

        </div>

    `;

}


// ==========================================
// 26. FİŞ PENCERESİNİ KAPAT
// ==========================================

if (fisKapat) {

    fisKapat.addEventListener("click", function () {

        fisPenceresi.classList.add("gizli");

    });

}


if (fisPenceresi) {

    fisPenceresi.addEventListener("click", function (event) {

        if (event.target === fisPenceresi) {

            fisPenceresi.classList.add("gizli");

        }

    });

}


// ==========================================
// 27. FİŞİ YAZDIR / PDF KAYDET
// ==========================================

if (fisYazdir) {

    fisYazdir.addEventListener("click", function () {

        window.print();

    });

}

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

// ==========================================
// 28. İLK AÇILIŞTA
// ==========================================

if (fisOlustur) {

    fisOlustur.classList.add("gizli");

    if (urunleriDegerlendir) {
    urunleriDegerlendir.classList.add("gizli");
}

}

if (siparisiOnayla) {

    siparisiOnayla.classList.remove("gizli");

}

sepetiGuncelle();

menuVerileriniYukle();