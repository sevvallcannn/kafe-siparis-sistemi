BOY_EKLERI = {"kucuk": 0, "orta": 10, "buyuk": 20}
EK_MALZEMELER = {
    "ekstra_shot": 15,
    "sut_badem": 10,
    "sut_yulaf": 10,
    "surup": 5,
}


def fiyat_hesapla(birim_fiyat, adet, boy="kucuk", indirim=0, ekler=None):
    ekler = ekler or []
    if adet <= 0:
        raise ValueError("Adet en az 1 olmalı.")
    if indirim < 0 or indirim > 100:
        raise ValueError("İndirim 0 ile 100 arasında olmalı.")
    if boy not in BOY_EKLERI:
        raise ValueError(f"Geçersiz boy: {boy}")
    for ek in ekler:
        if ek not in EK_MALZEMELER:
            raise ValueError(f"Geçersiz ek malzeme: {ek}")

    ek_toplam = sum(EK_MALZEMELER[ek] for ek in ekler)
    ara_toplam = (birim_fiyat + BOY_EKLERI[boy] + ek_toplam) * adet
    return ara_toplam * (1 - indirim / 100)