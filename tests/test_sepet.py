import pytest
from sepet import Sepet


def test_yeni_sepet_bos():
    sepet = Sepet()
    assert sepet.bos_mu()
    assert sepet.toplam() == 0


def test_urun_ekle():
    sepet = Sepet()
    sepet.ekle("Latte", 80, 2)
    assert not sepet.bos_mu()
    assert sepet.toplam() == 160


def test_ayni_urun_adedi_birlesir():
    sepet = Sepet()
    sepet.ekle("Latte", 80, 1)
    sepet.ekle("Latte", 80, 2)
    assert sepet.urun_sayisi() == 3
    assert sepet.toplam() == 240


def test_boy_farki_toplama_yansir():
    sepet = Sepet()
    sepet.ekle("Latte", 80, 1, boy="buyuk")
    assert sepet.toplam() == 100


def test_birden_fazla_urun_toplami():
    sepet = Sepet()
    sepet.ekle("Latte", 80, 1)
    sepet.ekle("Kek", 60, 2)
    assert sepet.toplam() == 200


def test_urun_cikar():
    sepet = Sepet()
    sepet.ekle("Latte", 80, 1)
    sepet.ekle("Kek", 60, 1)
    sepet.cikar("Latte")
    assert sepet.toplam() == 60


def test_olmayan_urunu_cikarma_hata_verir():
    sepet = Sepet()
    with pytest.raises(KeyError):
        sepet.cikar("Latte")


def test_toplamda_indirim():
    sepet = Sepet()
    sepet.ekle("Latte", 100, 2)
    assert sepet.toplam(indirim=10) == pytest.approx(180)


@pytest.mark.parametrize("adet", [0, -1])
def test_gecersiz_adet_hata_verir(adet):
    sepet = Sepet()
    with pytest.raises(ValueError):
        sepet.ekle("Latte", 80, adet)