"""Проверка и обновление подписантов Android для s.iskra.wtf."""

import argparse
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

LINKS = Path(__file__).resolve().parents[1] / ".well-known" / "assetlinks.json"
FINGERPRINTS = "sha256_cert_fingerprints"


def fingerprint(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"[0-9a-fA-F]{64}|(?:[0-9a-fA-F]{2}:){31}[0-9a-fA-F]{2}", value
    ):
        raise ValueError("Нужен SHA-256 сертификата из 64 hex-цифр, с двоеточиями или без них")
    return bytes.fromhex(value.replace(":", "")).hex(":").upper()


def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("В JSON повторяется одно из полей")
    return result


def read(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)


def iskra_target(statements):
    if not isinstance(statements, list):
        raise ValueError("В assetlinks.json ожидается список привязок")
    matches = []
    for statement in statements:
        if not isinstance(statement, dict) or not isinstance(statement.get("target"), dict):
            raise ValueError("Некорректная запись в assetlinks.json")
        target = statement["target"]
        if target.get("namespace") == "android_app" and target.get("package_name") == "wtf.iskra":
            relations = statement.get("relation")
            if isinstance(relations, list) and "delegate_permission/common.handle_all_urls" in relations:
                matches.append(target)
    if len(matches) != 1 or not isinstance(matches[0].get(FINGERPRINTS), list):
        raise ValueError("В assetlinks.json нужна одна привязка App Links для wtf.iskra со списком подписантов")
    return matches[0]


def save(statements):
    file = NamedTemporaryFile("w", dir=LINKS.parent, encoding="utf-8", delete=False)
    temp = Path(file.name)
    try:
        with file:
            json.dump(statements, file, ensure_ascii=False, indent=2)
            file.write("\n")
        temp.chmod(LINKS.stat().st_mode & 0o777)
        os.replace(temp, LINKS)
    finally:
        temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="проверить полный список без записи")
    mode.add_argument("--replace", action="store_true", help="разрешить удаление старых отпечатков")
    parser.add_argument("--release", type=Path, help="сверить подписанта из release.json с первым отпечатком")
    parser.add_argument("cert", nargs="+", help="независимо проверенный SHA-256 сертификата подписи")
    args = parser.parse_args()
    try:
        expected = list(dict.fromkeys(fingerprint(cert) for cert in args.cert))
        if args.release:
            release = read(args.release)
            if not isinstance(release, dict) or release.get("schema") != 1:
                raise ValueError("Ожидается release.json Искры со schema=1")
            if fingerprint(release.get("signingCertSha256")) != expected[0]:
                raise ValueError("Сертификат в release.json не совпадает с первым отпечатком")
        statements = read(LINKS)
        target = iskra_target(statements)
        current = target[FINGERPRINTS]
        if args.check:
            if len(current) != len(expected) or not all(cert in current for cert in expected):
                raise ValueError("Список подписантов в assetlinks.json не совпадает с ожидаемым")
            print("Привязка wtf.iskra в локальном assetlinks.json проверена")
            return
        if not args.replace and set(map(fingerprint, current)) - set(expected):
            raise ValueError("Укажите также прежние отпечатки или явно разрешите их удаление через --replace")
        if current != expected:
            target[FINGERPRINTS] = expected
            save(statements)
        print("Проверьте изменения в .well-known/assetlinks.json перед публикацией")
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
