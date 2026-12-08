import pytest
from fiyat import fiyat_hesapla


def test_tek_kucuk_urun():
    assert fiyat_hesapla(50, 1) == 50


def test_adet_ile_carpma():
    assert fiyat_hesapla(50, 3) == 150


@pytest.mark.parametrize("boy, beklenen", [
    ("kucuk", 50),
    ("orta", 60),
    ("buyuk", 70),
])
def test_boy_farki(boy, beklenen):
    assert fiyat_hesapla(50, 1, boy=boy) == beklenen


def test_indirim():
    assert fiyat_hesapla(100, 2, indirim=10) == pytest.approx(180)


@pytest.mark.parametrize("indirim, beklenen", [(0, 100), (100, 0)])
def test_indirim_sinirlari(indirim, beklenen):
    assert fiyat_hesapla(100, 1, indirim=indirim) == pytest.approx(beklenen)


@pytest.mark.parametrize("adet", [0, -1])
def test_gecersiz_adet(adet):
    with pytest.raises(ValueError):
        fiyat_hesapla(50, adet)


@pytest.mark.parametrize("indirim", [-1, 101])
def test_gecersiz_indirim(indirim):
    with pytest.raises(ValueError):
        fiyat_hesapla(50, 1, indirim=indirim)


def test_gecersiz_boy():
    with pytest.raises(ValueError):
        fiyat_hesapla(50, 1, boy="dev")