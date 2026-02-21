from __future__ import annotations

from dataclasses import dataclass
import re

import phonenumbers
from phonenumbers.phonenumberutil import NumberParseException


@dataclass(frozen=True)
class PhoneValidationResult:
    ok: bool
    e164: str | None = None
    reason: str | None = None


def _preclean(raw: str) -> str:
    s = (raw or "").strip()
    # оставляем только + и цифры
    s = re.sub(r"[^\d+]+", "", s)

    # RU/KZ кейс:
    # 8XXXXXXXXXX -> +7XXXXXXXXXX
    if re.fullmatch(r"8\d{10}", s):
        s = "+7" + s[1:]

    # 10 цифр без кода (9991234567) -> +7... (RU/KZ)
    if re.fullmatch(r"\d{10}", s):
        s = "+7" + s

    # BY кейс: часто вводят 9 цифр без +375 (XXYYYYYYY)
    # Например: 291234567 -> +375291234567
    if re.fullmatch(r"\d{9}", s):
        s = "+375" + s

    return s


def validate_and_format_phone(raw: str, default_regions: tuple[str, ...] = ("RU", "KZ", "BY")) -> PhoneValidationResult:
    s = _preclean(raw)
    if not s:
        return PhoneValidationResult(ok=False, reason="empty")

    digits = re.sub(r"\D", "", s)

    # базовые отсечки
    if len(digits) < 10 or len(digits) > 15:
        return PhoneValidationResult(ok=False, reason="length")

    # типа 11111111111 / 00000000000
    if len(set(digits)) == 1:
        return PhoneValidationResult(ok=False, reason="repeated_digits")

    # 1) Если есть "+", парсим как международный номер
    if s.startswith("+"):
        try:
            pn = phonenumbers.parse(s, None)
        except NumberParseException:
            return PhoneValidationResult(ok=False, reason="parse_error")
        if not phonenumbers.is_possible_number(pn):
            return PhoneValidationResult(ok=False, reason="not_possible")
        if not phonenumbers.is_valid_number(pn):
            return PhoneValidationResult(ok=False, reason="not_valid")
        e164 = phonenumbers.format_number(pn, phonenumbers.PhoneNumberFormat.E164)
        return PhoneValidationResult(ok=True, e164=e164)

    # 2) Иначе пробуем по регионам (RU → KZ → BY)
    last_parse_error = False
    for region in default_regions:
        try:
            pn = phonenumbers.parse(s, region)
        except NumberParseException:
            last_parse_error = True
            continue
        if not phonenumbers.is_possible_number(pn):
            continue
        if not phonenumbers.is_valid_number(pn):
            continue
        e164 = phonenumbers.format_number(pn, phonenumbers.PhoneNumberFormat.E164)
        return PhoneValidationResult(ok=True, e164=e164)

    return PhoneValidationResult(ok=False, reason="parse_error" if last_parse_error else "not_valid")

