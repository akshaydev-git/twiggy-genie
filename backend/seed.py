"""Bootstrap a local database or refresh an existing catalogue."""
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from .catalogue import load
from .db import engine, metadata, restaurants, dishes


def seed(db=engine):
    places, items, _ = load()
    insert = {"sqlite": sqlite_insert, "postgresql": pg_insert}[db.dialect.name]
    with db.begin() as conn:
        metadata.create_all(conn)
        for table, records in [(restaurants, places), (dishes, items)]:
            # Explicit projection drops untrusted text and any unexpected fields.
            rows = [{key: row[key] for key in table.c.keys()} for row in records]
            stmt = insert(table)
            conn.execute(stmt.on_conflict_do_update(
                index_elements=["id"],
                set_={key: stmt.excluded[key] for key in table.c.keys() if key != "id"},
            ), rows)
    return len(places), len(items)


if __name__ == "__main__":
    print("Restaurants and dishes seeded:", *seed())
