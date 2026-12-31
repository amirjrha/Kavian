<p align="center"><img src="docs/kavian.svg" alt="Kavian Panel · AmirJRH" width="100%"></p>

<p align="center"><a href="README.md">English</a> &nbsp;·&nbsp; <strong>فارسی</strong> &nbsp;·&nbsp; <a href="README.ru.md">Русский</a></p>
<p align="center" dir="rtl"><strong>مدیریت کاربران، اشتراک‌ها، نودها و مصرف ترافیک روی سرور خودتان</strong></p>
<p align="center">
  <a href="https://github.com/amirjrha/Kavian/releases/download/v2.0.0/Kavian-Panel-2.0.0.zip"><strong>دانلود ZIP نسخهٔ ۲.۰.۰</strong></a> &nbsp; · &nbsp;
  <a href="https://github.com/amirjrha/Kavian/releases/tag/v2.0.0">یادداشت انتشار</a> &nbsp; · &nbsp;
  <a href="VERIFICATION.md">گزارش آزمون‌ها</a> &nbsp; · &nbsp;
  <a href="LICENSE">AGPL-3.0</a>
</p>
<p align="center"><a href="https://github.com/amirjrha/Kavian/actions/workflows/release.yml"><img alt="Kavian CI · main" src="https://github.com/amirjrha/Kavian/actions/workflows/release.yml/badge.svg?branch=main"></a></p>

<div dir="rtl">

