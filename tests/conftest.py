import pytest
from sqlalchemy import create_engine
from backend.seed import seed
from backend.migrate import migrate
from backend import api, identity


@pytest.fixture
def db(tmp_path, monkeypatch):
    db = create_engine("sqlite:///"+str(tmp_path/"test.db"))
    migrate(db)
    migrate(db)
    seed(db)
    for module in (api,identity):
        monkeypatch.setattr(module,"engine",db)
    yield db
    db.dispose()
