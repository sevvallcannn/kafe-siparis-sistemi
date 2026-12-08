# ☕ Kafe Sipariş Sistemi

QR kod tabanlı dijital kafe sipariş ve yönetim sistemi.
Afyon Kocatepe Üniversitesi Yazılım Mühendisliği, **Yazılım Kalite Güvencesi ve Testi** dersi projesidir.

## 🎯 Proje Hakkında

Müşteriler masadaki QR kodu okutarak menüye ulaşır, ürünleri seçip özelleştirir ve sipariş verir.
Barista siparişleri ekrandan takip eder, yönetici ise ürünleri ve alerjen bilgilerini yönetir.

### Özellikler

- [x] Fiyat hesaplama (boy farkı, yüzde indirim, hatalı giriş kontrolü)
- [ ] QR kod ile menüye erişim
- [ ] Sepet ve sipariş işlemleri
- [ ] Ürün özelleştirme
- [ ] Barista sipariş ekranı
- [ ] Sipariş durumu takibi
- [ ] Alerjen kontrolü ve ürün filtreleme
- [ ] Yönetici paneli
- [ ] Mobil uyumlu tasarım

## 🛠️ Kullanılan Teknolojiler

- **Python** ve **Flask** (uygulama)
- **pytest** (birim testleri)
- **Ruff** (statik kod analizi)
- **Git & GitHub** (sürüm kontrolü, Projects ile görev takibi)

## 🚀 Kurulum

```bash
git clone https://github.com/sevvallcannn/kafe-siparis-sistemi.git
cd kafe-siparis-sistemi
python -m pip install flask pytest ruff
```

## 🧪 Testleri Çalıştırma

```bash
pytest        # birim testleri
ruff check .  # kod kalitesi kontrolü
```

## 📁 Proje Yapısı

```
kafe-siparis-sistemi/
├── fiyat.py            # fiyat hesaplama modülü
├── tests/
│   └── test_fiyat.py   # fiyat testleri
├── index.html
├── pytest.ini
└── README.md
```

## 🔄 Çalışma Yöntemi

- Görevler GitHub Projects panosunda issue olarak takip edilir.
- Her görev için ayrı bir dal açılır, değişiklikler Pull Request ile gönderilir.
- PR'lar ekip arkadaşı tarafından incelendikten (code review) sonra `main` dalına birleştirilir.
- Kod yazılmadan önce testler yazılır (TDD: önce test, sonra kod).

## 👥 Ekip

- İklimya Bulut
- Şevval Can