from sqlalchemy import create_engine, select, func, update
from backend.db import restaurants, dishes
from backend.seed import seed


def test_repeatable_catalogue():
    db = create_engine("sqlite://")
    assert seed(db) == (120, 3000)
    with db.begin() as conn:
        conn.execute(update(dishes).where(dishes.c.id == "D0001").values(price=1))
    assert seed(db) == (120, 3000)
    with db.connect() as conn:
        for table, count in [(restaurants, 120), (dishes, 3000)]:
            assert conn.scalar(select(func.count()).select_from(table)) == count
        assert conn.scalar(select(dishes.c.restaurant_id).where(dishes.c.id == "D0001")) == "R001"
        assert conn.scalar(select(dishes.c.price).where(dishes.c.id == "D0001")) == 343
        assert conn.scalar(select(func.count()).where(restaurants.c.is_open)) == 111
        assert "description" not in restaurants.c
