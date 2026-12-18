# API Tatsugi Platform

## Авторизация
- `POST /auth/login` — вход (phone, password)
- `POST /auth/register` — регистрация (phone, password, role, full_name)

## Федерация
- `GET /federation/dashboard` — дашборд
- `GET /federation/clubs` — список клубов
- `POST /federation/invite-club` — пригласить клуб
- `GET /federation/bonus-log` — история бонусов
- `POST /federation/spend` — потратить бонусы

## Клуб
- `GET /club/dashboard` — дашборд
- `GET /club/athletes` — список спортсменов
- `POST /club/athletes/add` — добавить спортсмена
- `POST /club/athletes/import` — импорт CSV
- `GET /club/coaches` — список тренеров

## Тренер
- `GET /coach/dashboard` — дашборд с QR-кодом
- `GET /coach/qr` — PNG QR-код

## Магазин
- `GET /shop/` — каталог
- `POST /shop/order` — создать заказ
- `GET /shop/order/<id>` — статус заказа
- `GET /shop/t/<code>` — реферальная ссылка тренера
