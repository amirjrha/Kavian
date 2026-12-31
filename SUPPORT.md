# Kavian support

[English](README.md) · [فارسی](README.fa.md) · [Русский](README.ru.md) · [Release files](https://github.com/amirjrha/Kavian/releases/latest)

## Before opening an issue

Check the installed release and identify the deployment type, database engine and last successful step. Run the following locally and keep the output private.

```sh
sudo kavian status
sudo kavian doctor
```

If installation stopped before the `kavian` command was created, keep the first error message and use the [installer guide](docs/install.md). Never delete an existing data directory to force a reinstall.

| Symptom | First check |
| --- | --- |
| The download command stops | Check that the release and checksum came from the same [release page](https://github.com/amirjrha/Kavian/releases/tag/v2.0.0). Use an empty, private directory. Stop on any checksum mismatch. |
| A port is occupied | Check which service owns it. Preserve an existing TLS endpoint and review [installation modes](docs/install.md). |
| The dashboard cannot be reached | Check the domain, HTTPS endpoint and the `/dashboard/` path. A private installation listens on loopback. Keep the database private. |
| No owner is available | Create the first owner only on a fresh installation. During migration, review the owner mapping and original login on a separate copy. |
| An old link returns no service | Check the previous host and path, user status, mapped profile, enabled host template and the [node service](docs/api.md). |
| The import preview differs from the original | Stop before switching traffic. Review the [source schema and mappings](docs/migration.md) and resolve exclusions. |
| A cutover needs to be reversed | Stop new writes and follow the [rollback instructions for your deployment](docs/upgrade.md). Keep both databases available. |

## Reporting a problem

Search [existing issues](https://github.com/amirjrha/Kavian/issues) before opening a [new issue](https://github.com/amirjrha/Kavian/issues/new). Share the release number, operating system, database type, steps with made-up accounts, expected result and actual result. For a layout issue include the language, theme, browser and viewport size.

Report vulnerabilities using the [security policy](SECURITY.md). Keep backups, logs, customer identifiers, keys, credentials, subscription URLs, configuration files and unredacted screenshots out of public issues.

<div dir="rtl">

## راهنمای فارسی

برای بررسی وضعیت، دستورهای بالای صفحه را روی سرور خودتان اجرا کنید. در نصب تازه ابتدا دامنه و نتیجهٔ بررسی فایل را کنترل کنید. اگر در حال انتقال هستید، با دیدن اختلاف در پیش‌نمایش، تغییر دامنه و توقف سرویس قبلی را به تعویق بیندازید. راهنمای [انتقال](docs/migration.md) و [بازگشت](docs/upgrade.md) را بخوانید.

برای [ثبت مشکل](https://github.com/amirjrha/Kavian/issues/new) نسخه، نوع دیتابیس، مراحل بازتولید با دادهٔ آزمایشی و نتیجهٔ مورد انتظار را بنویسید. رمز، فایل تنظیمات، بکاپ، خروجی کامل دستورها و لینک واقعی کاربران را منتشر نکنید. برای مشکل امنیتی از [مسیر گزارش خصوصی](SECURITY.md) استفاده کنید.

</div>

## Помощь на русском

Выполните две команды в начале страницы на своём сервере. При ошибке загрузки проверьте контрольную сумму. Если результаты предварительного импорта расходятся с исходными данными, оставьте старую службу включённой и проверьте [правила переноса](docs/migration.md) и [порядок отката](docs/upgrade.md).

В [сообщении об ошибке](https://github.com/amirjrha/Kavian/issues/new) укажите версию, тип базы данных, шаги с тестовыми данными, ожидаемый и фактический результат. Не публикуйте журналы, ключи, пароли, резервные копии, файлы конфигурации и ссылки пользователей. Для уязвимостей используйте [закрытый канал связи](SECURITY.md).
