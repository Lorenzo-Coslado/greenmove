import os
from contextlib import closing, contextmanager

import psycopg2
from psycopg2.extras import RealDictCursor


@contextmanager
def cursor():
    """Une transaction par opération, avec fermeture même en cas d'erreur."""
    with closing(psycopg2.connect(os.environ["DATABASE_URL"])) as connection:
        with connection, connection.cursor(cursor_factory=RealDictCursor) as cur:
            yield cur
