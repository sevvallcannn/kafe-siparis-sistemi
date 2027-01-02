// ==========================================
// GEÇMİŞ SİPARİŞLERİM
// ==========================================

const gecmisSiparislerim =
    document.getElementById("gecmisSiparislerim");

const gecmisSiparisPenceresi =
    document.getElementById("gecmisSiparisPenceresi");

const gecmisSiparisKapat =
    document.getElementById("gecmisSiparisKapat");

const gecmisSiparisIcerik =
    document.getElementById("gecmisSiparisIcerik");


// ==========================================
// GEÇMİŞ SİPARİŞLER PENCERESİNİ AÇ
// ==========================================

if (gecmisSiparislerim) {

    gecmisSiparislerim.addEventListener("click", async function () {

        gecmisSiparisPenceresi.classList.remove("gizli");

        document.body.style.overflow = "hidden";

        await gecmisSiparisleriYukle();

    });

}


// ==========================================
// GEÇMİŞ SİPARİŞLER PENCERESİNİ KAPAT
// ==========================================

if (gecmisSiparisKapat) {

    gecmisSiparisKapat.addEventListener("click", function () {

        gecmisSiparisPenceresi.classList.add("gizli");

        document.body.style.overflow = "";

    });

}


// ==========================================
// GEÇMİŞ SİPARİŞLERİ VERİTABANINDAN GETİR
// ==========================================

async function gecmisSiparisleriYukle() {

    gecmisSiparisIcerik.textContent =
        "Geçmiş siparişleriniz yükleniyor...";

    try {

        const cevap = await fetch(
            "/api/musteri/gecmis-siparisler"
        );

        const veri = await cevap.json();

        if (!cevap.ok || !veri.basarili) {

            throw new Error(
                veri.mesaj || "Siparişler yüklenemedi."
            );

        }

        const siparisler = veri.siparisler || [];

        gecmisSiparisIcerik.innerHTML = "";

        if (siparisler.length === 0) {

            gecmisSiparisIcerik.innerHTML = `
                <div class="gecmis-siparis-bos">
                    <span>☕</span>
                    <h3>Henüz siparişiniz bulunmuyor.</h3>
                    <p>İlk siparişinizi vermek için menümüzü keşfedin.</p>
                </div>
            `;

            return;

        }

        siparisler.forEach(function (siparis) {

            const siparisKarti =
                document.createElement("div");

            siparisKarti.className =
                "gecmis-siparis-kart";


            // SİPARİŞ BAŞLIĞI

            const baslik =
                document.createElement("div");

            baslik.className =
                "gecmis-siparis-baslik";


            const siparisNo =
                document.createElement("strong");

            siparisNo.textContent =
                siparis.siparis_no;


            const durum =
                document.createElement("span");

            durum.className =
                "gecmis-siparis-durum";

            durum.textContent =
                siparis.durum;


            baslik.appendChild(siparisNo);

            baslik.appendChild(durum);


            // SİPARİŞ BİLGİLERİ

            const bilgiler =
                document.createElement("div");

            bilgiler.className =
                "gecmis-siparis-bilgiler";

            bilgiler.textContent =
                `Masa ${siparis.masa_no} · ${siparis.olusturma_tarihi || ""} · ${fiyatYaz(siparis.toplam_tutar)}`;


            siparisKarti.appendChild(baslik);

            siparisKarti.appendChild(bilgiler);


            // SİPARİŞ ÜRÜNLERİ

            const urunAlani =
                document.createElement("div");

            urunAlani.className =
                "gecmis-siparis-urunler";


            (siparis.urunler || []).forEach(function (urun) {

                const urunKarti =
                    document.createElement("div");

                urunKarti.className =
                    "gecmis-siparis-urun";


                const urunBilgi =
                    document.createElement("div");

                urunBilgi.className =
                    "gecmis-siparis-urun-bilgi";


                const urunAdi =
                    document.createElement("strong");

                urunAdi.textContent =
                    urun.urun_adi;


                const urunDetay =
                    document.createElement("span");

                urunDetay.textContent =
                    `${urun.adet} adet · ${fiyatYaz(urun.ara_toplam)}`;


                urunBilgi.appendChild(urunAdi);

                urunBilgi.appendChild(urunDetay);


                // ÜRÜN SEÇENEKLERİ

                if (urun.secenekler && urun.secenekler.length) {

                    const secenekler =
                        document.createElement("small");

                    secenekler.textContent =
                        urun.secenekler.map(function (secenek) {
                            return secenek.grup_adi + ": " +
                                secenek.secenek_adi;
                        }).join(" · ");

                    urunBilgi.appendChild(secenekler);

                }


                urunKarti.appendChild(urunBilgi);


                // DAHA ÖNCE DEĞERLENDİRİLMİŞ ÜRÜN

                const urunId =
                    Number(urun.siparis_urun_id);

                if (urun.degerlendirildi) {

                    degerlendirilenUrunler.add(urunId);

                    const tamamlandi =
                        document.createElement("span");

                    tamamlandi.className =
                        "urun-degerlendirildi";

                    tamamlandi.textContent =
                        "✓ Değerlendirildi";

                    urunKarti.appendChild(tamamlandi);

                }

                // DEĞERLENDİRME BUTONU

                else if (urun.degerlendirebilir) {

                    const degerlendirButonu =
                        document.createElement("button");

                    degerlendirButonu.type = "button";

                    degerlendirButonu.className =
                        "gecmis-degerlendir-butonu";

                    degerlendirButonu.textContent =
                        "⭐ Bu Ürünü Değerlendir";

                    degerlendirButonu.addEventListener(
                        "click",
                        function () {

                            delete secilenPuanlar[urunId];

                            degerlendirmeFormlariniOlustur([
                                {
                                    siparis_urun_id: urunId,
                                    ad: urun.urun_adi
                                }
                            ]);

                            degerlendirmePenceresi
                                .classList.remove("gizli");
                                document.body.style.overflow = "hidden";

                        }
                    );

                    urunKarti.appendChild(degerlendirButonu);

                }

                else {

                    const bekliyor =
                        document.createElement("span");

                    bekliyor.className =
                        "degerlendirme-bekliyor";

                    bekliyor.textContent =
                        "Teslim edildiğinde değerlendirebilirsiniz.";

                    urunKarti.appendChild(bekliyor);

                }


                urunAlani.appendChild(urunKarti);

            });


            siparisKarti.appendChild(urunAlani);

            gecmisSiparisIcerik.appendChild(siparisKarti);

        });

    } catch (hata) {

        console.error(
            "Geçmiş sipariş yükleme hatası:",
            hata
        );

        gecmisSiparisIcerik.textContent =
            hata.message;

    }

}