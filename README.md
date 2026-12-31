# MedAnketa · Telegram va Gemini

## Shu Mac’da ishga tushirish

Terminalda loyiha papkasiga o‘ting.

```sh
cd ~/Desktop/JDA_Telegram_Bot
cp -n .env.example .env
nano .env
```

`cp -n` mavjud faylni saqlaydi. .env ichidagi sozlamalarni .env.example bilan solishtiring.

```dotenv
BOT_TOKEN=
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.1-flash-lite
DB_PATH="~/Library/Application Support/JDA_Telegram_Bot"
```

BOT_TOKEN qiymatini [BotFather](https://t.me/BotFather) orqali, GEMINI_API_KEY qiymatini [Google AI Studio](https://aistudio.google.com/apikey) orqali oling. Haqiqiy sog‘liq ma’lumotlarini bepul xizmatga jo‘natmang. Avval [Google shartlarini](https://ai.google.dev/gemini-api/terms) va loyihangizning billing holatini tekshiring. Bot tarifni tekshira olmaydi. API so‘rovlari pullik bo‘lishi mumkin. Sinovda uydirma javoblardan foydalaning.

Nano ichida Ctrl+O, Enter, Ctrl+X bilan saqlang va chiqing.

```sh
chmod 600 .env
python3 bot.py
```

Yoki Start.command faylini ikki marta bosing. .env mavjud bo‘lmasa, u token va kalitni so‘raydi. Bitta nusxa yetadi. Telegram’da botning shaxsiy chatiga /start yuboring. Terminalni ochiq qoldiring. To‘xtatish uchun Ctrl+C bosing.

## Bot qanday ishlaydi

18 yoshdan boshlab rus yoki qozoq tilida foydalanish mumkin. AI so‘rovi oxirida alohida tasdiqlanadi. Shaxsiy xulosa, qabulga tayyorlanish tavsiyalari va shifokorga savollarni Gemini yozadi. Bu tibbiy maslahat yoki tashxis emas. Bot favqulodda holatlar uchun oldindan yozilgan ogohlantirishlarni ham ko‘rsatadi. AI javob bermasa anketa saqlanadi va qayta urinish mumkin. Guruh hisoboti yo‘q.

Telegram va mahalliy PostgreSQL foydalanuvchi javoblarini qayta ishlaydi. Gemini’ga javob berilgan sog‘liq, ovqatlanish va jins savollari yuboriladi. Telegram ID, aniq yosh, 10-banddagi oilaviy ma’lumotlar yuborilmaydi. Javoblarning o‘zi ham maxfiy bo‘lishi mumkin. .env faylini ulashmang.

- /start yoki /language joriy qoralamani o‘chirib yangi anketa ochadi.
- /resume qoralamani qayta ochadi.
- /last oxirgi saqlangan natijani ko‘rsatadi.
- /cancel faqat qoralamani o‘chiradi.
- /delete lokal profil va anketalarni darhol o‘chiradi. Telegram va Google yozuvlariga ta’sir qilmaydi.

Bot ishga tushganda va ishlash davomida 30 daqiqa ishlatilmagan qoralamalarni va 30 kundan oshgan natijalarni o‘chiradi. Diskdagi baza alohida shifrlanmagan.

## Lokal PostgreSQL

DB_PATH PostgreSQL socket papkasidir. Standart qiymatni qoldiring. Bot shu papkada PostgreSQL 17 ni ishga tushiradi va migratsiyalarni qo‘llaydi. jda_bot bazasi, jda_app roli, 55432 port va peer autentifikatsiyasi avvalgidek ishlaydi. Boshqa socket papkasini ko‘rsatsangiz, mos server oldindan ishlab turishi kerak. Eski DB_HOST va boshqa DB_* sozlamalari o‘qilmaydi. Muhit o‘zgaruvchilari .env dan ustun.

Shu Mac’da Python 3.13 va paketlar tayyor. Boshqa Mac’da PostgreSQL 17 (/Library/PostgreSQL/17/bin) va Python 3.10+ kerak. Paketlar uchun `python3 -m pip install -r requirements.txt` ishlating.

## Test

`python3 -m unittest -v` tarmoqsiz ishlaydi. Standart server yoqilgan bo‘lsa, `JDA_DB_TEST=1 python3 -m unittest -v` PostgreSQL testlarini ham bajaradi. Testlar Gemini va Telegram javoblarini simulyatsiya qiladi.

## Server

Linux va Docker uchun [DEPLOY.md](DEPLOY.md) qo‘llanmasidan foydalaning.

Mavjud PostgreSQL 17 bilan Ubuntu server uchun [UBUNTU.md](UBUNTU.md) yo‘riqnomasini tanlang.
