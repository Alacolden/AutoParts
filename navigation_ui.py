"""Presentation only: top-bar icons and local Japanese labels."""
import ctypes
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageTk

# Lines for 16 x 16 icons. One icon per stable menu key.
ICON_LINES = {
    'home': [[(1, 7), (8, 1), (15, 7)], [(3, 6), (3, 14), (7, 14), (7, 10), (10, 10), (10, 14), (13, 14), (13, 6)]],
    'group:0': [[(2, 2), (6, 2), (8, 4), (10, 2), (14, 2), (14, 12), (10, 12), (8, 14), (6, 12), (2, 12), (2, 2)], [(8, 4), (8, 14)]],
    'group:1': [[(1, 5), (10, 5), (10, 11), (1, 11), (1, 5)], [(10, 7), (13, 7), (15, 9), (15, 11), (10, 11)], [(4, 11), (4, 14)], [(12, 11), (12, 14)]],
    'group:2': [[(1, 2), (3, 2), (5, 10), (13, 10), (15, 4), (4, 4)], [(6, 13), (6, 14)], [(12, 13), (12, 14)]],
    'group:3': [[(2, 5), (8, 2), (14, 5), (14, 12), (8, 15), (2, 12), (2, 5), (8, 8), (14, 5)], [(8, 8), (8, 15)]],
    'group:4': [[(6, 2), (10, 2), (11, 5), (9, 8), (7, 8), (5, 5), (6, 2)], [(2, 14), (2, 12), (5, 10), (11, 10), (14, 12), (14, 14), (2, 14)]],
    'group:5': [[(3, 2), (13, 2), (13, 14), (3, 14), (3, 2)], [(6, 5), (10, 5)], [(6, 8), (10, 8)], [(6, 11), (10, 11)]],
    'documents': [[(3, 1), (9, 1), (13, 5), (13, 15), (3, 15), (3, 1)], [(9, 1), (9, 5), (13, 5)], [(6, 8), (10, 8)], [(6, 11), (10, 11)]],
    'analytics': [[(2, 2), (2, 14), (14, 14)], [(5, 11), (5, 8)], [(8, 11), (8, 5)], [(11, 11), (11, 2)]],
    'misc': [[(3, 3), (13, 3)], [(3, 8), (13, 8)], [(3, 13), (13, 13)], [(6, 1), (6, 5)], [(10, 6), (10, 10)], [(7, 11), (7, 15)]],
    'help': [[(5, 5), (5, 3), (7, 2), (10, 2), (12, 4), (12, 6), (8, 9), (8, 10)], [(8, 13), (8, 14)]],
}

JA_MENU = {
    'home': 'ホーム', 'group:0': 'マスター', 'group:1': '仕入', 'group:2': '販売',
    'group:3': '倉庫', 'group:4': '人事', 'group:5': '履歴',
    'documents': '帳票', 'analytics': '分析', 'misc': 'その他', 'help': 'ヘルプ',
    'table:country': '国', 'table:city': '都市', 'table:street': '通り',
    'table:qualification': '資格', 'table:position': '役職',
    'table:specialty': '専攻', 'table:profession': '職種', 'table:workplace': '勤務地',
    'table:structural_division': '部署', 'table:manufacturer': 'メーカー',
    'table:part': '部品', 'table:cell': '保管棚', 'table:supplier': '仕入先',
    'table:contract': '契約', 'table:supply': '入荷', 'table:defect': '不良品',
    'table:warehouse_placement': '棚別在庫', 'table:customer': '顧客',
    'table:orders': '注文', 'table:order_item': '注文明細',
    'table:product_request': '購入リクエスト', 'table:request_item': 'リクエスト明細',
    'table:worker': '従業員', 'table:employment_book_record': '職歴',
    'table:deleted_parts': '削除済み部品', 'dashboard': 'ダッシュボード',
    'settings': '設定', 'password': 'パスワードを変更',
    'guide': '利用ガイド', 'about': 'このアプリについて', 'manual_sql': '手動 SQL',
    'language': 'Русский (ロシア語)',
    'doc:Поставщики и объем поставок': '仕入先と入荷数量',
    'doc:Расценки и сроки поставок': '仕入価格と納期',
    'doc:Покупатели и приобретенные товары': '顧客と購入商品',
    'doc:Инвентаризационная ведомость': '棚卸表',
    'doc:Топ-10 продаваемых деталей': '販売数上位10部品',
    'doc:Недорогие поставщики (средняя цена)': '低価格の仕入先（平均価格）',
    'doc:Брак по поставщикам': '仕入先別の不良品',
    'doc:Реализация за период': '期間別売上',
    'doc:Ведомость заказов (не кассовый отчет)': '注文一覧（会計帳票ではありません）',
    'doc:Свободные ячейки': '空き棚',
    'doc:Ожидаемые заявки': '対応待ちのリクエスト',
    'doc:Остатки без продаж за период': '期間中に販売のない在庫',
    'doc:Средние продажи за активный месяц': '販売のあった月の平均販売数',
    'doc:Итого ожидаемых заявок': '対応待ちリクエストの合計',
    'doc:Дни работы сотрудника (ЛР4, PostgreSQL)': '従業員の勤務日数（実習4、PostgreSQL）',
    'doc:Позиции заказов — сверка сумм': '注文明細と合計金額の照合',
}

