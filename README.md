# Telegram PDF Translator Bot (EN/RU -> UZ)

Bu loyiha — Telegram bot bo‘lib, PDF fayllardan (10 MB gacha) ingliz va rus tillaridagi matnlarni o‘zbek tiliga tarjima qiladi.

Eslatma: OCR (skanerlangan PDFlar uchun) ishlashi uchun sizga quyidagilar kerak bo‘ladi:
- poppler (pdf2image uchun)
- tesseract (pytesseract uchun)
- kerakli tesseract tillari (rus/ingliz)

## Talablar (Ubuntu misolida)
sudo apt install -y poppler-utils tesseract-ocr tesseract-ocr-rus tesseract-ocr-eng
pip install -r requirements.txt

## Muhit o'zgaruvchilari
- TELEGRAM_TOKEN - Telegram bot token (required)
- TRANSLATOR_BACKEND - tarjima xizmati: `deepl` yoki `google` yoki `fallback` (default: deepl)
- DEEPL_API_KEY - agar `deepl` ishlatmoqchi bo'lsangiz
- LIBRETRANSLATE_URL - agar fallback sifatida LibreTranslate ishlatilsa (masalan https://libretranslate.de)

DeepL hozirda ayrim tillarni qo'llab-quvvatlamasligi mumkin (masalan, davlat til kodlari bilan cheklovlar mavjud). Agar DeepL Uzbekni qo‘llab-quvvatlamasa, boshqa tarjima xizmati konfiguratsiyasini ishlating (Google Cloud Translate yoki LibreTranslate).

## Qanday ishlaydi (qisqacha)
1. Foydalanuvchi PDF yuboradi (maks 10 MB).
2. Bot faylni yuklab olib, ichidagi matnni ajratib oladi (agar kerak bo‘lsa OCR).
3. Matn qismlarga bo‘linib, tarjima qilinadi.
4. Tarjima qilingan matndan yangi PDF yaratiladi va foydalanuvchiga yuboriladi.

## Ishga tushirish
1. Muhit o'zgaruvchilarini o‘rnatish:
export TELEGRAM_TOKEN="111111:AAAA..."
export TRANSLATOR_BACKEND="deepl"
export DEEPL_API_KEY="your_deepl_key"

2. Botni ishga tushurish:
python3 bot.py

## Maslahatlar va muammolar
- OCR uchun tesseract va poppler kerak. Ular tizimga o‘rnatilganiga ishonch hosil qiling.
- Tarjima xizmatlari pullik bo‘lishi mumkin. Trafik va xarajatlarni kuzatib boring.
- Agar fayllar juda murakkab formatda (jadval, rasmlar bilan) bo‘lsa, oddiy matn-qayta tiklash natijasi mukammal bo‘lmasligi mumkin.
- DeepL yoki Google Cloud Translate uchun rasmiy SDK yoki REST API dan foydalanish yaxshiroq barqarorlik beradi.

## Oshirish & takomillashtirish takliflari
- Layoutni saqlab qolish (jadval va formatni) uchun PDF-to-PDF tarkibni saqlaydigan xizmatlar yoki OCR + reflow vositalaridan foydalanish.
- Foydalanuvchidan manba tilni tanlash imkoniyati qo‘shish.
- Tarjima natijasini tekshirish va xatolarni tuzatish uchun interfaol tasdiqlash (inline keyboard) qo‘shish.
- Fayl hajmini va API limitlarini qat'iy tekshirish va parallellikni boshqarish.
