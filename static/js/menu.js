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
const kategoriButonlari = document.querySelectorAll(".kategori-kart");

const seciliKategori = document.getElementById("seciliKategori");
const urunAlani = document.getElementById("urunAlani");

const sepetAc = document.getElementById("sepetAc");
const sepetGeriDon = document.getElementById("sepetGeriDon");

const sepetAdet = document.getElementById("sepetAdet");
const sepetListe = document.getElementById("sepetListe");
const sepetToplam = document.getElementById("sepetToplam");


// FİŞ ELEMANLARI
const fisOlustur = document.getElementById("fisOlustur");
const fisPenceresi = document.getElementById("fisPenceresi");
const fisKapat = document.getElementById("fisKapat");
const fisIcerik = document.getElementById("fisIcerik");
const fisYazdir = document.getElementById("fisYazdir");


// ==========================================
// 3. SEPET VE SİPARİŞ BİLGİLERİ
// ==========================================

let sepet = [];

let siparisNumarasi = null;


// ==========================================
// 4. ÖRNEK ÜRÜNLER
// ==========================================

const urunler = {

    "Sıcak Kahveler": [
        {
            ad: "Latte",
            fiyat: 80,
            foto: "https://images.unsplash.com/photo-1461023058943-07fcbe16d735?w=700",
            aciklama: "Süt ve espresso ile hazırlanan kahve."
        },
        {
            ad: "Cappuccino",
            fiyat: 85,
            foto: "https://images.unsplash.com/photo-1509042239860-f550ce710b93?w=700",
            aciklama: "Bol süt köpüklü İtalyan kahvesi."
        }
    ],

    "Soğuk Kahveler": [
        {
            ad: "Ice Latte",
            fiyat: 90,
            foto: "https://images.unsplash.com/photo-1517701604599-bb29b565090c?w=700",
            aciklama: "Serinletici soğuk sütlü kahve."
        },
        {
            ad: "Ice Americano",
            fiyat: 85,
            foto: "https://images.unsplash.com/photo-1517701550927-30cf4ba1dba5?w=700",
            aciklama: "Buzla servis edilen espresso."
        }
    ],

    "Tatlılar": [
        {
            ad: "Çikolatalı Pasta",
            fiyat: 120,
            foto: "https://images.unsplash.com/photo-1578985545062-69928b1d9587?w=700",
            aciklama: "Yoğun çikolatalı özel tatlı."
        },
        {
            ad: "Cheesecake",
            fiyat: 110,
            foto: "https://images.unsplash.com/photo-1533134242443-d4fd215305ad?w=700",
            aciklama: "Kremamsı ve lezzetli cheesecake."
        }
    ],

    "Dondurmalar": [
        {
            ad: "Vanilyalı Dondurma",
            fiyat: 70,
            foto: "https://images.unsplash.com/photo-1501446529957-6226bd447c46?w=700",
            aciklama: "Hafif ve ferah vanilya lezzeti."
        },
        {
            ad: "Çikolatalı Dondurma",
            fiyat: 75,
            foto: "https://images.unsplash.com/photo-1563805042-7684c019e1cb?w=700",
            aciklama: "Yoğun çikolata aromalı dondurma."
        }
    ]

};


// ==========================================
// 5. FİYAT BİÇİMLENDİRME
// ==========================================

function fiyatYaz(fiyat) {

    return fiyat.toLocaleString("tr-TR", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }) + " TL";

}


// ==========================================
// 6. MENÜYÜ KEŞFET
// ==========================================

menuKesfet.addEventListener("click", function () {

    karsilamaEkrani.classList.add("gizli");
    kategoriEkrani.classList.remove("gizli");

    window.scrollTo(0, 0);

});


// ==========================================
// 7. KATEGORİLER
// ==========================================

kategoriButonlari.forEach(function (buton) {

    buton.addEventListener("click", function () {

        const kategoriAdi = buton.dataset.kategori;

        seciliKategori.textContent = kategoriAdi;

        urunleriGoster(kategoriAdi);

        kategoriEkrani.classList.add("gizli");
        urunEkrani.classList.remove("gizli");

        window.scrollTo(0, 0);

    });

});


// ==========================================
// 8. ÜRÜNLERİ GÖSTER
// ==========================================

function urunleriGoster(kategoriAdi) {

    const liste = urunler[kategoriAdi] || [];

    urunAlani.innerHTML = "";

    liste.forEach(function (urun) {

        const kart = document.createElement("div");

        kart.className = "urun-kart";

        kart.innerHTML = `
            <img src="${urun.foto}" alt="${urun.ad}">

            <div class="urun-bilgi">

                <h3>${urun.ad}</h3>

                <p>${urun.aciklama}</p>

                <span>${urun.fiyat} TL</span>

                <button class="sepete-ekle">
                    Sepete Ekle
                </button>

            </div>
        `;

        kart.querySelector(".sepete-ekle")
            .addEventListener("click", function () {

                sepeteEkle(urun);

            });

        urunAlani.appendChild(kart);

    });

}


