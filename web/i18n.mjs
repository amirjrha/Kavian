const table=`
overview|Overview|نمای کلی|Обзор
users|Users|کاربران|Пользователи
users.write|Manage users|ویرایش کاربران|Изменение пользователей
reports|Traffic reports|گزارش مصرف|Отчёты
bulk|Bulk actions|عملیات گروهی|Массовые действия
nodes|Nodes|نودها|Узлы
hosts|Hosts|هاست‌ها|Хосты
cores|Cores|هسته‌ها|Ядра
groups|Groups|گروه‌ها|Группы
templates|Templates|قالب‌ها|Шаблоны
admins|Administrators|مدیران|Администраторы
roles|Roles|نقش‌ها|Роли
keys|API keys|کلیدهای API|Ключи API
settings|Settings|تنظیمات|Настройки
sessions|Sessions|نشست‌ها|Сеансы
audit|Audit log|فعالیت مدیران|Журнал
notifications|Notifications|اعلان‌ها|Уведомления
backups|Backups|پشتیبان‌ها|Резервные копии
updates|Updates|به‌روزرسانی‌ها|Обновления
account|My account|حساب من|Моя учётная запись
subscription|Subscription|اشتراک|Подписка
api|API reference|مستندات API|Справочник API
workspace|Workspace|میز کار|Рабочая область
network|Infrastructure|زیرساخت|Инфраструктура
access|Access|دسترسی|Доступ
system|System|سیستم|Система
login|Sign in|ورود به پنل|Войти
welcome|Welcome back|خوش آمدید|С возвращением
manage|Sign in to your Kavian workspace.|برای مدیریت کاویان وارد شوید.|Войдите в панель Kavian.
logout|Sign out|خروج|Выйти
username|Username|نام کاربری|Имя пользователя
password|Password|رمز عبور|Пароль
new|New password (12+ characters)|رمز جدید (حداقل ۱۲ نویسه)|Новый пароль (от 12 символов)
code|Two-factor code, if enabled|کد دومرحله‌ای، اگر فعال است|Код 2FA, если включён
search|Search users or pages|جستجوی کاربران یا بخش‌ها|Поиск пользователей или страниц
find|Filter by name|فیلتر نام|Поиск по имени
refresh|Refresh|تازه‌سازی|Обновить
theme|Switch theme|تغییر حالت نمایش|Сменить тему
menu|Menu|منو|Меню
close|Close|بستن|Закрыть
cancel|Cancel|انصراف|Отмена
confirm|Confirm|تأیید|Подтвердить
edit|Edit|ویرایش|Изменить
remove|Delete|حذف|Удалить
save|Save|ذخیره|Сохранить
add|Create|افزودن|Создать
adduser|Add user|افزودن کاربر|Добавить
saved|Changes saved|ذخیره شد|Изменения сохранены
danger|This operation changes saved data. Continue?|این عملیات داده‌ها را تغییر می‌دهد. ادامه می‌دهید؟|Операция изменит данные. Продолжить?
empty|No records yet|هنوز رکوردی وجود ندارد|Нет записей
none|None|هیچ‌کدام|Нет
all|All|همه|Все
actions|Actions|عملیات|Действия
name|Name|نام|Имя
status|Status|وضعیت|Статус
state|Service state|وضعیت سرویس|Состояние услуги
active|Active|فعال|Активен
disabled|Disabled|غیرفعال|Отключён
on_hold|On hold|در انتظار|На паузе
limited|Data limit|اتمام حجم|Лимит
expired|Expired|منقضی|Истёк
expires|Expires|انقضا|Истекает
quota|Data limit (GiB, 0 = unlimited)|سقف حجم (گیگابایت، ۰ نامحدود)|Лимит (ГиБ, 0 без лимита)
used|Traffic used|حجم مصرفی|Использовано
usage|Traffic|ترافیک|Трафик
remaining|Remaining|باقی‌مانده|Остаток
unlimited|Unlimited|نامحدود|Без лимита
created|Created|ایجاد|Создано
note|Notes|یادداشت|Заметки
links|Service links, one per line|لینک‌های سرویس، هر خط یکی|Ссылки, по одной в строке
owner|Owner|مالک|Владелец
owner_id|Administrator ID|شناسه مدیر|ID администратора
copy|Copy|کپی|Копировать
copied|Copied|کپی شد|Скопировано
download|Download|دانلود|Загрузка
upload|Upload|آپلود|Отправлено
online|Online|آنلاین|В сети
offline|Offline|آفلاین|Не в сети
traffic|Traffic history|نمودار مصرف|История трафика
total|Total users|مجموع کاربران|Всего пользователей
activeusers|Active users|کاربران فعال|Активные
today|24 hours|۲۴ ساعت|24 часа
days|Days|روز|Дни
live|Last update|آخرین دریافت|Обновлено
health|Server resources|منابع سرور|Ресурсы сервера
cpu|CPU|پردازنده|Процессор
memory|Memory|حافظه|Память
disk|Storage|فضای ذخیره|Диск
uptime|Uptime|آپ‌تایم|Время работы
roster|Recent users|کاربران اخیر|Недавние
leaders|Top users by current usage|بیشترین مصرف فعلی|Лидеры по потреблению
viewall|View all|نمایش همه|Все записи
distribution|Account status|وضعیت کاربران|Состояние аккаунтов
address|Address|آدرس|Адрес
port|Port|پورت|Порт
tag|Inbound tag|برچسب ورودی|Тег входящего
tags|Inbound tags, one per line|برچسب‌های ورودی، هر خط یکی|Теги, по одному в строке
description|Description|توضیحات|Описание
core|Core|هسته|Ядро
format|Format|قالب|Формат
config|Configuration (JSON)|پیکربندی JSON|Конфигурация (JSON)
link|Link template with {uid}, {address}, {port}, {name}|قالب لینک با {uid}، {address}، {port} و {name}|Шаблон с {uid}, {address}, {port}, {name}
enabled|Enabled|فعال|Включено
template|Apply template|اعمال قالب|Применить шаблон
role_id|Role|نقش|Роль
grants|Permissions|مجوزها|Разрешения
scopes|Access scopes|دامنه دسترسی|Права доступа
seen|Last activity|آخرین فعالیت|Активность
agent|Client|کلاینت|Клиент
current|Current|جاری|Текущий
revoke|Revoke|لغو دسترسی|Отозвать
at|Time|زمان|Время
action|Action|عملیات|Действие
subject|Target|موضوع|Объект
title|Panel title|عنوان پنل|Название
base|Public HTTPS origin|آدرس عمومی HTTPS|Публичный HTTPS-адрес
prefix|Subscription path|مسیر اشتراک|Путь подписки
ttl|Maximum session hours|حداکثر ساعت نشست|Срок сессии, часы
alerts|Quota notifications|اعلان اتمام حجم|Оповещения о лимите
read|Mark all as read|خواندن همه|Прочитать всё
quotaalert|Quota reached for user IDs|اتمام حجم شناسه‌های کاربر|Достигнут лимит для ID
size|Size|اندازه|Размер
restore|Restore|بازیابی|Восстановить
backupnote|Encrypted snapshots. Keep the server secret separately. Restoring signs everyone out.|بکاپ‌ها رمزگذاری شده‌اند. کلید سرور را جدا نگه دارید. بازیابی همه را از حساب خارج می‌کند.|Копии зашифрованы. Храните ключ отдельно. Восстановление завершит все сеансы.
installed|Installed version|نسخه نصب‌شده|Установлено
latest|Latest release|آخرین انتشار|Новый выпуск
check|Check for updates|بررسی به‌روزرسانی|Проверить обновления
updatenote|Run this on the host after reviewing the release and making a backup.|بعد از بررسی نسخه و تهیه پشتیبان، روی سرور اجرا کنید.|После проверки выпуска и резервного копирования выполните на сервере.
secret|Save this secret now. It is shown only once.|این کلید فقط یک‌بار نمایش داده می‌شود. آن را امن نگه دارید.|Сохраните секрет. Он отображается только один раз.
enroll|Generate enrollment key|ساخت کلید اتصال|Создать ключ узла
twofactor|Two-factor authentication|تأیید دومرحله‌ای|Двухфакторная защита
setup|Enable two-factor authentication|فعال‌سازی ورود دومرحله‌ای|Включить 2FA
disable|Disable two-factor authentication|غیرفعال کردن ورود دومرحله‌ای|Отключить 2FA
authhint|Add this secret to your authenticator app, then enter its six-digit code.|کلید را در برنامه رمزساز اضافه کنید و کد شش‌رقمی آن را وارد کنید.|Добавьте ключ в аутентификатор и введите шесть цифр.
change|Change password|تغییر رمز|Изменить пароль
selected|Selected|انتخاب‌شده|Выбрано
extend|Extend by days|افزایش روز|Продлить на дни
reset|Reset usage|بازنشانی مصرف|Сброс расхода
rotate|Revoke previous links|لغو لینک‌های قبلی|Отозвать ссылки
delete|Delete|حذف|Удалить
prev|Previous|قبلی|Назад
next|Next|بعدی|Вперёд
invalid_login|Check the username, password and two-factor code.|نام کاربری، رمز و کد دومرحله‌ای را بررسی کنید.|Проверьте логин, пароль и код 2FA.
rate_limit|Too many attempts. Try later.|تعداد درخواست زیاد است. بعداً امتحان کنید.|Слишком много попыток. Повторите позже.
forbidden|You do not have permission.|مجوز کافی ندارید.|Нет доступа.
conflict|Duplicate value or a record still in use.|مقدار تکراری یا رکورد در حال استفاده است.|Дубликат или запись используется.
failed|Request failed. Check your connection and data.|درخواست ناموفق بود. اتصال و داده‌ها را بررسی کنید.|Ошибка запроса. Проверьте соединение и данные.
invalid_data|Check the form fields.|فیلدهای فرم را بررسی کنید.|Проверьте поля формы.
release_unavailable|No verified public release was found.|انتشار عمومی قابل بررسی نبود.|Не удалось проверить выпуск.
`.trim().split('\n').map(s=>s.split('|'))
export let lang=localStorage.getItem('k2-language')||'en'
if(!['en','fa','ru'].includes(lang))lang='en'
const values=new Map(table.map(([k,a,b,c])=>[k,({en:a,fa:b,ru:c})[lang]]))
export const t=k=>values.get(k)??k
document.documentElement.dir=lang==='fa'?'rtl':'ltr'
document.documentElement.lang=lang
