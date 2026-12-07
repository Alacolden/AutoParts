"""Translate database exceptions without exposing SQL, passwords or raw server details."""
import sqlite3
from model import TABLES

def explain(exc, context='', table=None):
    code=getattr(exc,'sqlstate',None) or getattr(exc,'sqlite_errorname','') or ''
    raw=str(exc); low=raw.lower(); diag=getattr(exc,'diag',None)
    source=getattr(diag,'table_name',None)
    target=TABLES.get(source,('',None,None))[0]
    if code in ('28P01','28000') or 'password authentication failed' in low:
        return ('Не удалось войти','Неверный логин или пароль. Проверьте введенные данные и попробуйте снова.' if context!='password' else 'Старый пароль указан неверно. Повторите ввод.')
    if 'no pg_hba.conf entry' in low or 'сервер не проверил пароль' in low:
        return ('Настройка безопасности','Сервер не настроен на проверку пароля для этого подключения. Обратитесь к администратору для настройки SCRAM-SHA-256 в pg_hba.conf.')
    if 'database' in low and 'does not exist' in low or code=='3D000':
        return ('База данных не найдена','Проверьте имя базы данных в окне входа (обычно autoparts_db).')
    if code.startswith('08') or any(x in low for x in ('connection refused','connection failed','could not connect','connection timed out','timeout expired','server closed the connection','could not translate host name','connection is closed')):
        return ('Нет соединения с базой','Проверьте, запущен ли PostgreSQL, а также адрес и порт сервера. Затем повторите попытку. Если связь потеряна, войдите заново.')
    if code=='P0001' and 'Документ проведён' in raw:return ('Документ защищён','Документ проведён через рабочую операцию. Прямое изменение или удаление запрещено для сохранения истории и остатков.')
    if code in ('23503','SQLITE_CONSTRAINT_FOREIGNKEY') or 'foreign key constraint' in low:
        if context=='delete':
            extra=f' (раздел «{target}»)' if target and source!=table else ''
            return ('Запись используется в других таблицах',f'Удаление невозможно: на эту запись ссылаются другие данные{extra}. История операций сохранена. Выберите запись, которая не используется, либо сначала корректно обработайте связанные данные.')
        return ('Связанная запись не найдена','Выбранный элемент справочника больше не существует или недоступен. Обновите таблицу и выберите существующее значение.')
    if code in ('23505','SQLITE_CONSTRAINT_UNIQUE','SQLITE_CONSTRAINT_PRIMARYKEY') or 'unique constraint' in low or 'duplicate key' in low:
        return ('Такая запись уже есть','Повторяется уникальное значение (например, артикул, номер документа или название). Проверьте данные и введите другое значение.')
    if code in ('23502','SQLITE_CONSTRAINT_NOTNULL') or 'not null constraint' in low:
        return ('Не заполнено обязательное поле','Проверьте поля, отмеченные звездочкой (*), и заполните их перед сохранением.')
    if code in ('23514','SQLITE_CONSTRAINT_CHECK') or 'check constraint' in low:
        return ('Значение не соответствует правилам','Проверьте количество, цены, даты и другие ограничения. Введите допустимые значения и повторите операцию.')
    if code=='22001':return ('Слишком длинное значение','Сократите введенный текст до допустимой длины поля.')
    if code in ('22P02','22003','22007','22008'):
        return ('Некорректный формат','Проверьте числа, даты (ГГГГ-ММ-ДД) и значения из списков. Возможно, число превышает допустимый диапазон.')
    if code=='42501' or isinstance(exc,PermissionError) or 'permission denied' in low:
        return ('Недостаточно прав','У вашей роли нет разрешения на эту операцию. При необходимости обратитесь к администратору.')
    if code in ('42P01','42703','42883'):
        return ('Не найдена таблица, поле или функция','Проверьте текст SQL-запроса, если ввели его вручную. Иначе обратитесь к администратору для проверки структуры базы и миграций.')
    if code in ('42601','42804','42803') or (context=='sql' and isinstance(exc,sqlite3.OperationalError)):
        return ('Ошибка SQL-запроса','Проверьте синтаксис запроса, имена полей и группировку. Исправьте запрос и выполните его снова.')
    if code in ('57014','55P03','40001','40P01') or 'database is locked' in low:
        return ('Операция не завершена','Сервер занят или превышено время ожидания. Повторите операцию через несколько секунд.')
    if isinstance(exc,ValueError):
        if 'invalid isoformat' in low:return ('Некорректная дата','Введите дату в формате ГГГГ-ММ-ДД, например 2026-01-15.')
        if raw and any('а'<=c.lower()<='я' or c.lower()=='ё' for c in raw):return ('Проверьте данные',raw)
        return ('Некорректные данные','Проверьте заполнение полей и повторите попытку.')
    if isinstance(exc,OSError):return ('Не удалось открыть или сохранить файл','Проверьте путь к файлу, права доступа и свободное место. Закройте файл, если он открыт в другой программе.')
    return ('Не удалось выполнить операцию','Данные не удалось обработать. Обновите таблицу или повторите действие. Если ошибка повторится, сообщите администратору: технический код записан в actions.log.')
