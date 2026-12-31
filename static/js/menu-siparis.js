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