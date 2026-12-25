"""Forward-only SQLAlchemy migrations. Apply before starting workers."""
from sqlalchemy import Table, Column, Integer, select
from .db import metadata, engine, restaurants, dishes
from .identity import users, sessions
from .commerce import carts, orders, groups
from .chat import chats

versions = Table("schema_versions",metadata,Column("revision",Integer,primary_key=True))
revisions = [(restaurants,dishes), (users,sessions), (carts,orders), (chats,), (groups,)]


def migrate(db=engine):
    with db.begin() as conn:
        versions.create(conn,checkfirst=True)
        applied = set(conn.scalars(select(versions.c.revision)))
        for revision,tables in enumerate(revisions,1):
            if revision not in applied:
                for table in tables:
                    table.create(conn,checkfirst=True)
                conn.execute(versions.insert().values(revision=revision))


if __name__ == "__main__":
    migrate()
