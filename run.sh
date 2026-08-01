#!/bin/bash
# ============================================================
#  Fleet Management - Локальный запуск
# ============================================================

echo "🚛 Starting Fleet Management Application..."
echo ""

# Переходим в директорию скрипта
cd "$(dirname "$0")"

# Проверяем наличие виртуального окружения
if [ ! -d "venv/Scripts" ]; then
    echo "❌ Virtual environment not found. Creating..."
    python -m venv venv
fi

# Активируем виртуальное окружение
echo "🔧 Activating virtual environment..."
source venv/Scripts/activate

# Устанавливаем зависимости
echo "📦 Installing dependencies..."
pip install -r requirements.txt

# Сбрасываем DATABASE_URL (если была установлена)
unset DATABASE_URL

# Применяем миграции
echo "🗄️ Applying database migrations..."
flask db upgrade

# Запускаем сервер
echo ""
echo "🚀 Server starting at http://127.0.0.1:5000"
echo "   Press Ctrl+C to stop"
echo ""
python wsgi.py