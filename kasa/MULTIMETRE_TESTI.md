# Vade Mecum: multimetre test listesi

Devreyi lehimledikten sonra, kapağı kapatmadan önce sırayla yap. Bir adım tutmuyorsa durup ilerleme, önce onu bul.

Ayarlar: **DC V** (⎓), süreklilik (bip) ve direnç (Ω) konumları. Kırmızı uç artı, siyah uç eksi.

Bağlantılar (şema: `render/vademecum/kablolama.png`):
Pil + → TP4056 B+ · Pil − → TP4056 B− · TP4056 OUT+ → anahtar → MT3608 VIN+ · TP4056 OUT− → MT3608 VIN− ·
MT3608 VOUT+ → P1 VIN · MT3608 VOUT− → P1 GND

## A. Güç yokken (anahtar KAPALI, USB takılı değil, pil bağlı olabilir)

| # | Ölçüm | Olması gereken |
|---|-------|----------------|
| A1 | Pil + ↔ Pil − (süreklilik) | **Bip yok.** Sürekli bip = kısa devre, hiçbir şey bağlama |
| A2 | TP4056 B+ ↔ OUT+ | Bip (modülde birbirine bağlı) |
| A3 | TP4056 B− ↔ OUT− | Bip (koruma devresinden geçer) |
| A4 | TP4056 OUT+ ↔ MT3608 VIN+, anahtar KAPALI | **Bip yok** |
| A5 | Aynı ölçüm, anahtar AÇIK | **Bip var** (anahtar çalışıyor mu bu da kontrol) |
| A6 | TP4056 OUT− ↔ MT3608 VIN− | Bip |
| A7 | MT3608 VIN− ↔ VOUT− | Bip (çoğu modülde ortak eksi). Bip yoksa ikisini kabloyla birleştirmen gerekir |
| A8 | MT3608 VOUT+ ↔ P1 VIN ve VOUT− ↔ P1 GND | İkisi de bip |
| A9 | P1 VIN ↔ P1 GND (anahtar AÇIK, pil bağlı DEĞİL) | **Bip yok**, direnç yüzlerce Ω ve üstü. 0–10 Ω = kısa devre |
| A10 | P1 TX ve RX uçları | Hiçbir yere bağlı değil: öbür kablolarla bip yok |

## B. Pil

| # | Ölçüm | Olması gereken |
|---|-------|----------------|
| B1 | Pilin uçlarında DC V | **3,3–4,2 V**, kırmızı uç artıda **+** işaretli. 3,0 V altı ya da eksi işaret = kullanma |
| B2 | TP4056 B+ / B− uçlarında DC V | B1 ile aynı |
| B3 | TP4056 OUT+ / OUT− uçlarında DC V (anahtar kapalı) | B1 ile aynı. 0 V ise koruma devresi kesmiş: USB ile şarja tak, geri gelir |

## C. Anahtar ve MT3608 girişi

| # | Ölçüm | Olması gereken |
|---|-------|----------------|
| C1 | MT3608 VIN+ / VIN−, anahtar KAPALI | ≈ 0 V |
| C2 | Aynı ölçüm, anahtar AÇIK | Pil gerilimi (3,3–4,2 V) |
| C3 | Anahtarın kolu hangi yönde AÇIK? | C1 ve C2 sonucuna göre kolun hangi yönünün açık olduğunu not al |

## D. MT3608 çıkışını ayarla (karta bağlamadan önce, P1 fişi ÇIKIK)

1. Anahtarı aç, probları VOUT+ (kırmızı) ve VOUT− (siyah) uçlarına koy.
2. Trimpotu küçük bir tornavidayla yavaş yavaş çevir. Yönü modüle göre değişir; ölçümde ne yaptığına bak.
3. **5,0 V'a ayarla** (4,9–5,1 arası kabul). **5,5 V'u geçirme**: ekran kartı bozulur.
4. Anahtarı kapatıp aç: yine 5,0 V okumalı.

## E. P1 fişinde son kontrol (kartın P1'ine takmadan önce)

| # | Ölçüm | Olması gereken |
|---|-------|----------------|
| E1 | P1 fişinin VIN ve GND uçlarında, anahtar AÇIK | **+5,0 V**, kırmızı uç VIN'de. **Eksi gösteriyorsa kablolar ters, takma** |
| E2 | Fişteki pin sırası | Karttaki yazıya göre VIN, TX, RX, GND. Renklere değil yazıya güven |

## F. Karta bağlıyken (anahtar AÇIK, ekran çalışıyor)

| # | Ölçüm | Olması gereken |
|---|-------|----------------|
| F1 | P1 VIN / GND arasında | **4,8–5,1 V.** 4,5 V altına düşüyorsa pil zayıf ya da MT3608 yetersiz |
| F2 | Pil gerilimi | 3,3 V altına düşerse şarj et |
| F3 | İsteğe bağlı: pilin + hattına seri akım (mA konumu, kırmızı uç mA girişinde) | Ekran açık 100–250 mA. **Sürekli 500 mA üstü = sorun var**, hemen kapat |
| F4 | 5 dakika sonra TP4056 ve MT3608'e dokun | Ilık olmalı, yakıcı sıcak olmamalı |

## G. Şarj (anahtar KAPALI)

| # | Ölçüm | Olması gereken |
|---|-------|----------------|
| G1 | TP4056'ya USB-C tak, LED'e bak | Kırmızı = şarj oluyor, mavi/yeşil = doldu |
| G2 | Pil uçlarında DC V | 3,7 V'tan başlayıp artar, dolunca **4,15–4,20 V**. 4,25 V üstü = durdur |
| G3 | İsteğe bağlı: şarj akımı (seri, mA/A konumu) | En çok yaklaşık 1 A (modülün varsayılanı). Pil 1000 mAh altındaysa bana söyle |
| G4 | Şarj sırasında MT3608 VIN+ (anahtar KAPALI) | ≈ 0 V |

## H. PC'den kod yüklerken

Anahtar **KAPALI**, PC kablosu kartın kendi USB-C'sinde (kuyruk deliği). Yükleme bitince kabloyu çıkar, sonra anahtarı aç.

## Bir şey tutmazsa

- A1 bip veriyorsa: pil uçları kısa devre; en yakın lehim damlasını ara.
- A9 bip veriyorsa: VOUT+ ve VOUT− kabloları ya da P1 pinleri birbirine değiyor.
- C2'de 0 V: anahtar bozuk ya da lehim tutmamış.
- E1 eksi gösteriyorsa: VOUT+ ile VOUT− yer değiştirmiş.
- F1 düşük: trimpot ayarını D adımında tekrar kontrol et, sonra pili ölç.
