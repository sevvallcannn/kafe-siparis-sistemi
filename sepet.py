from fiyat import fiyat_hesapla


class Sepet:
    def __init__(self):
        self._urunler = {}

    def ekle(self, ad, birim_fiyat, adet, boy="kucuk"):
        if adet <= 0:
            raise ValueError("Adet en az 1 olmalı.")
        anahtar = (ad, boy)
        if anahtar in self._urunler:
            self._urunler[anahtar]["adet"] += adet
        else:
            self._urunler[anahtar] = {"birim_fiyat": birim_fiyat, "adet": adet}

    def cikar(self, ad):
        silinecekler = [k for k in self._urunler if k[0] == ad]
        if not silinecekler:
            raise KeyError(f"Sepette ürün yok: {ad}")
        for anahtar in silinecekler:
            del self._urunler[anahtar]

    def bos_mu(self):
        return not self._urunler

    def urun_sayisi(self):
        return sum(u["adet"] for u in self._urunler.values())

    def toplam(self, indirim=0):
        if indirim < 0 or indirim > 100:
            raise ValueError("İndirim 0 ile 100 arasında olmalı.")
        ara_toplam = sum(
            fiyat_hesapla(u["birim_fiyat"], u["adet"], boy=anahtar[1])
            for anahtar, u in self._urunler.items()
        )
        return ara_toplam * (1 - indirim / 100)