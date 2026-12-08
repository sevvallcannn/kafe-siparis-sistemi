BOY_EKLERI = {"kucuk": 0, "orta": 10, "buyuk": 20}


def fiyat_hesapla(birim_fiyat, adet, boy="kucuk", indirim=0):
    if adet <= 0:
        raise ValueError("Adet en az 1 olmalı.")
    if indirim < 0 or indirim > 100:
        raise ValueError("İndirim 0 ile 100 arasında olmalı.")
    if boy not in BOY_EKLERI:
        raise ValueError(f"Geçersiz boy: {boy}")

    ara_toplam = (birim_fiyat + BOY_EKLERI[boy]) * adet
    return ara_toplam * (1 - indirim / 100)