JA_HOME = {
    'Рабочий стол': 'ホーム画面',
    'Частые действия доступны сразу. Для остальных выберите раздел в верхней панели.':
        'よく使う項目を表示しています。他の機能は上のメニューから選べます。',
    'Выберите нужный пункт. Здесь показано только то, что доступно вашей роли.':
        '項目を選んでください。利用できる機能のみ表示しています。',
    'История заказов': '注文履歴',
    'Просмотр заказов и состава покупки.': '注文と明細を確認します。',
    'Заявки покупателей': '購入リクエスト',
    'Ожидающие заявки, выдача товара или отмена.': '対応待ちの確認、引き渡し、取り消し。',
    'Поставки': '入荷', 'Просмотр и приёмка партий на склад.': '入荷履歴の確認と受け入れ。',
    'Каталог запчастей': '部品カタログ',
    'Артикулы, производители и цены.': '品番、メーカー、価格。',
    'Складские остатки': '在庫', 'Проверка наличия по ячейкам.': '棚別の在庫を確認します。',
    'Аналитика': '分析',
    'Продажи, спрос, поставки и остатки на графиках.': '販売、需要、入荷、在庫をグラフで表示します。',
    'Открыть  →': '開く  →', 'Нет доступных действий для этой роли.': '利用できる機能はありません。',
    'Рабочие операции требуют обновления: выполните workflow_dates_v131.sql.':
        '業務機能を利用するには workflow_dates_v131.sql で更新してください。',
    'Готово': '準備完了', 'Выйти': 'ログアウト',
}


def label(japanese, russian, key=None):
    """Only change what is displayed; keep the original keys and data."""
    if not japanese:
        return russian
    return JA_MENU.get(key, russian) if key is not None else JA_HOME.get(russian, russian)


def menu_icon(master, key):
    lines = ICON_LINES.get(key)
    if lines is None:
        return None
    image = Image.new('RGBA', (16, 16))
    draw = ImageDraw.Draw(image)
    for points in lines:
        draw.line(points, fill='#cfe2ff', width=2)
    return ImageTk.PhotoImage(image, master=master)



def load_japanese_font():
    """Make the bundled fallback available to Tk on Arch, not to other apps."""
    path = Path(__file__).parent / 'assets/fonts/NotoSansJP-AutoParts.otf'
    try:
        fc = ctypes.CDLL('libfontconfig.so.1')
    except OSError:
        return False  # On other platforms Tk uses available system fonts.
    fc.FcConfigGetCurrent.restype = ctypes.c_void_p
    fc.FcConfigAppFontAddFile.argtypes = (ctypes.c_void_p, ctypes.c_char_p)
    fc.FcConfigAppFontAddFile.restype = ctypes.c_int
    return bool(fc.FcConfigAppFontAddFile(fc.FcConfigGetCurrent(), os.fsencode(path)))
