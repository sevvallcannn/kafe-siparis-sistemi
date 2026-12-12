from alerjen import uygun_urunleri_getir

GECERLI_ALERJENLER = frozenset({
    "gluten", "sut", "yumurta", "fistik", "findik", "badem", "soya", "susam",
})

_TR_ASCII = str.maketrans("çğıöşüÇĞİÖŞÜI", "cgiosucgiosui")


def _normallestir(ad):
    return ad.translate(_TR_ASCII).strip().lower()


def musteri_alerjenlerini_al(girdi):
    if isinstance(girdi, str):
        girdi = girdi.split(",")
    sonuc = set()
    for ad in girdi:
        ad = _normallestir(ad)
        if not ad:
            continue
        if ad not in GECERLI_ALERJENLER:
            raise ValueError(f"Bilinmeyen alerjen: {ad}")
        sonuc.add(ad)
    return sorted(sonuc)


def musteri_icin_menu(urunler, girdi):
    return uygun_urunleri_getir(urunler, musteri_alerjenlerini_al(girdi))