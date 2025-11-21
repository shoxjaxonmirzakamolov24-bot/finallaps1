#!/usr/bin/env python3
import os
import io
import logging
import asyncio
from typing import List

from telegram import Update, File as TgFile
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, filters

# PDF/text processing
from pypdf import PdfReader
from pdf2image import convert_from_bytes
import pytesseract
from PIL import Image

# Translation (googletrans - no API key)
from googletrans import Translator
from langdetect import detect

# PDF generation
from fpdf import FPDF

# Networking / fallback
import requests

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Environment variables
TELEGRAM_TOKEN = os.getenv("8537929278:AAFQm8duqu6OzG_DmJAFIbEgxqrP_qRq4Os")
TRANSLATOR_BACKEND = os.getenv("TRANSLATOR_BACKEND", "google").lower()  # 'google' | 'deepl' | 'fallback'
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

# googletrans translator (single instance)
_google_translator = Translator()

# Helper: chunk text into smaller parts for translation APIs
def chunk_text(text: str, max_chars: int = 2000) -> List[str]:
    if len(text) <= max_chars:
        return [text]
    chunks = []
    start = 0
    while start < len(text):
        end = start + max_chars
        if end < len(text):
            sep = text.rfind("\n", start, end)
            if sep == -1:
                sep = text.rfind(" ", start, end)
            if sep == -1:
                sep = end
            end = sep
        chunks.append(text[start:end].strip())
        start = end
    return chunks

# Google translate backend (no API key needed)
def translate_with_google(text: str, target_lang: str = "uz") -> str:
    # googletrans may raise exceptions occasionally; caller should handle them
    if not text:
        return ""
    # googletrans works better with reasonably sized chunks
    parts = chunk_text(text, max_chars=2000)
    translated_parts = []
    for p in parts:
        res = _google_translator.translate(p, dest=target_lang)
        translated_parts.append(res.text)
    return "\n\n".join(translated_parts)

# Simple fallback using LibreTranslate (if you want local or other free endpoint)
def translate_fallback(text: str, target_lang: str = "uz") -> str:
    if not text:
        return ""
    url = os.getenv("LIBRETRANSLATE_URL", "https://libretranslate.de/translate")
    parts = chunk_text(text, max_chars=2000)
    translated = []
    for p in parts:
        resp = requests.post(url, json={"q": p, "source": "auto", "target": target_lang, "format": "text"}, timeout=30)
        resp.raise_for_status()
        translated.append(resp.json().get("translatedText", ""))
    return "\n\n".join(translated)

def translate_text(text: str, source_lang_hint: str = None, target_lang: str = "uz") -> str:
    try:
        if TRANSLATOR_BACKEND == "google":
            return translate_with_google(text, target_lang)
        else:
            # fallback behavior
            return translate_fallback(text, target_lang)
    except Exception as e:
        logger.exception("Translation backend failed: %s", e)
        raise

# Text extraction from PDF: try text-based first, then OCR if needed
def extract_text_from_pdf_bytes(pdf_bytes: bytes, ocr_language: str = "eng") -> str:
    text_parts: List[str] = []
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        for page in reader.pages:
            try:
                page_text = page.extract_text() or ""
            except Exception:
                page_text = ""
            if page_text and page_text.strip():
                text_parts.append(page_text)
    except Exception as e:
        logger.info("pypdf read failed: %s", e)

    combined = "\n".join(text_parts).strip()
    if combined:
        return combined

    # OCR fallback
    logger.info("No embedded text found — running OCR on pages (this requires poppler and tesseract).")
    images = convert_from_bytes(pdf_bytes)
    ocr_texts = []
    for i, img in enumerate(images):
        if img.mode != "RGB":
            img = img.convert("RGB")
        try:
            page_text = pytesseract.image_to_string(img, lang=ocr_language)
        except Exception as e:
            logger.warning("OCR failed on page %d: %s", i, e)
            page_text = ""
        ocr_texts.append(page_text)
    return "\n".join(ocr_texts).strip()

# Create a simple PDF from translated text
def create_pdf_from_text(text: str, title: str = "translated.pdf") -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    # try to add DejaVu for unicode support if available
    dejavu_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    if os.path.exists(dejavu_path):
        try:
            pdf.add_font("DejaVu", "", fname=dejavu_path, uni=True)
            pdf.set_font("DejaVu", size=12)
        except Exception:
            pdf.set_font("Arial", size=12)
    else:
        pdf.set_font("Arial", size=12)

    lines = []
    for paragraph in text.split("\n"):
        if not paragraph.strip():
            lines.append("")
            continue
        words = paragraph.split()
        line = ""
        for w in words:
            if len(line) + len(w) + 1 > 90:
                lines.append(line)
                line = w
            else:
                line = (line + " " + w).strip()
        if line:
            lines.append(line)
    for line in lines:
        pdf.multi_cell(0, 6, line)
    out = io.BytesIO()
    pdf.output(out)
    return out.getvalue()

