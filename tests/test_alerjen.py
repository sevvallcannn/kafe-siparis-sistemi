from alerjen import alerjen_kontrol, uygun_urunleri_getir


def test_alerjisi_olan_urun_gizlenmeli():
    urun = {
        "ad": "Fındıklı Pasta",
        "alerjenler": ["fındık", "süt"]
    }

    sonuc = alerjen_kontrol(urun, ["fındık"])

    assert sonuc is False


def test_alerjisi_olmayan_urun_gosterilmeli():
    urun = {
        "ad": "Americano",
        "alerjenler": []
    }

    sonuc = alerjen_kontrol(urun, ["fındık"])

    assert sonuc is True


def test_birden_fazla_alerjen_kontrolu():
    urun = {
        "ad": "Çikolatalı Kek",
        "alerjenler": ["süt", "gluten"]
    }

    sonuc = alerjen_kontrol(urun, ["gluten", "fındık"])

    assert sonuc is False


def test_uygun_urunler_filtrelenmeli():
    urunler = [
        {"ad": "Latte", "alerjenler": ["süt"]},
        {"ad": "Americano", "alerjenler": []},
        {"ad": "Fındıklı Pasta", "alerjenler": ["fındık"]}
    ]

    sonuc = uygun_urunleri_getir(urunler, ["fındık"])

    assert len(sonuc) == 2
    assert sonuc[0]["ad"] == "Latte"
    assert sonuc[1]["ad"] == "Americano"


def test_musterinin_alerjisi_yoksa_tum_urunler_gosterilmeli():
    urunler = [
        {"ad": "Latte", "alerjenler": ["süt"]},
        {"ad": "Fındıklı Pasta", "alerjenler": ["fındık"]}
    ]

    sonuc = uygun_urunleri_getir(urunler, [])

    assert len(sonuc) == 2