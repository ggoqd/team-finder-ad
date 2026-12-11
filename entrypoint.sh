#!/bin/sh
set -e

# Ждём, пока PostgreSQL начнёт принимать соединения.
# docker-compose healthcheck обычно хватает, но на медленных машинах
# контейнер web может стартовать раньше, чем БД проснётся полностью.
if [ "$DATABASE_ENGINE" != "sqlite3" ]; then
    echo "Ждём PostgreSQL..."
    tries=0
    until python -c "
import os, sys
import psycopg
try:
    psycopg.connect(
        dbname=os.environ.get('POSTGRES_DB', 'team_finder'),
        user=os.environ.get('POSTGRES_USER', 'team_finder'),
        password=os.environ.get('POSTGRES_PASSWORD', 'team_finder'),
        host=os.environ.get('POSTGRES_HOST', 'db'),
        port=os.environ.get('POSTGRES_PORT', '5432'),
        connect_timeout=3,
    ).close()
except Exception:
    sys.exit(1)
" 2>/dev/null; do
        tries=$((tries + 1))
        if [ "$tries" -ge 30 ]; then
            echo "PostgreSQL недоступен после 30 попыток — выходим."
            exit 1
        fi
        sleep 2
    done
    echo "PostgreSQL готов."
fi

echo "Применяем миграции..."
python manage.py migrate --noinput

echo "Собираем статику..."
python manage.py collectstatic --noinput

echo "Запускаем Gunicorn..."
exec gunicorn team_finder.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 3 \
    --access-logfile - \
    --error-logfile -
