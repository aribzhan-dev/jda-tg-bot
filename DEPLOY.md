# Linux serverga o‘rnatish

Docker Engine hamda Docker Compose v2 kerak. Yangi PostgreSQL 17 bazasi ochiladi. Mac’dagi foydalanuvchilar va javoblar ko‘chmaydi. Bot long polling ishlatadi. Nginx, domen, firewall yoki host PostgreSQL sozlamalarini o‘zgartirish shart emas. Telegram va Gemini uchun tashqariga HTTPS ishlashi kerak.

## Avval tekshiring

Server terminalida quyidagilarni bajaring.

```sh
docker context show
docker compose version
docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'
docker stats --no-stream
free -h
df -h
```

Docker aynan kerakli serverga ulanganini tekshiring. Ishlayotgan servislar, yuklama va bo‘sh diskni ko‘ring. Botga 160 MiB RAM va 0.35 CPU, PostgreSQL’ga 256 MiB va 0.5 CPU limit berilgan. Docker build, image, ma’lumotlar va backup uchun qo‘shimcha resurs kerak. Joy yoki RAM kam bo‘lsa, install buyrug‘ini bajarmang. Docker o‘rnatilmagan bo‘lsa, boshqa loyihalar ishlayotgan serverda uni shoshilib o‘rnatmang.

## Birinchi marta

Mac’da shu token bilan ishlayotgan botni Ctrl+C orqali to‘xtating. Serverda alohida yangi papkaga klonlang. REPO_URL o‘rniga o‘z repozitoriy manzilingizni yozing.

```sh
git clone REPO_URL jda-anketa
cd jda-anketa
umask 077
cp -n deploy/server.env.example .env.server
nano .env.server
```

BOT_TOKEN va GEMINI_API_KEY ni kiriting. GEMINI_MODEL tayyor. DB_PATH konteyner ichida belgilanadi. Bu faylni Git’ga qo‘shmang. Nano’da Ctrl+O, Enter, Ctrl+X.

```sh
sh server.sh install
sh server.sh status
sh server.sh logs
```

Bot va db ishlayotganini, db healthy ekanini tekshiring. Telegram’da /start yuboring. Sinovda uydirma ma’lumot ishlating. Telegram HTTP 409 chiqsa, ayni token bilan ishlayotgan boshqa nusxani aniqlang. Hech kimning webhook sozlamasini avtomatik o‘zgartirmang.

## Boshqarish

Faqat shu checkout ichida ishlating. install bir martalik. Bir xil nomli konteyner, volume, network yoki image topilsa o‘rnatish to‘xtaydi. Qisman o‘rnatilgan bo‘lsa, avval status va logs ni ko‘ring. Boshqa loyihalar uchun umumiy Docker restart yoki prune ishlatmang.

- `sh server.sh stop` faqat shu bot va bazani to‘xtatadi. Volume qoladi.
- `sh server.sh start` avvalgi konteynerlarni qayta yoqadi.
- `sh server.sh backup` mahalliy backups/ papkasiga maxfiy dump yozadi. U shifrlanmagan. Himoyalangan joyda saqlang va saqlash muddatini boshqaring.
- `sh server.sh logs` oxirgi loglarni ko‘rsatadi. Ulashishdan avval maxfiy ma’lumotlarni tekshiring.

Baza tarmoqqa ulanmaydi. jda-anketa_pgdata volume ichida ma’lumot saqlanadi. Bot alohida socket orqali jda_app roli bilan ulanadi. Host porti ochilmaydi. Docker administratorlari token va bazaga kira oladi. .env.server ni faqat ishonchli foydalanuvchi o‘qisin.
