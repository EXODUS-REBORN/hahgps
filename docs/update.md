# Обновления HahGps — больше нет

**С версии 3.0.0 поддержка плагина прекращена со стороны haker_one.**
Апдейтера в плагине нет ни в каком виде.

## Что вырезано

| Что было | Где жило | Что стало |
|---|---|---|
| Проверка релизов на GitHub, скачивание jar, три попытки закачки | `update/UpdaterService` | удалено |
| Горячая подмена jar без перезапуска, откат, `hot-failed.txt` | `update/HotSwap`, `update/LoaderState` | удалено |
| Токен сборки внутри jar (`hahtojer.token`), `BuildToken` | `update/BuildToken`, `src/main/resources/hahtojer.token` | удалено |
| Оповещения об обновлении группам и игрокам | `update/UpdateAnnouncer` | удалено |
| Свой JSON-парсер апдейтера | `update/Json` | удалено (парсер для моделей — `vmodel/Json`, он остался) |
| Канал пререлизов `pre.hakerone.ru`, ключ `keyydev.txt`, гейт базы | `update/DevChannel` | удалено |
| Секции `обновление` и `пререлизы` в конфиге | `config.yml` | удалены (ключи в старых `config.yml` плагин просто игнорирует) |
| Подкоманды `/gps update status\|check\|install\|apply\|reload\|dev\|devcheck` | `UpdateCommand` | осталась одна строка ответа |
| Токен GitHub (`HAHTOJER_GITHUB_TOKEN`, `github-token.txt`) | `UpdaterService` | больше не читается |
| Скрипт публикации пререлизов | `docs/devrelease/publish.py` | удалён из репозитория |

## Что осталось

`/gps update` (алиас `/gps u`) принимает любые аргументы и отвечает ровно одним
сообщением:

> ✖ Поддержка плагина прекращена со стороны haker_one. Обновлений больше нет.

Текст — ключ `support-ended` в `messages_ru.yml` и `messages_en.yml`, поэтому его
можно переписать в своей копии файла сообщений. Право — `gps.use` (раньше было
`gps.admin`). То же сообщение печатает консольный баннер при старте плагина
(третья строка после версии и подсказки про меню) вместо прежней строки
«Что нового».

## Как обновлять плагин теперь

Вручную, силами владельца сервера:

1. Скачать `hahgps-<версия>.jar` из вложений нужного GitHub Release
   (`https://github.com/EXODUS-REBORN/hahgps/releases`).
2. Остановить сервер, заменить файл в `plugins/` (удалить старый jar, чтобы не
   было двух версий с одинаковым идентификатором плагина).
3. Запустить сервер.

Проверка, что встал нужный файл:

```bash
unzip -p plugins/hahgps-<версия>.jar plugin.yml | head -3
unzip -p plugins/hahgps-<версия>.jar META-INF/MANIFEST.MF | grep Implementation-Version
```

Ожидается `name: HahGps` и версия, совпадающая с именем файла.

В jar **не должно быть** ни `ru/hahgps/update/`, ни `hahtojer.token` — это
закреплено проверкой в `.github/workflows/release.yml`:

```bash
unzip -l plugins/hahgps-<версия>.jar | grep -e 'ru/hahgps/update/' -e 'hahtojer.token'
```

Пустой вывод — всё правильно.

## Если обновление нужно откатить

Версии 2.2.0 и раньше содержат апдейтер и секции `обновление` / `пререлизы`.
Ставить их обратно не нужно: они полезут на GitHub и на `pre.hakerone.ru`.
Откат допустим только на сборку 3.0.0 и новее.
