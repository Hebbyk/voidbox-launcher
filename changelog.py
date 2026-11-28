"""Patch notes shown inside the launcher (What's new). Newest first. One list of short lines per language;
a missing language falls back to English. Plain text, no markdown."""

NOTES = {
    "1.1.6": {
        "en": [
            "New: Storage and disk space (in Settings). See how big each instance is, move one to another drive, free up old undo data, and choose where new instances are created.",
            "New: updates download in the background. When one is ready, press Restart and update. Turn on \"Install updates when I close the launcher\" in Settings to skip even that.",
            "New: this What's new window. It opens by itself the first time a new version starts, and you can open it again from Settings.",
            "The desktop icon should now stay where you put it after an update.",
            "Mod updates now tick the mods a new version needs (and untick the ones that need it), and warn when a new version needs a mod you don't have.",
            "Duplicate no longer copies the undo data of Update modpack.",
        ],
        "ru": [
            "Новое: «Хранилище и место на диске» (в настройках). Видно, сколько занимает каждый экземпляр; можно переместить его на другой диск, освободить старые данные для отмены и выбрать, где создавать новые экземпляры.",
            "Новое: обновления скачиваются в фоне. Когда обновление готово, нажмите «Перезапустить и обновить». Включите в настройках «Устанавливать обновления при закрытии лаунчера», чтобы не нажимать и это.",
            "Новое: это окно «Что нового». Оно открывается само при первом запуске новой версии, а потом его можно открыть из настроек.",
            "Значок на рабочем столе теперь должен оставаться на месте после обновления.",
            "Обновления модов теперь отмечают моды, которые нужны новой версии (и снимают отметку с тех, кому они нужны), и предупреждают, если новой версии нужен мод, которого у вас нет.",
            "«Дублировать» больше не копирует данные для отмены обновления сборки.",
        ],
        "uk": [
            "Нове: «Сховище та місце на диску» (у налаштуваннях). Видно, скільки займає кожен екземпляр; можна перемістити його на інший диск, звільнити старі дані для скасування й обрати, де створювати нові екземпляри.",
            "Нове: оновлення завантажуються у фоні. Коли оновлення готове, натисніть «Перезапустити й оновити». Увімкніть у налаштуваннях «Встановлювати оновлення під час закриття лаунчера», щоб не натискати й цього.",
            "Нове: це вікно «Що нового». Воно відкривається саме під час першого запуску нової версії, а потім його можна відкрити з налаштувань.",
            "Значок на робочому столі тепер має залишатися на місці після оновлення.",
            "Оновлення модів тепер відзначають моди, потрібні новій версії (і знімають позначку з тих, кому вони потрібні), і попереджають, якщо новій версії потрібен мод, якого у вас немає.",
            "«Дублювати» більше не копіює дані для скасування оновлення збірки.",
        ],
    },
    "1.1.5": {
        "en": [
            "New: Update modpack (in Manage instance). Moves a modpack to another version in place, shows what will change first, keeps your worlds and the configs you edited, makes the mods folder match the new pack exactly, and can be undone.",
            "Modpacks installed from search now remember which modpack page they came from. For older instances you pick the page once.",
        ],
        "ru": [
            "Новое: «Обновить сборку» (в управлении экземпляром). Переводит сборку на другую версию на месте, сначала показывает, что изменится, сохраняет ваши миры и изменённые вами настройки, приводит папку модов в точное соответствие с новой сборкой, и это можно отменить.",
            "Сборки, установленные через поиск, теперь запоминают, с какой страницы они взяты. Для старых экземпляров страницу нужно выбрать один раз.",
        ],
        "uk": [
            "Нове: «Оновити збірку» (в керуванні екземпляром). Переводить збірку на іншу версію на місці, спершу показує, що зміниться, зберігає ваші світи та змінені вами налаштування, приводить теку модів у точну відповідність до нової збірки, і це можна скасувати.",
            "Збірки, встановлені через пошук, тепер запам'ятовують, зі сторінки якої вони взяті. Для старих екземплярів сторінку потрібно обрати один раз.",
        ],
    },
}
