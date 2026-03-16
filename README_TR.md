# Sinyal - Crypto Signal Bot

Otomatik Kripto para al/sat sinyalleri üreten FastAPI tabanlı bir bot uygulaması.

## 🔧 Yapılan Düzeltmeler

### Hata Çözümleri:
1. **✅ Package Yapısı Sorunu Çözüldü**
   - `backend/__init__.py` ve `backend/bot/__init__.py` dosyaları oluşturuldu
   - Python modüllerinin doğru şekilde import edilmesini sağladı

2. **✅ Veritabanı Yolu Sorunu Çözüldü**
   - `database.py` güncelledi - mutlak yol kullanıyor
   - Farklı dizinlerden çalıştırıldığında hata ayağına basılmıyor

3. **✅ Ortam Değişkenleri Ayarlandı**
   - `.env` dosyası oluşturuldu
   - Telegram bot ve Binance API konfigürasyonu için hazır

4. **✅ Tüm Bağımlılıklar Yüklendi**
   - FastAPI, SQLAlchemy, CCXT, Pandas, ve diğer paketzler başarıyla kuruldu

## 🚀 Başlatılacak Şekiller

### Windows üzerinde:
```bash
# Hızlı başlat (run.bat dosyasını çift tıkla)
run.bat

# Veya manuel olarak:
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001 --reload
```

### Terminal üzerinde:
```bash
cd c:\Users\WARP\Desktop\Sinyal
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001 --reload
```

## 🌐 Web Arayüzüne Erişim

Uygulama başladıktan sonra tarayıcınızda açın:
```
http://127.0.0.1:8001
```

## ⚙️ Konfigürasyon

`.env` dosyasını açarak Telegram bot bilgilerini ayarlayın:

```env
TELEGRAM_TOKEN=your_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
BINANCE_API_KEY=your_api_key_here
BINANCE_API_SECRET=your_api_secret_here
```

## 📊 API Endpoints

- `GET /api/status` - Bot durumu ve sinyal istatistikleri
- `GET /api/settings` - Ayarları getir
- `POST /api/settings` - Ayarları kaydet  
- `GET /api/signals` - Alınan tüm sinyalleri listele
- `GET /api/logs` - Sistem loglarını göster
- `GET /api/chart/{symbol}` - Grafik verilerini getir

## 📁 Proje Yapısı

```
Sinyal/
├── backend/
│   ├── __init__.py          # Package marker 📍
│   ├── main.py              # FastAPI uygulaması
│   ├── database.py          # SQLA lchemy konfigürasyonu
│   ├── models.py            # Veritabanı modelleri
│   └── bot/
│       ├── __init__.py      # Package marker 📍
│       ├── scanner.py       # Market tarama motoru
│       ├── binance_api.py   # Binance API istemcisi
│       ├── indicators.py    # Teknik analiz göstergeleri
│       ├── telegram_bot.py  # Telegram bildirimleri
│       └── logger.py        # Sistem logging
├── frontend/                # Web arayüzü
│   ├── index.html
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── app.js
├── data/
│   └── db.sqlite3           # SQLite Veritabanı
├── .env                     # Ortam değişkenleri 📍
├── run.bat                  # Windows başlatma scripti 📍
├── requirements.txt         # Python bağımlılıkları
└── README.md
```

📍 = Bu oturumda eklenmiş/düzeltilmiş dosyalar

## ✅ Durum

Uygulama başarıyla çalışmaya başladı:
- ✅ API Sunucusu çalışıyor
- ✅ Veritabanı bağlantısı aktif
- ✅ Frontend server çalışıyor
- ✅ Bot scanner başlatmaya hazır
- ⚠️ Binance API: Bağlantı için API anahtarı gerekli

## 📝 Sonraki Adımlar

1. `.env` dosyasında Telegram bot bilgilerini girin
2. Binance API anahtarını ayarlayın (opsiyonel)
3. Web arayüzünde "Settings" sekmesinden ayarları yapılandırın
4. "Dashboard" sekmesinde scanner durumunu monitör edin

## 🔍 Sorun Giderme

**"Port zaten kullanımda" hatası:**
- Port 8000 yerine 8001 veya başka bir port kullanın:
  ```bash
  python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001
  ```

**"Binance API bağlantı hatası":**
- Normal - bu sinyalin API anahtarı olmadığını gösterir
- API anahtarını `.env`'ye ekleyip yapılandırın

**"İzin Reddedildi" hatası:**
- Windows Defender Güvenlik Duvarı VS Code'u engelliyorsa
- Güvenlik Duvarında VS Code'u (veya Python'u) beyaz listeye ekleyin

## 📞 Destek

Daha fazla yardım için logs sekmesinden sistem loglarını kontrol edin.
