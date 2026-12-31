<p align="center"><img src="docs/kavian.svg" alt="Kavian Panel · AmirJRH" width="100%"></p>

<p align="center"><a href="README.md">English</a> &nbsp;·&nbsp; <a href="README.fa.md">فارسی</a> &nbsp;·&nbsp; <strong>Русский</strong></p>
<p align="center"><strong>Управление пользователями, подписками, узлами и трафиком на своём сервере</strong></p>
<p align="center">
  <a href="https://github.com/amirjrha/Kavian/releases/download/v2.0.0/Kavian-Panel-2.0.0.zip"><strong>Скачать ZIP v2.0.0</strong></a> &nbsp; · &nbsp;
  <a href="https://github.com/amirjrha/Kavian/releases/tag/v2.0.0">О выпуске</a> &nbsp; · &nbsp;
  <a href="VERIFICATION.md">Результаты тестов</a> &nbsp; · &nbsp;
  <a href="LICENSE">AGPL-3.0</a>
</p>
<p align="center"><a href="https://github.com/amirjrha/Kavian/actions/workflows/release.yml"><img alt="Kavian CI · main" src="https://github.com/amirjrha/Kavian/actions/workflows/release.yml/badge.svg?branch=main"></a></p>

| Ваша задача | С чего начать |
| --- | --- |
| **Новый сервер Ubuntu 24.04** | [Скачайте и проверьте архив](#download-ru), затем [создайте владельца](#install-ru). |
| **На сервере уже работает Kavian 1.2.1** | [Подготовьте обновление](docs/upgrade.md) на отдельном порту. Сохраните действующий домен и сертификаты. |
| **Перенос базы данных** | [Проверьте данные до импорта](docs/migration.md). Изучите список исключений до переключения трафика. |

[![Обзор трафика, состояния подписок и ресурсов сервера](docs/overview.png)](docs/overview.png)

У Kavian собственная панель управления, API на FastAPI и система аутентификации. Поддерживаются SQLite и PostgreSQL. При первом запуске включены английский язык и тёмная тема. В интерфейсе можно выбрать русский или персидский язык и светлую тему. На снимках экрана показаны тестовые учётные записи.

## Возможности

| Раздел | Действия |
| --- | --- |
| Пользователи | Поиск, групповые операции, квоты, сроки действия, смена владельца, шаблоны и замена ссылок подписки. |
| Инфраструктура | Управление узлами, хостами, группами и параметрами ядра. Просмотр истории трафика и активности. |
| Доступ | Роли, разрешения, двухфакторная аутентификация, ключи API, отзыв сеансов и журнал действий. |
| Обслуживание | Зашифрованные резервные копии, восстановление, проверка данных перед импортом и обновления из командной строки. |

| [Пользователи](docs/accounts.png) | [Хосты](docs/hosts.png) |
| :---: | :---: |
| [![Квоты и сроки действия](docs/accounts.png)](docs/accounts.png) | [![Адреса, порты и состояние хостов](docs/hosts.png)](docs/hosts.png) |

[Мобильный интерфейс на русском](docs/mobile.png) · [Интерфейс на персидском](docs/persian.png) · [Архитектура](docs/architecture.md) · [API и узлы](docs/api.md) · [OpenAPI](docs/openapi.json)

> [!IMPORTANT]
> На каждом узле нужен совместимый сервис. Агент получает план и передаёт статистику, а сервис применяет настройки. Для выдачи подписки настройте шаблон активного хоста или укажите индивидуальные ссылки пользователя.

<a name="download-ru"></a>

## Загрузка и проверка архива

На Ubuntu 24.04 понадобятся `curl`, `unzip` и Python 3. Эти команды создадут отдельный каталог, скачают официальный архив, проверят его контрольную сумму SHA-256 и распакуют файлы.

```sh
mkdir -m 700 "$HOME/kavian-2.0.0" &&
cd "$HOME/kavian-2.0.0" &&
base=https://github.com/amirjrha/Kavian/releases/download/v2.0.0 &&
curl -fsSL "$base/Kavian-Panel-2.0.0.zip" -o Kavian-Panel-2.0.0.zip &&
curl -fsSL "$base/SHA256SUMS" -o SHA256SUMS &&
sha256sum --check SHA256SUMS &&
unzip -q Kavian-Panel-2.0.0.zip &&
cd Kavian
```

Убедитесь, что проверка выдала `Kavian-Panel-2.0.0.zip: OK`, а распаковка прошла успешно. Просмотрите файлы в `$HOME/kavian-2.0.0/Kavian`. Если возникла ошибка, обратитесь к [руководству по устранению неполадок](SUPPORT.md).

<a name="install-ru"></a>

## Новая установка

Направьте домен на сервер, проверьте записи A и AAAA и освободите порты TCP 80 и 443 для HTTPS. В каталоге с исходным кодом выполните следующие команды, заменив `panel.example.com` на своё доменное имя, а `YOUR_USERNAME` на имя владельца.

```sh
sudo python3 ops/host.py install --postgres --domain panel.example.com &&
sudo kavian admin create YOUR_USERNAME &&
sudo kavian doctor
```

Откройте `https://panel.example.com/dashboard/` на своём домене, войдите с заданным паролем и включите двухфакторную аутентификацию в профиле. Для поиска нажмите **Ctrl+K**. Для установки с SQLite уберите параметр `--postgres`. Варианты с локальным доступом и обратным прокси описаны в [инструкции по установке](docs/install.md).

## Обновление с версии 1.2.1

Проверьте восстановление отдельной резервной копии базы данных, файлов установки и сертификатов. Убедитесь, что [структура старой установки поддерживается](docs/upgrade.md). Для локальной PostgreSQL потребуется совместимая версия `pg_dump`. Оставьте старый сервис включённым. **Не создавайте нового владельца.** Выполните в каталоге новой версии следующие команды.

```sh
sudo python3 ops/host.py install --alongside --postgres &&
sudo kavian prepare-v1
```

Этот шаг подготавливает вторую версию и данные для проверки. На отдельной копии проверьте [соответствие ролей, ссылок и профилей](docs/migration.md). По умолчанию узлы и ядра исключены из переноса. Импортированные хосты изначально отключены. До [переключения](docs/upgrade.md) проверьте владельца, права администраторов и подключение клиента по прежней ссылке.

## Обслуживание

| Команда | Назначение |
| --- | --- |
| `sudo kavian status` | Состояние контейнеров |
| `sudo kavian doctor` | Проверка панели, базы данных и владельца |
| `sudo kavian restart` | Перезапуск |
| `sudo kavian admin list` | Список администраторов |
| `sudo kavian backup` | Создание зашифрованной копии. Храните главный ключ отдельно. |
| `sudo kavian migrate /state/source.kvx` | Проверка данных без окончательного импорта |
| `sudo kavian update` | Проверка и установка более новой официальной версии |

Перед заменой данных изучите [восстановление](docs/install.md) и [откат](docs/upgrade.md).

[Поддержка](SUPPORT.md) · [Участие в проекте](CONTRIBUTING.md) · [Безопасность](SECURITY.md) · [История версий](CHANGELOG.md) · [Проверка выпуска на Ubuntu](https://github.com/amirjrha/Kavian/actions/runs/52925307062)

Автор Kavian Panel — **[AmirJRH](https://github.com/amirjrha)**. Проект распространяется под [GNU AGPL v3 only](LICENSE). См. [сторонние компоненты](NOTICE.md).
