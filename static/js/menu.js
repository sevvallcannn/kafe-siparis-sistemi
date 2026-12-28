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
// MÜŞTERİNİN ALERJEN TERCİHLERİNİ GETİR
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

        console.log("Müşterinin alerjen tercihleri:", musteriAlerjenleri);

    } catch (hata) {

        console.error("Alerjen yükleme hatası:", hata);

        musteriAlerjenleri = [];
        alerjenTercihleriYuklendi = false;

    }

}

// ==========================================
// 6. VERİTABANINDAN MENÜ VERİLERİNİ AL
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
// 7. KATEGORİLERİ GÖSTER
// ==========================================

function kategorileriGoster() {

    if (!kategoriButonAlani) {
        return;
    }

    const kategoriAdlari = kategoriler.map(function (kategori) {
        return kategori.ad;
    });

    const mevcutButonlar = kategoriButonAlani.querySelectorAll(
        ".kategori-kart"
    );

    mevcutButonlar.forEach(function (buton) {

        const kategoriAdi = buton.dataset.kategori;

        buton.hidden = !kategoriAdlari.includes(kategoriAdi);

    });


    kategoriler.forEach(function (kategori) {

        const mevcutButon = Array.from(
            kategoriButonAlani.querySelectorAll(".kategori-kart")
        ).find(function (buton) {

            return buton.dataset.kategori === kategori.ad;

        });

        if (mevcutButon) {
            mevcutButon.hidden = false;
            return;
        }

        const etiket = ilkKategoriButonu
            ? ilkKategoriButonu.tagName.toLowerCase()
            : "button";

        const yeniButon = document.createElement(etiket);

        yeniButon.className = "kategori-kart";
        yeniButon.dataset.kategori = kategori.ad;
        yeniButon.textContent = kategori.ad;

        if (etiket === "button") {
            yeniButon.type = "button";
        } else {
            yeniButon.setAttribute("role", "button");
            yeniButon.setAttribute("tabindex", "0");
        }

        kategoriButonAlani.appendChild(yeniButon);

    });

}


// ==========================================
// 8. MENÜYÜ KEŞFET
// ==========================================

if (menuKesfet) {

    menuKesfet.addEventListener("click", function () {

        karsilamaEkrani.classList.add("gizli");
        kategoriEkrani.classList.remove("gizli");

        window.scrollTo(0, 0);

    });

}


// ==========================================
// 9. KATEGORİ SEÇİMİ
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
// 10. ÜRÜNLERİ GÖSTER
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

        // ÜRÜNÜN DURUMUNU BELİRLE
        const alerjenBilgisiEksik = urunAlerjenleri.length === 0;

        const tercihlerYuklenemedi = !alerjenTercihleriYuklendi;

        const alerjenUyarisi = eslesenAlerjenler.length > 0;
        // MÜŞTERİNİN SEÇTİĞİ ALERJENİ İÇEREN ÜRÜNÜ GİZLE
