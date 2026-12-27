import os
import asyncio
import requests
from dotenv import load_dotenv
from telethon import TelegramClient, events
from google import genai

load_dotenv()

API_ID = int(os.getenv("TG_API_ID"))
API_HASH = os.getenv("TG_API_HASH")
BOT_TOKEN = os.getenv("BOT_TOKEN")
HEDEF_CHAT_ID = os.getenv("HEDEF_CHAT_ID")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

KANALLAR = ["https://t.me/smmmyeterliliksinavi", "https://t.me/SMMMNOTPAYLASIM", "https://t.me/sinavhazirlikcalisma"]
OZET_ARALIGI_SANIYE = 1800  # 30 dakika

client = TelegramClient("haber_oturumu", API_ID, API_HASH)
ai_client = genai.Client(api_key=GEMINI_API_KEY)
haber_havuzu = []

@client.on(events.NewMessage(chats=KANALLAR))
async def yeni_mesaj_yakala(event):
    metin = event.raw_text.strip()
    if len(metin) < 40:
        return
    kaynak = getattr(event.chat, "title", "Bilinmeyen Kanal")
    haber_havuzu.append(f"[{kaynak}]: {metin}")
    print(f"Havuza eklendi ({kaynak}) - Toplam: {len(haber_havuzu)}")

def telegram_gonder(mesaj: str):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    for parca in [mesaj[i:i+4000] for i in range(0, len(mesaj), 4000)]:
        requests.post(url, json={
            "chat_id": HEDEF_CHAT_ID,
            "text": parca,
            "disable_web_page_preview": True
        }, timeout=15)

async def periyodik_ozetleyici():
    while True:
        await asyncio.sleep(OZET_ARALIGI_SANIYE)
        if not haber_havuzu:
            continue
        toplu_metin = "\n\n---\n\n".join(haber_havuzu)
        haber_havuzu.clear()
        prompt = f"""
Aşağıdaki Telegram haber/duyuru mesajlarını analiz et.
Reklam, tekrar ve gürültüyü ele. Sadece önemli gelişmeleri Türkçe özetle:

• [Önem: Yüksek/Orta] **Başlık** (Kaynak)
  Tek cümlelik net özet.

Haberler:
{toplu_metin}
"""
        try:
            response = ai_client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
            ozet = response.text.strip() if response.text else "Özetlenecek önemli gelişme yok."
            telegram_gonder(f"📌 Son 30 Dakikanın Haber Özeti:\n\n{ozet}")
            print("Özet gönderildi.")
        except Exception as e:
            print(f"Hata: {e}")

async def main():
    await client.start()
    print("Telegram dinleyicisi başlatıldı...")
    asyncio.create_task(periyodik_ozetleyici())
    await client.run_until_disconnected()

if __name__ == "__main__":
    asyncio.run(main())