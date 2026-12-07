import os
os.environ.setdefault("DATABASE_URL", "sqlite://")

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Column, Integer, MetaData, String, Table, create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import api
from controllers.ImplementersController import router
from database.database import get_db
from dependencies.auth_dependency import get_current_user_oid
from entity.implementers import Implementers
def test_implementadora_create_list_update_and_validation():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    metadata = MetaData()
    Table(
        "implementers", metadata,
        *[Column(column.name, Integer if column.primary_key else column.type,
                 primary_key=column.primary_key)
          if column.name != "description" else Column("description", String)
          for column in Implementers.__table__.columns],
    )
    Table("implementer_types", metadata, Column("id", Integer, primary_key=True),
          Column("name", String), Column("created_at", String), Column("updated_at", String))
    metadata.create_all(engine)
    db = Session(engine)
    db.execute(metadata.tables["implementer_types"].insert().values(id=1, name="Nacional"))
    db.commit()
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user_oid] = lambda: "usuario"
    payload = {
        "name": "Entidad", "acronym": "ENT", "description": "Descripción",
        "identification_type": 1, "identification_number": "9223372036854775807",
        "identification_dv": 3, "address": "Calle 1", "phone": "001234",
        "email": "correo@example.org", "web_page": "example.org",
        "manager": "Representante", "is_international": True,
        "type_id": 1, "sicof_name": "Sicof",
    }
    try:
        with TestClient(app) as client:
            response = client.post("/implementadoras", json=payload)
            assert response.status_code == 200, response.text
            id = response.json()["identity"]
            for url in (f"/implementadoras/{id}", "/implementadoras"):
                response = client.get(url)
                assert response.status_code == 200, response.text
                item = response.json() if url.endswith(str(id)) else response.json()[0]
                for field, value in payload.items():
                    assert item[field] == value
                assert item["implementer_type_name"] == "Nacional"
            payload.update(name="Entidad actualizada", acronym="NUEVA", description=None,
                           identification_number=None, is_international=False, type_id=None)
            response = client.put(f"/implementadoras/{id}", json=payload)
            assert response.status_code == 200, response.text
            item = client.get(f"/implementadoras/{id}").json()
            for field, value in payload.items():
                assert item[field] == value
            assert client.post("/implementadoras", json=payload).status_code == 400
            assert client.put("/implementadoras/999", json=payload).status_code == 404
            assert client.post("/implementadoras", json={**payload, "identification_dv": 10}).status_code == 422
            assert client.post("/implementadoras", json={**payload, "phone": "abc"}).status_code == 422
    finally:
        db.close()
        engine.dispose()