if (alerjenUyarisi) {
    return;
}

        let alerjenBilgisi = "";
        let butonDurumu = "";
        let butonMetni = "Sepete Ekle";

        if (tercihlerYuklenemedi) {

            alerjenBilgisi = `
                <p class="alerjen-uyari">
                    Alerjen tercihleriniz yüklenemedi.
                    Lütfen sayfayı yenileyin.
                </p>
            `;

            butonDurumu = "disabled";
            butonMetni = "Şu anda eklenemiyor";

        } else if (alerjenUyarisi) {

            alerjenBilgisi = `
                <p class="alerjen-uyari">
                    Seçtiğiniz alerjenleri içeriyor:
                    ${guvenliMetin(eslesenAlerjenler.join(", "))}
                </p>
            `;

            butonDurumu = "disabled";
            butonMetni = "Alerjen içeriyor";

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

        kart.innerHTML = `
            ${fotoAlani}

            <div class="urun-bilgi">

                <h3>${guvenliMetin(urun.ad)}</h3>

                ${alerjenBilgisi}

                <span>${fiyatYaz(urun.fiyat)}</span>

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
                sepeteEkle(urun);
            });

        }

        urunAlani.appendChild(kart);

    });

}


// ==========================================
// 11. SEPETE ÜRÜN EKLE
// ==========================================

function sepeteEkle(urun) {

    if (onayliSiparis) {
        alert("Onaylanmış siparişiniz tamamlandı. Yeni sipariş için sayfayı yenileyin.");
        return;
    }

    const mevcutUrun = sepet.find(function (item) {
        return item.id === urun.id;
    });

    if (mevcutUrun) {

        mevcutUrun.adet++;

    } else {

        sepet.push({

            id: urun.id,
            ad: urun.ad,
            fiyat: Number(urun.fiyat),
            foto: urun.foto_url,
            alerjenler: urun.alerjenler,
            adet: 1

        });

    }

    sepetiGuncelle();

}


// ==========================================
// 12. SEPETİ GÜNCELLE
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

        urunSatiri.innerHTML = `

            ${fotoAlani}

            <div class="sepet-satir-bilgi">

                <h3>${guvenliMetin(urun.ad)}</h3>

                <p>Birim fiyat: ${fiyatYaz(urun.fiyat)}</p>

                <strong>
                    Ara toplam:
                    ${fiyatYaz(urun.fiyat * urun.adet)}
                </strong>

            </div>

            <div class="sepet-satir-islem">

                <button class="adet-azalt" data-index="${index}"
                    ${onayliSiparis ? "disabled" : ""}>
                    −
                </button>

                <span>${urun.adet}</span>

                <button class="adet-artir" data-index="${index}"
                    ${onayliSiparis ? "disabled" : ""}>
                    +
                </button>

                <button class="urun-sil" data-index="${index}"
                    ${onayliSiparis ? "disabled" : ""}>
                    ✕
                </button>

            </div>

        `;

        sepetListe.appendChild(urunSatiri);

    });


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


    document.querySelectorAll(".adet-artir").forEach(function (buton) {

        buton.addEventListener("click", function () {

            if (onayliSiparis) return;

            const index = Number(buton.dataset.index);

            sepet[index].adet++;

            sepetiGuncelle();

        });

    });


    document.querySelectorAll(".urun-sil").forEach(function (buton) {

        buton.addEventListener("click", function () {

            if (onayliSiparis) return;

            const index = Number(buton.dataset.index);

            sepet.splice(index, 1);

            sepetiGuncelle();

        });

    });


    if (siparisiOnayla) {
        siparisiOnayla.disabled = Boolean(onayliSiparis) || siparisOnaylaniyor;
    }

}


// ==========================================
// 13. SEPET SAYFASINI AÇ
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
// 14. SEPETTEN ALIŞVERİŞE GERİ DÖN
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
// 15. ÜRÜNLERDEN KATEGORİLERE GERİ DÖN
// ==========================================

if (geriDon) {

    geriDon.addEventListener("click", function () {

        urunEkrani.classList.add("gizli");

        kategoriEkrani.classList.remove("gizli");

        window.scrollTo(0, 0);

    });

}


// ==========================================
// 16. SEPETİ ONAYLA VE VERİTABANINA KAYDET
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
            alert("Masa numarası bulunamadı. Lütfen masanıza ait QR kodu okutun.");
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
                            adet: urun.adet
                        };

                    })

                })

            });

            const veri = await cevap.json();

            if (!cevap.ok || !veri.basarili) {
                throw new Error(veri.mesaj || "Sipariş kaydedilemedi.");
            }

            siparisNumarasi = veri.siparis_no;

            onayliSiparis = veri;

            // Fişte veritabanından gelen gerçek fiyatları kullan.
            sepet = veri.urunler.map(function (urun) {

                return {
                    id: urun.id,
                    ad: urun.ad,
                    fiyat: Number(urun.birim_fiyat),
                    adet: Number(urun.adet),
                    araToplam: Number(urun.ara_toplam)
                };

            });

            siparisiOnayla.classList.add("gizli");

            fisOlustur.classList.remove("gizli");

            sepetiGuncelle();

// SİPARİŞ BAŞARI MESAJI
const siparisMesaji = document.createElement("div");

siparisMesaji.className = "siparis-basari-mesaji";

siparisMesaji.innerHTML = `
    <strong>✓ Siparişiniz başarıyla alındı!</strong>
    <p>
        Siparişiniz mutfağa iletildi.
        Sipariş detaylarınızı görmek için fişinizi oluşturabilirsiniz.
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

            alert(hata.message || "Sipariş kaydedilirken hata oluştu.");

            siparisiOnayla.disabled = false;
            siparisiOnayla.textContent = "✓ Sepeti Onayla";

        } finally {

            siparisOnaylaniyor = false;

        }

    });

}


// ==========================================
// 17. FİŞ OLUŞTUR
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
// 18. FİŞ İÇERİĞİNİ OLUŞTUR
// ==========================================

function fisIcerikOlustur() {

    const simdi = new Date();

    const tarih = simdi.toLocaleDateString("tr-TR");

    const saat = simdi.toLocaleTimeString("tr-TR", {
        hour: "2-digit",
        minute: "2-digit"
    });

    let toplam = Number(onayliSiparis.toplam_tutar);

    let urunSatirlari = "";

    sepet.forEach(function (urun) {

        const araToplam = Number(urun.araToplam);

        urunSatirlari += `
            <div class="fis-urun-satiri">

                <div>
                    <strong>${guvenliMetin(urun.ad)}</strong>
                    <span>${urun.adet} adet × ${fiyatYaz(urun.fiyat)}</span>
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
                <strong>${guvenliMetin(siparisNumarasi)}</strong>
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

        <h3 class="fis-urun-baslik">SİPARİŞ DETAYLARI</h3>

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
// 19. FİŞ PENCERESİNİ KAPAT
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
// 20. FİŞİ YAZDIR / PDF KAYDET
// ==========================================

if (fisYazdir) {

    fisYazdir.addEventListener("click", function () {

        window.print();

    });

}


// ==========================================
// 21. İLK AÇILIŞTA
// ==========================================

if (fisOlustur) {
    fisOlustur.classList.add("gizli");
}

if (siparisiOnayla) {
    siparisiOnayla.classList.remove("gizli");
}

sepetiGuncelle();

menuVerileriniYukle();