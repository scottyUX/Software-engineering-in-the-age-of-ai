# Data Explorer MCP Sunucusu

Bu proje, açık kaynaklı mledoze/countries veri setini kullanan bir MCP sunucusudur. Ülke bilgilerini yapay zekâ araçlarına sunar.

## Gereksinimler

- Python 3.10 veya üzeri
- Node.js ve npm (MCP Inspector için)

## Kurulum

Starter klasöründe terminali açın ve çalıştırın:

    python3 -m pip install -r requirements.txt

## Sunucuyu çalıştırma

    python3 server.py

Sunucu STDIO bağlantısı üzerinden çalışır. Bir MCP istemcisi tarafından başlatılmalıdır.

## MCP Inspector ile bağlantı

MCP Inspector'ı başlatmak için:

    npx -y @modelcontextprotocol/inspector

Yeni bir sunucu eklerken şu ayarları kullanın:

- Transport: STDIO
- Command: Python çalıştırıcısının tam yolu
- Arguments: server.py
- Working directory: starter klasörünün tam yolu

Bağlantı kurulduktan sonra Tools sekmesini açın.

## Kullanılabilir araçlar

### search_countries(query, limit=5)

Ülkeleri yaygın veya resmi isimlerine göre arar.

Döndürülen bilgiler:
- Ülke adı
- Başkent
- Bölge
- Alt bölge

Limit 1 ile 50 arasında bir tam sayı olmalıdır.

Turkey araması Türkiye sonucunu da destekler.

### get_country_details(name)

Ülkeyi yaygın adı, resmi adı veya üç harfli cca3 koduyla bulur.

Döndürülen bilgiler:
- Yaygın ve resmi ülke adı
- Para birimleri ve sembolleri
- Konuşulan diller
- Sınır komşularının ülke kodları
- Bayrak SVG bağlantısı

Örnek: Turkey, Germany veya DEU.

## Hata yönetimi

İki araç da kullanıcı girdilerini doğrular. Boş veya geçersiz girdiler ve bulunamayan ülkeler için anlaşılır hata mesajları döndürür.

Veri seti yüklenirken HTTP hataları, zaman aşımı, bağlantı sorunları ve geçersiz JSON/veri formatları ele alınır.

Veri seti ilk istekte HTTPS üzerinden indirilir ve bellekte önbelleğe alınır.