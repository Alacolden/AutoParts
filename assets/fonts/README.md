# Японский шрифт для меню

`NotoSansJP-AutoParts.otf` — подмножество Noto Sans JP Regular из
[репозитория Noto CJK](https://github.com/notofonts/noto-cjk/blob/main/Sans/SubsetOTF/JP/NotoSansJP-Regular.otf).
Включены только символы русских и японских строк в `navigation_ui.py`.
Сведения об авторских правах сохранены в шрифте; лицензия в `OFL-NotoSansJP.txt`.
Приложение регистрирует шрифт в своём процессе на Linux. Установка в систему не нужна.

Если японские строки изменятся, обновить подмножество из оригинального OTF:
`python -m fontTools.subset NotoSansJP-Regular.otf --text-file=navigation_ui.py --output-file=assets/fonts/NotoSansJP-AutoParts.otf --name-IDs='*'`