// ==========================================
// 9. SEPETE ÜRÜN EKLE
// ==========================================

function sepeteEkle(urun) {

    const mevcutUrun = sepet.find(function (item) {

        return item.ad === urun.ad;

    });

    if (mevcutUrun) {

        mevcutUrun.adet++;

    } else {

        sepet.push({

            ad: urun.ad,
            fiyat: urun.fiyat,
            foto: urun.foto,
            adet: 1

        });

    }

    sepetiGuncelle();

}


// ==========================================
// 10. SEPETİ GÜNCELLE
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

        return;

    }


    sepetListe.innerHTML = "";

    sepet.forEach(function (urun, index) {

        const urunSatiri = document.createElement("div");

        urunSatiri.className = "sepet-satir";

        urunSatiri.innerHTML = `

            <img src="${urun.foto}" alt="${urun.ad}">

            <div class="sepet-satir-bilgi">

                <h3>${urun.ad}</h3>

                <p>Birim fiyat: ${fiyatYaz(urun.fiyat)}</p>

                <strong>
                    Ara toplam:
                    ${fiyatYaz(urun.fiyat * urun.adet)}
                </strong>

            </div>

            <div class="sepet-satir-islem">

                <button class="adet-azalt" data-index="${index}">
                    −
                </button>

                <span>${urun.adet}</span>

                <button class="adet-artir" data-index="${index}">
                    +
                </button>

                <button class="urun-sil" data-index="${index}">
                    ✕
                </button>

            </div>

        `;

        sepetListe.appendChild(urunSatiri);

    });


    document.querySelectorAll(".adet-azalt").forEach(function (buton) {

        buton.addEventListener("click", function () {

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

            const index = Number(buton.dataset.index);

            sepet[index].adet++;

            sepetiGuncelle();

        });

    });


    document.querySelectorAll(".urun-sil").forEach(function (buton) {

        buton.addEventListener("click", function () {

            const index = Number(buton.dataset.index);

            sepet.splice(index, 1);

            sepetiGuncelle();

        });

    });

}


// ==========================================
// 11. SEPET SAYFASINI AÇ
// ==========================================

sepetAc.addEventListener("click", function () {

    karsilamaEkrani.classList.add("gizli");
    kategoriEkrani.classList.add("gizli");
    urunEkrani.classList.add("gizli");

    sepetEkrani.classList.remove("gizli");

    document.body.classList.add("sepet-acik");

    window.scrollTo(0, 0);

    sepetiGuncelle();

});


// ==========================================
// 12. SEPETTEN ALIŞVERİŞE GERİ DÖN
// ==========================================

sepetGeriDon.addEventListener("click", function () {

    sepetEkrani.classList.add("gizli");

    kategoriEkrani.classList.remove("gizli");

    document.body.classList.remove("sepet-acik");

    window.scrollTo(0, 0);

});


// ==========================================
// 13. ÜRÜNLERDEN KATEGORİLERE GERİ DÖN
// ==========================================

geriDon.addEventListener("click", function () {

    urunEkrani.classList.add("gizli");

    kategoriEkrani.classList.remove("gizli");

    window.scrollTo(0, 0);

});


// ==========================================
// 14. FİŞ OLUŞTUR
// ==========================================

fisOlustur.addEventListener("click", function () {

    if (sepet.length === 0) {

        alert("Fiş oluşturabilmek için sepetinize ürün eklemelisiniz.");

        return;

    }

    // Yeni fiş numarası oluştur
    siparisNumarasi =
        "KAFE-" + Date.now().toString().slice(-8);

    fisIcerikOlustur();

    fisPenceresi.classList.remove("gizli");

});


// ==========================================
// 15. FİŞ İÇERİĞİNİ OLUŞTUR
// ==========================================

function fisIcerikOlustur() {

    const simdi = new Date();

    const tarih = simdi.toLocaleDateString("tr-TR");

    const saat = simdi.toLocaleTimeString("tr-TR", {
        hour: "2-digit",
        minute: "2-digit"
    });

    let toplam = 0;

    let urunSatirlari = "";

    sepet.forEach(function (urun) {

        const araToplam = urun.fiyat * urun.adet;

        toplam += araToplam;

        urunSatirlari += `
            <div class="fis-urun-satiri">

                <div>
                    <strong>${urun.ad}</strong>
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
                <strong>${siparisNumarasi}</strong>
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
// 16. FİŞ PENCERESİNİ KAPAT
// ==========================================

fisKapat.addEventListener("click", function () {

    fisPenceresi.classList.add("gizli");

});


// Pencerenin dışına tıklanınca kapat
fisPenceresi.addEventListener("click", function (event) {

    if (event.target === fisPenceresi) {

        fisPenceresi.classList.add("gizli");

    }

});


// ==========================================
// 17. FİŞİ YAZDIR / PDF KAYDET
// ==========================================

fisYazdir.addEventListener("click", function () {

    window.print();

});


// ==========================================
// 18. İLK AÇILIŞTA SEPETİ HAZIRLA
// ==========================================

sepetiGuncelle();