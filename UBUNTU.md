# Ubuntu 24.04 · PostgreSQL 17/main · systemd

Bu usul mavjud PostgreSQL serveridan foydalanadi. Docker kerak emas. Bitta bot nusxasini ishlating. Mac’dagi ma’lumotlar ko‘chmaydi.

1. Mac’da kodni GitHub’ga yuboring. Serverda deploy foydalanuvchisi bilan /srv/jda-tg-bot papkasiga o‘ting. Agar loyiha klonlangan bo‘lsa, `git status -sb` va `git pull --ff-only origin main` bajaring. Mahalliy o‘zgarishlar bo‘lsa, oldin ularni tekshiring. Bo‘sh papka bo‘lsa, `git clone git@github.com:aribzhan-dev/jda-tg-bot.git .` ishlating.
2. `bash deploy/ubuntu.sh check` tizim foydalanuvchisi, guruh, xizmat, baza, rol va peer autentifikatsiya qoidalarini tekshiradi. Bu bosqich obyekt yaratmaydi. Xatolik bo‘lsa, keyingi bosqichga o‘tmang. Python venv yetishmasa, avval `apt-get -s install python3.12-venv` orqali rejalangan o‘zgarishlarni ko‘ring.
3. `bash deploy/ubuntu.sh prepare` virtual muhitni, jda_app Linux foydalanuvchisini, shu nomli cheklangan PostgreSQL rolini va jda_bot bazasini yaratadi. PostgreSQL 17 mahalliy socket orqali ushbu tizim foydalanuvchisini tekshiradi. Parol kerak emas. Mavjud peer sozlamasi mos kelmasa, skript to‘xtaydi. U pg_hba.conf yoki boshqa bazalarni o‘zgartirmaydi. Qisman bajarilgan bosqichni takrorlashdan oldin xatoni tekshiring.
4. `sudo nano /etc/jda-tg-bot.env` orqali BOT_TOKEN va GEMINI_API_KEY qiymatlarini yozing. GEMINI_MODEL tayyor. Tokenlarni chatga yoki Git’ga yubormang. Fayl root foydalanuvchisiga tegishli. DB_PATH va port systemd unit ichida. Mac’da shu token bilan ishlayotgan botni to‘xtating.
5. `bash deploy/ubuntu.sh start` jda_bot migratsiyalarini bajaradi, unit faylni tekshiradi va faqat jda-tg-bot xizmatini yoqadi. daemon-reload unit ta’riflarini qayta yuklaydi. PostgreSQL, Nginx va boshqa loyihalar qayta ishga tushirilmaydi. Bot polling ishlatadi, kiruvchi port ochilmaydi.

## Tekshirish va to‘xtatish

```bash
sudo systemctl status jda-tg-bot --no-pager
sudo journalctl -u jda-tg-bot -n 25 --no-pager
```

Telegram’da /start yuboring. Dastlab sun’iy javoblar bilan tekshiring. Xizmatni o‘chirish uchun `sudo systemctl disable --now jda-tg-bot` bajaring. Baza o‘chmaydi. Qayta yoqish uchun `sudo systemctl enable --now jda-tg-bot` bajaring. Token o‘zgarsa, faqat `sudo systemctl restart jda-tg-bot` kerak.

Bot jarayoni 160 MiB va 35% CPU bilan cheklangan. Umumiy PostgreSQL sarfi bu limitga kirmaydi. Rolga ko‘pi bilan 4 ta ulanish beriladi. Mavjud PostgreSQL zaxiralash siyosatida yangi baza va uning maxfiy ma’lumotlari hisobga olinganini tekshiring.
