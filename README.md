# s.iskra.wtf

Ссылки на людей и комнаты Matrix — как [matrix.to](https://matrix.to), только свои и в стиле [iskra.wtf](https://iskra.wtf).

- `https://s.iskra.wtf/@anya:matrix.org` — человек
- `https://s.iskra.wtf/%23iskra:matrix.org` или `https://s.iskra.wtf/#iskra:matrix.org` — комната по алиасу
- `https://s.iskra.wtf/!id:server?via=matrix.org` — комната по ID
- `https://s.iskra.wtf/#/@anya:matrix.org` — старый адрес matrix.to с заменённым доменом тоже работает

На странице — аватар-буква, ID, QR-код с искрой (тот же, что в приложении и iskra-web) и кнопки:
«Открыть в Искре» (`wtf.iskra://u|r|roomid/…`, а без приложения — страница скачивания),
«Открыть в Iskra Web» (`https://web.iskra.wtf/#/open/<id>`) и список других клиентов
(Element X, FluffyChat, Cinny — ссылки как у matrix.to). К серверам Matrix страница не ходит.

## Устройство

Статический сайт без сборки на GitHub Pages. Любой путь отдаёт `404.html` — копию `index.html`,
поэтому после правки `index.html` запустите `scripts/sync-404.sh`.

- `assets/link.js` — разбор адреса, ссылки на приложения, отрисовка
- `assets/qr.js` — QR-код, порт `iskra-web/src/design/qr.ts`; `assets/vendor/uqr.mjs` — [uqr](https://github.com/unjs/uqr) (MIT)
- `assets/site.css`, `site.js`, `fonts/`, `sprite.svg` — общие с iskra.wtf, копии оттуда
- `.well-known/apple-app-site-association` — Universal Links: с установленной Искрой ссылки открываются сразу в приложении
- `.well-known/assetlinks.json` — Android App Links для пакета `wtf.iskra`. Пока нет релизного сертификата,
  список пуст и Android не подтверждает связь сайта с приложением.

Локально нужен сервер, который, как Pages, отдаёт `404.html` на неизвестные пути.

## Подтвердить Android App Links

Возьмите публичный SHA-256 **сертификата подписи установленного приложения** из проверенного канала.
Для прямой установки APK сверьте его с выводом `apksigner verify --print-certs` для релизного файла.
Для [Play App Signing](https://developer.android.com/training/app-links/configure-assetlinks)
нужен сертификат подписи приложения из Play Console. Загрузочный ключ для этого не подходит.

Скрипту нужен Python 3.9+. Он принимает 64 шестнадцатеричные цифры или пары через двоеточие.
Для APK из GitHub Release можно дополнительно сверить первый отпечаток с `signingCertSha256`
в `release.json` того же выпуска. Сверка файла не заменяет проверку подписи APK.

```sh
scripts/set-assetlinks-cert.sh --release /path/to/release.json "$ISKRA_CERT_SHA256"
scripts/set-assetlinks-cert.sh --check --release /path/to/release.json "$ISKRA_CERT_SHA256"
git diff -- .well-known/assetlinks.json
```

Без манифеста используйте `scripts/set-assetlinks-cert.sh "$ISKRA_CERT_SHA256"`.
При смене ключа перечислите все действующие сертификаты через пробел, начиная с нового.
`--check` только сверяет полный список. Удаление прежнего отпечатка требует `--replace`.
После публикации проверьте [статус домена на устройстве](https://developer.android.com/training/app-links/verify-android-applinks)
с установленным выпуском. Локальная сверка не подтверждает привязку на устройстве.

## Публикация

GitHub Pages из ветки `main`, свой домен — `CNAME`. В DNS зоны `iskra.wtf` — запись
`CNAME s → iskra-app.github.io`.
