import pytest
from fiyat import fiyat_hesapla


def test_ek_yoksa_fiyat_degismez():
    assert fiyat_hesapla(50, 1, ekler=[]) == 50


@pytest.mark.parametrize("ek, beklenen", [
    ("ekstra_shot", 65),
    ("sut_badem", 60),
    ("sut_yulaf", 60),
    ("surup", 55),
])
def test_tek_ek_fiyati(ek, beklenen):
    assert fiyat_hesapla(50, 1, ekler=[ek]) == beklenen


def test_birden_fazla_ek():
    assert fiyat_hesapla(50, 1, ekler=["ekstra_shot", "surup"]) == 70


def test_ek_adetle_carpilir():
    assert fiyat_hesapla(50, 2, ekler=["ekstra_shot"]) == 130


def test_boy_ve_ek_birlikte():
    assert fiyat_hesapla(50, 1, boy="buyuk", ekler=["ekstra_shot"]) == 85


def test_ek_ve_indirim():
    sonuc = fiyat_hesapla(100, 1, ekler=["ekstra_shot"], indirim=10)
    assert sonuc == pytest.approx(103.5)


def test_ayni_ek_iki_kez():
    assert fiyat_hesapla(50, 1, ekler=["ekstra_shot", "ekstra_shot"]) == 80


def test_gecersiz_ek_hata_verir():
    with pytest.raises(ValueError):
        fiyat_hesapla(50, 1, ekler=["ejderha_tozu"])