#!/bin/sh
# Migrations run here because the host mounts the database volume only now.
set -e
python manage.py migrate --no-input
# One worker keeps memory use low. SQLite serializes writes.
exec gunicorn config.wsgi --bind 0.0.0.0:8000 --workers 1 --threads 2 \
    --worker-tmp-dir /dev/shm
