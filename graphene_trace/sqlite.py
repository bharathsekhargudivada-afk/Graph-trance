"""SQLite tuning for local dev (large DB in synced folders like Downloads/OneDrive)."""

from django.db.backends.signals import connection_created


def _configure_sqlite(sender, connection, **kwargs):
    if connection.vendor != 'sqlite':
        return
    with connection.cursor() as cursor:
        # DELETE mode avoids WAL corruption when the DB lives in a cloud-synced folder.
        cursor.execute('PRAGMA journal_mode=DELETE;')
        cursor.execute('PRAGMA synchronous=NORMAL;')
        cursor.execute('PRAGMA busy_timeout=30000;')
        cursor.execute('PRAGMA cache_size=-64000;')


connection_created.connect(_configure_sqlite)
