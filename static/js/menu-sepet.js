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