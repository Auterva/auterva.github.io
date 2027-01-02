<img src=".github/icon.png" width="96" height="96" alt="Auterva">

# auterva.com — сайт издателя Auterva

Статический сайт компании: кто мы, продукты, политики конфиденциальности, контакт, `app-ads.txt` для AdMob.
Задача — PLG-113 (доска Paseo Tasks, проект PLG). Без сборки, без скриптов на страницах, без внешних ресурсов.

## Где живёт

- Репозиторий: `Auterva/auterva.github.io` (публичный — GitHub Pages на тарифе Free работает только из публичных).
- Хостинг: GitHub Pages, источник — GitHub Actions (`.github/workflows/pages.yml`).
- Адрес: https://auterva.com/ (технический https://auterva.github.io/ ведёт туда же). Домен включён 28.12.2026
  после приёмки текстов директором, см. «Домен».

## Состав

| Путь | Что |
|---|---|
| `site/index.html`, `site/ru/index.html` | главная, en (x-default) и ru |
| `site/privacy/`, `site/ru/privacy/` | политики приложений списком и политика самого сайта |
| `site/kk/privacy/idphoto/`, `site/es/privacy/idphoto/` | политика «Фото на документы: в размер» на kk и es (ещё en и ru — рядом с другими) |
| `site/app-ads.txt` | продавцы рекламы приложений Auterva (IAB); строка AdMob — после аккаунта AdMob (SRC-13) |
| `site/robots.txt`, `site/sitemap.xml` | для поиска; адреса — `https://auterva.com/…` |
| `site/404.html` | страница «не найдено», noindex |
| `site/styles.css` | вид по `auterva-hq/design/` (токены Dostato, светлая и тёмная тема по системе) |
| `scripts/check.py` | проверка: файлы, ссылки, hreflang, sitemap, формат `app-ads.txt`, контраст AA |
| `scripts/test_check.py` | тесты проверки на испорченных копиях сайта |

## Проверка и выкладка

```sh
python3 scripts/test_check.py && python3 scripts/check.py site   # локально
git push origin main                                             # выкладка: workflow Pages
```

Посмотреть локально: `python3 -m http.server -d site 8080` → http://localhost:8080/ .

Push в `main` запускает проверку и выкладку; pull request — только проверку. Состояние —
`gh run list -R Auterva/auterva.github.io`.

## Как добавить приложение

1. Карточка продукта — в `site/index.html` и `site/ru/index.html` (одинаково на обоих языках, текст — с витрины
   или сайта продукта, без новых обещаний).
2. Политика — строкой в `site/privacy/index.html` и `site/ru/privacy/index.html`. Своего сайта у приложения нет —
   политика страницей `site/privacy/<app>/index.html` (и `ru/privacy/<app>/`; другие языки — `kk/`, `es/`, как у
   `idphoto`), добавить группу языков в `GROUPS` в `scripts/check.py` и адреса в `sitemap.xml`. Язык без главной и
   без списка политик (kk, es) ведёт в шапке на ближайший: kk — на ru, es — на en.
3. Реклама AdMob — строка из AdMob (Apps → app-ads.txt) в `site/app-ads.txt`; одна строка на аккаунт, не на
   приложение.
4. Дату «Обновлено» на странице privacy и `lastmod` в `sitemap.xml` — на день правки.
5. `python3 scripts/check.py site`, push в `main`.

## Домен

`auterva.com` включён 28.12.2026 так:

1. GitHub Pages → Custom domain `auterva.com`:
   `gh api -X PUT repos/Auterva/auterva.github.io/pages -f cname=auterva.com`.
2. DNS в Squarespace (Domains → auterva.com → DNS): удалить пресет «Squarespace Defaults» (4 A-записи
   Squarespace, CNAME `www` на `ext-sq.squarespace.com`, запись HTTPS), в Custom records добавить
   A `@` → `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153` и CNAME `www` → `auterva.github.io`.
   **MX, SPF, DKIM, DMARC и TXT `_gh-auterva-o` не трогать.**
3. Когда сертификат выдан — `gh api -X PUT repos/Auterva/auterva.github.io/pages -F https_enforced=true`.
4. Проверка: `curl -sI https://auterva.com/app-ads.txt` → 200; письмо на admin@ и support@ доходит.

Откат: в Squarespace удалить 4 A-записи и CNAME `www` из Custom records, вернуть пресет
(DNS Presets → ADD PRESET → Squarespace Defaults) и снять custom domain
(`gh api -X PUT repos/Auterva/auterva.github.io/pages -F cname=`).
