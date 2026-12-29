import pytest
from musteri_alerjen import (
    GECERLI_ALERJENLER,
    musteri_alerjenlerini_al,
    musteri_icin_menu,
)

URUNLER = [
    {"ad": "Latte", "alerjenler": ["sut"]},
    {"ad": "Americano", "alerjenler": []},
    {"ad": "Cheesecake", "alerjenler": ["sut", "gluten", "yumurta"]},
    {"ad": "Findikli Kurabiye", "alerjenler": ["gluten", "findik"]},
]


def test_bos_girdi_alerji_yok():
    assert musteri_alerjenlerini_al([]) == []
    assert musteri_alerjenlerini_al("") == []


def test_tek_alerjen():
    assert musteri_alerjenlerini_al(["sut"]) == ["sut"]


def test_virgullu_metin_kabul_edilir():
    assert musteri_alerjenlerini_al("sut, findik") == ["findik", "sut"]


@pytest.mark.parametrize("girdi, beklenen", [
    (["Süt"], ["sut"]),
    (["FINDIK"], ["findik"]),
    (["  yumurta  "], ["yumurta"]),
    (["Fıstık"], ["fistik"]),
    (["Fındık"], ["findik"]),
])
def test_yazim_duzeltilir(girdi, beklenen):
    assert musteri_alerjenlerini_al(girdi) == beklenen


def test_tekrar_eden_alerjen_tek_sayilir():
    assert musteri_alerjenlerini_al(["sut", "Süt", "sut"]) == ["sut"]


def test_sirali_dondurur():
    sonuc = musteri_alerjenlerini_al(["yumurta", "gluten", "sut"])
    assert sonuc == ["gluten", "sut", "yumurta"]


@pytest.mark.parametrize("gecersiz", ["ejderha", "kum", ["sut", "ejderha"]])
def test_bilinmeyen_alerjen_hata_verir(gecersiz):
    with pytest.raises(ValueError):
        musteri_alerjenlerini_al(gecersiz)


def test_gecerli_alerjen_listesi():
    assert {"sut", "gluten", "findik"} <= GECERLI_ALERJENLER


def test_menu_sut_alerjisi():
    menu = musteri_icin_menu(URUNLER, ["Süt"])
    assert [u["ad"] for u in menu] == ["Americano", "Findikli Kurabiye"]


def test_menu_alerji_yoksa_hepsi_gelir():
    assert musteri_icin_menu(URUNLER, []) == URUNLER


def test_menu_birden_fazla_alerji():
    menu = musteri_icin_menu(URUNLER, "sut, findik")
    assert [u["ad"] for u in menu] == ["Americano"]


def test_menu_gecersiz_alerjen_hata_verir():
    with pytest.raises(ValueError):
        musteri_icin_menu(URUNLER, ["ejderha"])