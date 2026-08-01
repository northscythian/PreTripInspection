#!/bin/bash
cd "$(dirname "$0")"

if [ ! -d "venv_bot" ]; then
    echo "🔧 Виртуальное окружение не найдено. Создаём..."
    python -m venv venv_bot
fi

echo "📦 Активируем окружение и устанавливаем зависимости..."
source venv_bot/Scripts/activate
pip install -r requirements.txt > /dev/null 2>&1

echo "🤖 Запускаем бота..."
python bot_async.py