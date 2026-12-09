def alerjen_kontrol(urun, musteri_alerjenleri):
    """
    Ürünün müşterinin alerjilerine uygun olup olmadığını kontrol eder.
    """

    urun_alerjenleri = set(urun["alerjenler"])
    musteri_alerjenleri = set(musteri_alerjenleri)

    return len(urun_alerjenleri.intersection(musteri_alerjenleri)) == 0


def uygun_urunleri_getir(urunler, musteri_alerjenleri):
    """
    Müşterinin alerjilerine uygun ürünleri listeler.
    """

    uygun_urunler = []

    for urun in urunler:
        if alerjen_kontrol(urun, musteri_alerjenleri):
            uygun_urunler.append(urun)

    return uygun_urunler