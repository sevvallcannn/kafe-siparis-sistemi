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