#!/usr/bin/env python3
import sys
import urllib.parse
import phonenumbers
from phonenumbers import geocoder, carrier, timezone

if len(sys.argv) < 2:
    print("Использование: python3 ru_osint.py +79991234567 [никнейм]")
    sys.exit(1)

raw = sys.argv[1]
nick = sys.argv[2].lstrip("@") if len(sys.argv) > 2 else None

try:
    num = phonenumbers.parse(raw, "RU")
except Exception as e:
    print(f"Ошибка формата номера: {e}")
    sys.exit(1)

e164 = phonenumbers.format_number(num, phonenumbers.PhoneNumberFormat.E164)
nat = phonenumbers.format_number(num, phonenumbers.PhoneNumberFormat.NATIONAL)
intl = phonenumbers.format_number(num, phonenumbers.PhoneNumberFormat.INTERNATIONAL)
digits = e164.lstrip("+")
eight_fmt = "8" + digits[1:] if digits.startswith("7") else digits

print("\n=== БАЗОВАЯ ИНФОРМАЦИЯ ===")
print(f"Валидный номер: {'Да' if phonenumbers.is_valid_number(num) else 'Нет'}")
print(f"Регион / Страна: {geocoder.description_for_number(num, 'ru') or 'Не определено'}")
print(f"Исходный оператор: {carrier.name_for_number(num, 'ru') or 'Не определено'}")
print(f"Часовой пояс: {', '.join(timezone.time_zones_for_number(num))}")

base_dork = f'"{e164}" OR "{eight_fmt}" OR "{nat}" OR "{intl}"'
tt_dork = f'site:tiktok.com ({base_dork})'
max_dork = f'(site:max.ru OR "мессенджер max" OR "мах") ({base_dork})'

h = "https://"
print("\n=== ОТКРЫТЫЙ ПОИСК ПО НОМЕРУ (ЯНДЕКС / GOOGLE DORKS) ===")
print(f"Общий (Яндекс): {h}yandex.ru/search/?text={urllib.parse.quote(base_dork)}")
print(f"Общий (Google): {h}https://google.com{urllib.parse.quote(base_dork)}")
print(f"TikTok упоминания: {h}https://google.com{urllib.parse.quote(tt_dork)}")
print(f"Max упоминания: {h}yandex.ru/search/?text={urllib.parse.quote(max_dork)}")
print(f"Отзывы (Кто звонил): {h}yandex.ru/search/?text={urllib.parse.quote(e164 + ' кто звонил отзывы')}")

if nick:
    print(f"\n=== ПОИСК ПО НИКНЕЙМУ (@{nick}) ===")
    print(f"TikTok профиль: {h}https://tiktok.com@{nick}")
    print(f"Упоминания ника в сети: {h}yandex.ru/search/?text={urllib.parse.quote('\"' + nick + '\"')}")
print()
