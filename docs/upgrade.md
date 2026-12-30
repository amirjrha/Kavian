# Same-server upgrade and rollback

Use this path only for the all-in-one 1.2.1 layout with `/opt/kavian/state.json`, `panel.env`, `data` and a labelled `kavian-panel` container. The expected legacy engine version is 5.6.0. The automatic path supports local SQLite and PostgreSQL on loopback, including the compatible application tables on TimescaleDB. Use a separate rehearsal server for other topologies.

1. Make a private, independently restorable backup of the old database, deployment files, custom external files and HTTPS configuration. Keep a second copy off the server. Check free space and the original source version. PostgreSQL requires a matching `pg_dump` on the old host.
2. Extract the new release outside both deployment directories. Keep the existing domain and TLS endpoint in place. Run the following from the extracted source. Choose an unused loopback port if 8292 is occupied. No new owner is needed here.

```sh
sudo python3 ops/host.py install --alongside --postgres
sudo kavian prepare-v1
```

3. The second command produces a private source preview in `/state`. Review all omissions. Prepare role, link and profile files as described in [data transfer](migration.md). Copy each to `/var/lib/kavian-v2` with uid 10001 and mode 0600. Use the actual preview filename in the next command.

```sh
sudo kavian migrate /state/preview-REPLACE.kvx --trust-owner --roles /state/roles.json --links /state/links.txt --profiles /state/profiles.json --require-continuity
```

4. Rehearse on an isolated copy. Verify a real operator, old subscriptions, node integration, account limits and fallback. Schedule a maintenance window, freeze other writers and reconcile any records created after rehearsal. No other process should manage the same active nodes. Only after confirming the report and accepting the documented exclusions, run the switch.

```sh
sudo kavian upgrade-v1 --roles /state/roles.json --links /state/links.txt --profiles /state/profiles.json --confirm
sudo kavian doctor
```

This rechecks the preview, stops the old application, takes a private final backup and imports a new copy. The old database remains available. The tool checks the staged application on its private port before adopting the old port and, for the managed HTTPS endpoint, checks the public route. The existing reverse proxy and its certificates remain where they are. Keep that proxy running. Do not remove the old deployment or point another web server at its ports. The switch does not deploy new nodes, preserve existing client sessions or guarantee a particular outage duration.

5. Confirm owner and restricted logins and compare account totals, byte balances and roles. Verify HTTPS and real clients from outside. Watch the active service while old writes remain frozen. If the switch raises an exception it attempts to restore the previous service. If a later functional check fails, freeze writes and run `sudo kavian rollback --v1 --confirm`. Review traffic and writes that happened after the switch. Recovery cannot automatically merge divergent histories. A process kill or power loss requires inspecting both services.

## Later updates

`sudo kavian update` checks the latest public GitHub release. It builds the corresponding tag and runs isolated readiness checks. For an independently reviewed local source, use `sudo kavian update --source /absolute/path/to/Kavian`. The host manager trusts that source with administrative privileges. Review tags before deploying. It creates a pre-update snapshot, swaps the release symlink and tests the result. Automatic fallback is attempted on failure. `sudo kavian rollback --confirm` restores the previous release and pre-update data. Keep a vendor-native snapshot before incompatible schema changes.

## فارسی

اگر نسخهٔ ۱.۲.۱ روی همین سرور است، ابتدا نسخهٔ ۲ را روی درگاه جداگانه با دستورهای مرحلهٔ ۲ راه بیندازید. مسیر فایل پیش‌نمایش را از خروجی همان دستور بردارید. فایل‌های نقش، لینک و پروفایل را طبق راهنمای انتقال تهیه کنید. بدون آماده‌بودن آن‌ها مرحلهٔ ۴ را اجرا نکنید. تغییر سرویس به‌صورت خودکار زمان توقف را صفر نمی‌کند. در مرحلهٔ نهایی، نوشتن روی دیتابیس قدیمی باید متوقف شود و نسخهٔ قبلی با تنظیمات و گواهی‌اش نگه داشته شود.

اگر دامنه روی سرور دیگری است، این دستور جایگزین انتقال DNS و تنظیم HTTPS نیست. بعد از هر تغییر، ورود مدیران، مالکیت کاربران، سقف مصرف، لینک ساب، دریافت کانفیگ و کارکرد واقعی نود را بررسی کنید. اگر نتیجه درست نبود، از مسیر بازگشت مرحلهٔ ۵ استفاده کنید. عملکرد این فرایند روی نصب واقعی شما هنوز تأیید نشده است.