# Bot handlers
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Salom! Ushbu bot PDF (10 MB gacha) fayllardan ingliz va rus tillaridagi matnlarni o'zbekchaga (Google Translate orqali) tarjima qiladi.\n\nIltimos, PDF fayl yuboring."
    )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Faylni PDF formatida yuboring. Maksimal hajm 10 MB. Faqat ingliz va rus tillari qo'llab-quvvatlanadi.")

async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    doc = msg.document
    if not doc:
        await msg.reply_text("Iltimos, PDF fayl yuboring.")
        return

    if doc.mime_type != "application/pdf" and not doc.file_name.lower().endswith(".pdf"):
        await msg.reply_text("Iltimos, faqat PDF formatidagi fayllarni yuboring.")
        return

    if doc.file_size and doc.file_size > MAX_FILE_SIZE:
        await msg.reply_text("Kechirasiz, fayl hajmi 10 MB dan katta bo'lmasligi kerak.")
        return

    await msg.reply_text("Faylingiz qabul qilindi. Faylni yuklab olinmoqda...")

    try:
        tgfile: TgFile = await context.bot.get_file(doc.file_id)
        bio = io.BytesIO()
        await tgfile.download_to_memory(out=bio)
        pdf_bytes = bio.getvalue()
    except Exception as e:
        logger.exception("Failed to download file")
        await msg.reply_text("Faylni yuklab olishda xatolik yuz berdi.")
        return

    await msg.reply_text("Matnni ajratib olish... (agar fayl skanerlangan bo'lsa, OCR ishlatiladi)")
    try:
        extracted = await asyncio.get_event_loop().run_in_executor(None, extract_text_from_pdf_bytes, pdf_bytes, "rus+eng")
    except Exception as e:
        logger.exception("Text extraction failed")
        await msg.reply_text("Matnni ajratib olishda xatolik yuz berdi.")
        return

    if not extracted or len(extracted.strip()) < 5:
        await msg.reply_text("Matn topilmadi yoki juda qisqa.")
        return

    try:
        detected = detect(extracted[:4000])
    except Exception:
        detected = "unknown"

    logger.info("Detected language: %s", detected)
    if detected not in ("ru", "en", "uz"):
        await msg.reply_text("Hozir faqat ingliz (en) va rus (ru) tillarini tarjima qilish qo'llab-quvvatlanadi. Topilgan til: %s" % detected)
        return

    await msg.reply_text(f"Topilgan til: {detected}. Tarjima boshlanmoqda...")

    chunks = chunk_text(extracted, max_chars=2000)
    translated_parts = []
    failed = False
    for i, ch in enumerate(chunks, start=1):
        await msg.reply_text(f"Tarjima: qism {i}/{len(chunks)}...")
        try:
            translated = await asyncio.get_event_loop().run_in_executor(None, translate_text, ch, detected, "uz")
            translated_parts.append(translated)
        except Exception as e:
            logger.exception("Translation failed")
            await msg.reply_text("Tarjima xizmatida xatolik yuz berdi: %s" % str(e))
            failed = True
            break

    if failed:
        return

    translated_full = "\n\n".join(translated_parts)
    await msg.reply_text("Tarjima tugadi. Yangi PDF yaratilmoqda...")

    try:
        out_pdf_bytes = await asyncio.get_event_loop().run_in_executor(None, create_pdf_from_text, translated_full, "translated.pdf")
    except Exception as e:
        logger.exception("PDF creation failed")
        await msg.reply_text("Tarjima qilingan matndan PDF yaratish vaqtida xatolik yuz berdi.")
        return

    out_bio = io.BytesIO(out_pdf_bytes)
    out_bio.name = "translated.pdf"
    out_bio.seek(0)
    await msg.reply_document(document=out_bio, filename="translated.pdf")
    await msg.reply_text("Tarjima qilingan PDF yuborildi. Foydalanishingiz uchun rahmat!")

def main():
    if not TELEGRAM_TOKEN:
        raise RuntimeError("Please set TELEGRAM_TOKEN environment variable.")
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(MessageHandler(filters.Document.ALL & (~filters.Document.IMAGE), handle_document))

    logger.info("Bot is starting...")
    app.run_polling()

if __name__ == "__main__":
    main()