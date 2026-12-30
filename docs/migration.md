# Offline data transfer • راهنمای انتقال

The supported input is a **5.6.0-shaped** data set using the fields enumerated in [the adapter](../kavian/transfer.py). This includes Kavian 1.2.1 installations that used that schema. Confirm the software version independently and check the reported Alembic revision. A different schema needs an independent conversion test. Nothing connects to a legacy API.

## Sources

- SQLite requires a clean, offline backup in `.db`, `.sqlite` or `.sqlite3` format without pending journal files, views, triggers or virtual tables. Work with a separate copy. The reader opens it read-only and immutable.
- PostgreSQL and TimescaleDB use a generated `.kvx` JSON export. Export from a trusted source database through a dedicated, read-only account or from an isolated restored clone. The exporter uses one read-only repeatable-read transaction. It selects a fixed set of fields from ordinary tables in the public schema. It does not import Timescale chunks, extensions or historical usage series.
- A raw SQL script, binary pg_dump, tar, zip or pickle is not valid input. Never pipe a backup into a shell or pipe untrusted SQL into a live database. For an existing trusted dump, restore into a separate isolated instance under operator control first. Keep an independent vendor-native backup.

For example, on a host with this source checkout and the Python dependencies installed, prepare a private environment file containing one line `SQLALCHEMY_DATABASE_URL=postgresql://...` with the read-only connection. Protect the file and run the exporter from a private working directory.

```sh
umask 077
python3 -m kavian.cli pg-export /root/readonly.env /root/transfer.kvx
```

Move the export through an authenticated private channel. Never commit it, its links or credential files. On the destination stage the files using `sudo install -o 10001 -g 10001 -m 600 /root/transfer.kvx /var/lib/kavian-v2/source.kvx`. This deployment's `/state` is a private container path.

## Preview and apply

```sh
sudo kavian migrate /state/source.kvx
sudo kavian migrate /state/source.kvx --categories admins,users,groups,hosts,templates,settings
```

The preview performs the same validations and rolls back database content. PostgreSQL may advance sequence counters. Read `counts`, `excluded`, `warnings`, `not_imported` and `revision`. Repeated IDs, username conflicts, empty selections and invalid dependencies stop the transaction. Existing records are never silently overwritten.

| Option | Contract |
| --- | --- |
| `--categories` | Choose a comma-separated subset of admins, groups, users, templates, hosts, settings, nodes and cores. The default omits nodes and cores. |
| `--only /state/names.txt` | One exact username per line. This filters users only. Other selected categories still import in full. |
| `--roles /state/roles.json` | A JSON object mapping previous role IDs to arrays of Kavian permission codes. Example `{"2":["overview","users","users.write","reports"]}`. Unmapped roles are granted no permissions. |
| `--trust-owner` | Allow a trusted previous owner on an empty destination only. Check the original owner identity first. Never use on an untrusted backup. |
| `--links /state/links.txt` | Each line contains a verified username, a space and its original HTTPS subscription URL. Only a single path segment and a token are supported. Query strings and fragments are rejected. Only the path and token digest is stored. |
| `--profiles /state/profiles.json` | JSON object mapping each username to a list of working service URI strings. Obtain them through an authorized service export. Never post this file. |
| `--prefix sub` | Set the path for newly issued links. A legacy alias retains its own original path. |
| `--require-continuity` | Require an enabled owner, restorable active admins, explicit grants per active non-owner role, resolved ownership, all users, an old link and a service profile per account. Syntactic validation cannot prove the services still work. |
| `--apply --accept-report` | After review, make a safety snapshot and commit. Unexpected errors roll back data. |

For a complete import excluding nodes and cores, after confirming all four private files and granting ownership explicitly, run the exact preview before adding the last two flags.

```sh
sudo kavian migrate /state/source.kvx --trust-owner --roles /state/roles.json --links /state/links.txt --profiles /state/profiles.json --require-continuity
sudo kavian migrate /state/source.kvx --trust-owner --roles /state/roles.json --links /state/links.txt --profiles /state/profiles.json --require-continuity --apply --accept-report
```

## What changes

User IDs, admin ownership where available, timestamps, state, used bytes and limits are copied. Memberships are remapped. Compatible bcrypt hashes with a cost from 10 to 14 are verified and upgraded to Argon2id at successful login. Unsupported credentials remain locked pending a local reset. Previous passkeys, two-factor credentials, sessions and keys are not imported. Require new enrollment. Role restrictions and overrides require a deliberate mapping and review.

Only the primary VLESS or VMess UUID is reused from proxy settings. Other protocols require profiles. A fresh UUID is reported when needed. The subset of settings includes a compatible subscription title and explicitly supplied prefix. Host addresses and tags are imported disabled for template review. Template quota, membership and whole days are imported. Node credentials never transfer. Optional nodes arrive disabled. Generic core configurations are stored as data. Reconcile resets, on-hold timing, custom subscription formats, alerts, traffic history, tags and group policy before any production change.

Preserve the old HTTPS origin, port and path. Test previous URLs with representative real clients, compare the account shown by the private `/info` response and verify the corresponding data plane. A saved URL only maps to its account. Changes to DNS, the upstream protocol, service credentials or profile contents may still break connectivity.

## فارسی

ابتدا یک پشتیبان مستقل و قابل بازیابی بگیرید. برای PostgreSQL یا TimescaleDB از خروجی داده‌ای بالا، و برای SQLite از یک کپی خاموش و سالم استفاده کنید. فایل خام SQL و آرشیو ناشناس را اجرا نکنید. فایل لینک‌ها باید در هر خط نام کاربری، یک فاصله و لینک کامل قبلی داشته باشد. فایل پروفایل‌ها برای هر نام کاربری یک فهرست از آدرس‌های سرویس معتبر نگه می‌دارد. مسیرها داخل کانتینر با `/state` آغاز می‌شوند.

در انتقال نهایی، برای هر نقش فعال غیرمالک باید دسترسی‌ها را صریحاً تعیین کنید. مثلاً `{"2":["users","reports"]}` فقط دو دسترسی را به نقش با شناسهٔ ۲ می‌دهد. اگر نقش دیگری وجود ندارد، محتوای فایل نقش‌ها `{}` است. دستور پیش‌نمایش چیزی را ثبت نمی‌کند. گزارش هشدارها، مالکیت، تاریخ‌ها و نقش‌ها را بخوانید. حساب‌های بدون نقش معادل، دسترسی خودکار نمی‌گیرند. اگر لینک یا پروفایل معتبری در دسترس نیست، دامنه را جابه‌جا نکنید. حفظ نام کاربری به‌تنهایی برای حفظ سرویس قبلی کافی نیست. نود و هسته پیش‌فرض حذف می‌شوند از فهرست انتقال و دادهٔ مبدأ دست‌نخورده می‌ماند.
