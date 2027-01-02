// ==========================================
// 1. EKRANLARI SEÇ
// ==========================================

const karsilamaEkrani = document.getElementById("karsilamaEkrani");
const kategoriEkrani = document.getElementById("kategoriEkrani");
const urunEkrani = document.getElementById("urunEkrani");
const sepetEkrani = document.getElementById("sepetEkrani");


// ==========================================
// 2. BUTONLARI VE ALANLARI SEÇ
// ==========================================

const menuKesfet = document.getElementById("menuKesfet");
const geriDon = document.getElementById("geriDon");

const seciliKategori = document.getElementById("seciliKategori");
const urunAlani = document.getElementById("urunAlani");

const sepetAc = document.getElementById("sepetAc");
const sepetGeriDon = document.getElementById("sepetGeriDon");

const sepetAdet = document.getElementById("sepetAdet");
const sepetListe = document.getElementById("sepetListe");
const sepetToplam = document.getElementById("sepetToplam");

const siparisiOnayla = document.getElementById("siparisiOnayla");

const fisOlustur = document.getElementById("fisOlustur");
const fisPenceresi = document.getElementById("fisPenceresi");
const fisKapat = document.getElementById("fisKapat");
const fisIcerik = document.getElementById("fisIcerik");
const fisYazdir = document.getElementById("fisYazdir");

const urunleriDegerlendir = document.getElementById("urunleriDegerlendir");

const degerlendirmePenceresi = document.getElementById("degerlendirmePenceresi");
const degerlendirmeKapat = document.getElementById("degerlendirmeKapat");
const degerlendirmeUrunleri = document.getElementById("degerlendirmeUrunleri");

const yorumlarPenceresi = document.getElementById("yorumlarPenceresi");
const yorumlarKapat = document.getElementById("yorumlarKapat");
const yorumlarUrunAdi = document.getElementById("yorumlarUrunAdi");
const yorumlarOrtalama = document.getElementById("yorumlarOrtalama");
const yorumlarIcerik = document.getElementById("yorumlarIcerik");

const urunSecenekPenceresi =
    document.getElementById("urunSecenekPenceresi");

const secenekKapat =
    document.getElementById("secenekKapat");

const secenekUrunAdi =
    document.getElementById("secenekUrunAdi");

const secenekUrunFiyati =
    document.getElementById("secenekUrunFiyati");

const urunSecenekIcerik =
    document.getElementById("urunSecenekIcerik");

const secenekToplamFiyat =
    document.getElementById("secenekToplamFiyat");

const secenekSepeteEkle =
    document.getElementById("secenekSepeteEkle");


const ilkKategoriButonu = document.querySelector(".kategori-kart");

const kategoriButonAlani = ilkKategoriButonu
    ? ilkKategoriButonu.parentElement
    : null;


// ==========================================
// 3. VERİLER
// ==========================================

let kategoriler = [];
let urunler = [];
let sepet = [];

let musteriAlerjenleri = [];
let alerjenTercihleriYuklendi = false;

let siparisNumarasi = null;
let onayliSiparis = null;
let siparisOnaylaniyor = false;

let secilenUrun = null;

let secilenPuanlar = {};
let degerlendirilenUrunler = new Set();

const masaNo = Number(window.MASA_NO);


// ==========================================
// 4. GÜVENLİ METİN
// ==========================================

function guvenliMetin(metin) {

    return String(metin ?? "").replace(/[&<>"']/g, function (karakter) {

        const karakterler = {
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        };

        return karakterler[karakter];

    });

}


// ==========================================
// 5. FİYAT BİÇİMLENDİRME
// ==========================================

function fiyatYaz(fiyat) {

    return Number(fiyat || 0).toLocaleString("tr-TR", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }) + " TL";

}


// ==========================================
// 6. MÜŞTERİNİN ALERJEN TERCİHLERİNİ GETİR
// ==========================================

async function musteriAlerjenleriniYukle() {

    try {

        const cevap = await fetch("/api/musteri/alerjenler");

        if (!cevap.ok) {
            throw new Error("Müşteri alerjen tercihleri alınamadı.");
        }

        const veri = await cevap.json();

        musteriAlerjenleri = veri.alerjenler || [];
        alerjenTercihleriYuklendi = true;

        console.log(
            "Müşterinin alerjen tercihleri:",
            musteriAlerjenleri
        );

    } catch (hata) {

        console.error("Alerjen yükleme hatası:", hata);

        musteriAlerjenleri = [];
        alerjenTercihleriYuklendi = false;

    }

}


// ==========================================
// 7. VERİTABANINDAN MENÜ VERİLERİNİ AL
// ==========================================

async function menuVerileriniYukle() {

    try {

        const cevap = await fetch("/api/menu/veriler", {
    cache: "no-store"
});

        if (!cevap.ok) {
            throw new Error("Menü verileri alınamadı.");
        }

        const veri = await cevap.json();

        kategoriler = veri.kategoriler || [];
        urunler = veri.urunler || [];

        // MÜŞTERİNİN ALERJEN TERCİHLERİNİ YÜKLE

        await musteriAlerjenleriniYukle();

        kategorileriGoster();

    } catch (hata) {

        console.error("Menü yükleme hatası:", hata);

        if (urunAlani) {
            urunAlani.textContent =
                "Menü yüklenemedi. Lütfen sayfayı yenileyin.";
        }

        if (kategoriButonAlani) {
            kategoriButonAlani.textContent =
                "Kategoriler yüklenemedi. Lütfen sayfayı yenileyin.";
        }

    }

}