| وضعیت سرور | از کجا شروع کنم؟ |
| --- | --- |
| **سرور خالی با اوبونتو ۲۴.۰۴** | [دریافت و بررسی فایل](#download-fa) و سپس [ساخت حساب مالک](#install-fa) |
| **نسخهٔ ۱.۲.۱ روی همین سرور** | [ارتقای مرحله‌ای](docs/upgrade.md) با حفظ سرویس قبلی و آماده‌سازی نسخهٔ جدید روی درگاهی جداگانه |
| **انتقال داده از یک پنل دیگر** | [پیش‌نمایش انتقال](docs/migration.md) و بررسی موارد ناسازگار، پیش از تغییر دامنه |

[![داشبورد فارسی کاویان با آمار ترافیک، وضعیت کاربران و منابع سرور](docs/persian.png)](docs/persian.png)

کاویان رابط مدیریت، سرویس FastAPI، احراز هویت و پایگاه دادهٔ مستقل دارد. می‌توانید SQLite یا PostgreSQL را انتخاب کنید. در اولین ورود، زبان انگلیسی و حالت تیره فعال است. هر سه زبان فارسی، انگلیسی و روسی روی موبایل و دسکتاپ در دسترس‌اند. تصویرها مربوط به اجرای واقعی پنل با حساب‌های آزمایشی‌اند.

## امکانات پنل

| بخش | کارهایی که می‌توانید انجام دهید |
| --- | --- |
| کاربران | جست‌وجو، ویرایش گروهی، تعیین سهمیه و انقضا، تغییر مالک، انتخاب گروه و تعویض لینک اشتراک |
| زیرساخت | مدیریت نود، هاست، قالب و تنظیمات هسته، بررسی مصرف و فعالیت اخیر کاربران |
| دسترسی | تعریف نقش و مجوز، محدود کردن کلید API، ورود دومرحله‌ای، لغو نشست و مشاهدهٔ گزارش فعالیت مدیران |
| نگهداری | تهیهٔ پشتیبان رمزگذاری‌شده، بازیابی، پیش‌نمایش انتقال و به‌روزرسانی از طریق خط فرمان |

| [فهرست کاربران](docs/accounts.png) | [مدیریت هاست‌ها](docs/hosts.png) |
| :---: | :---: |
| [![وضعیت، حجم و انقضای کاربران](docs/accounts.png)](docs/accounts.png) | [![نشانی، پورت و وضعیت هاست‌ها](docs/hosts.png)](docs/hosts.png) |

[داشبورد انگلیسی](docs/overview.png) · [نسخهٔ موبایل روسی](docs/mobile.png) · [معماری](docs/architecture.md) · [مستندات API و نود](docs/api.md) · [OpenAPI](docs/openapi.json)

**پیش از راه‌اندازی سرویس** باید روی هر نود سرویس سازگار داشته باشید. عامل کاویان تنظیمات را دریافت و مصرف را ارسال می‌کند. اعمال تنظیمات بر عهدهٔ سرویس نود است. برای تحویل اشتراک، قالب یک هاست فعال یا لینک‌های اختصاصی کاربر را تنظیم کنید.

<a name="download-fa"></a>

## دریافت و بررسی فایل

روی اوبونتو ۲۴.۰۴ با ابزارهای `curl`، `unzip` و پایتون ۳، دستورهای زیر را یک‌جا اجرا کنید. این دستورها یک پوشهٔ خصوصی می‌سازند، فایل رسمی را از GitHub می‌گیرند و پیش از استخراج، صحت آن را با SHA-256 بررسی می‌کنند.

</div>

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

<div dir="rtl">

پس از دیدن پیام `Kavian-Panel-2.0.0.zip: OK` و استخراج موفق، در پوشهٔ `$HOME/kavian-2.0.0/Kavian` هستید. اگر خطایی دیدید، نصب را متوقف کنید و [راهنمای رفع مشکل](SUPPORT.md) را بخوانید.

<a name="install-fa"></a>

## نصب روی سرور خالی

دامنه را به سرور وصل کنید، رکوردهای A و AAAA را بررسی کنید و درگاه‌های ۸۰ و ۴۴۳ را برای HTTPS در دسترس بگذارید. به‌جای `panel.example.com` دامنهٔ خودتان و به‌جای `YOUR_USERNAME` نام کاربری مالک را بنویسید. در پوشهٔ استخراج‌شده اجرا کنید.

</div>

```sh
sudo python3 ops/host.py install --postgres --domain panel.example.com &&
sudo kavian admin create YOUR_USERNAME &&
sudo kavian doctor
```

<div dir="rtl">

یک رمز اختصاصی حداقل ۱۲ نویسه‌ای بسازید. هنگام تایپ رمز چیزی نمایش داده نمی‌شود. با دامنهٔ خودتان به `https://panel.example.com/dashboard/` بروید و از بخش «حساب من» تأیید دومرحله‌ای را فعال کنید. جست‌وجو با **Ctrl+K** باز می‌شود. برای SQLite گزینهٔ `--postgres` را بردارید. [نصب و نگهداری](docs/install.md) مسیر تست خصوصی و اتصال به پراکسی موجود را توضیح می‌دهد.

## ارتقای نسخهٔ ۱.۲.۱ روی همین سرور

ابتدا یک پشتیبان مستقل از دیتابیس، فایل‌های نصب و گواهی‌ها تهیه و بازیابی آن را آزمایش کنید. [ساختار نصب قبلی](docs/upgrade.md) را بررسی کنید. برای PostgreSQL محلی به `pg_dump` سازگار نیاز دارید. در این مسیر **مالک جدید نسازید** و سرویس قبلی را روشن نگه دارید. دستورهای زیر را از پوشهٔ نسخهٔ جدید اجرا کنید.

</div>

```sh
sudo python3 ops/host.py install --alongside --postgres &&
sudo kavian prepare-v1
```

<div dir="rtl">

این مرحله فقط نسخهٔ دوم و پیش‌نمایش خصوصی داده‌ها را آماده می‌کند. [نگاشت نقش‌ها، لینک‌ها و پروفایل‌ها](docs/migration.md) را روی یک کپی جدا بررسی کنید. نود و هسته در انتخاب پیش‌فرض انتقال نیستند. هاست‌های واردشده ابتدا غیرفعال‌اند. پیش از [جابه‌جایی سرویس](docs/upgrade.md)، ورود مالک، سطح دسترسی مدیران و اتصال واقعی کاربر با لینک قبلی را آزمایش کنید.

## دستورهای روزمره

| دستور | کاربرد |
| --- | --- |
| `sudo kavian status` | بررسی وضعیت کانتینرها |
| `sudo kavian doctor` | بررسی پنل، دیتابیس و حساب مالک |
| `sudo kavian restart` | راه‌اندازی مجدد |
| `sudo kavian admin list` | نمایش مدیران |
| `sudo kavian backup` | ساخت پشتیبان رمزگذاری‌شده و نگهداری کلید اصلی در محل جداگانه |
| `sudo kavian migrate /state/source.kvx` | پیش‌نمایش انتقال بدون ثبت نهایی |
| `sudo kavian update` | بررسی انتشار رسمی و نصب نسخهٔ جدیدتر در صورت وجود |

قبل از جایگزینی اطلاعات، مراحل [بازیابی](docs/install.md) و [بازگشت به نسخهٔ قبلی](docs/upgrade.md) را بخوانید. هیچ بکاپ، رمز، کلید یا لینک اشتراک واقعی را در GitHub نگذارید.

[پشتیبانی](SUPPORT.md) · [مشارکت](CONTRIBUTING.md) · [امنیت](SECURITY.md) · [تغییرات](CHANGELOG.md) · [آزمون انتشار روی اوبونتو](https://github.com/amirjrha/Kavian/actions/runs/52925307062)

توسعه‌دهندهٔ کاویان **[AmirJRH](https://github.com/amirjrha)** است. [مجوز AGPL-3.0-only](LICENSE) و [حقوق نرم‌افزارهای همراه](NOTICE.md) را رعایت کنید.

</div>
