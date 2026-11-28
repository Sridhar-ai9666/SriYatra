"""Tests for user profile photo upload/replace/remove/serve across all roles and vendor hotel directory."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.enums import Gender, Role
from app.core.security import create_access_token
from app.database import get_db
from app.main import app
from app.models.user import User
from app.models.vendor import Vendor
from app.services import storage

TENANT = "designboxed"


@pytest.fixture
def client(db):
    def same_session():
        yield db

    app.dependency_overrides[get_db] = same_session
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_db, None)


def _auth(user: User) -> dict[str, str]:
    tok, _ = create_access_token(user_id=user.id, role=str(user.role), tenant_id=user.tenant_id)
    return {"Authorization": f"Bearer {tok}"}


# Minimal valid 1x1 PNG bytes
_TINY_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc`\xf8\xff\xff?"
    b"\x00\x05\xfe\x02\xfe\xa75\x81\x84\x00\x00\x00\x00IEND\xaeB`\x82"
)


def test_profile_avatar_upload_change_serve_and_remove(client: TestClient, db, tmp_path, monkeypatch):
    monkeypatch.setattr(storage.settings, "upload_dir", str(tmp_path))

    vendor = Vendor(tenant_id=TENANT, name="Vendor Co", kind="HOTEL")
    db.add(vendor)
    db.commit()

    staff = User(
        tenant_id=TENANT,
        email="staff.avatar@designboxed.com",
        full_name="Staff One",
        role=Role.GROUND_STAFF,
        gender=Gender.MALE,
        password_hash="x",
    )
    manager = User(
        tenant_id=TENANT,
        email="mgr.avatar@designboxed.com",
        full_name="Manager One",
        role=Role.MANAGER,
        gender=Gender.FEMALE,
        password_hash="x",
    )
    vendor_user = User(
        tenant_id=TENANT,
        email="vnd.avatar@designboxed.com",
        full_name="Vendor Rep",
        role=Role.VENDOR,
        gender=Gender.MALE,
        vendor_id=vendor.id,
        password_hash="x",
    )
    db.add_all([staff, manager, vendor_user])
    db.commit()

    # Upload initial photo as staff
    up1 = client.post(
        "/auth/me/avatar",
        headers=_auth(staff),
        files={"file": ("selfie.png", _TINY_PNG, "image/png")},
    )
    assert up1.status_code == 200, up1.text
    assert up1.json()["has_avatar"] is True

    db.refresh(staff)
    first_path = Path(tmp_path) / staff.avatar_path
    assert first_path.is_file()
    assert staff.avatar_path.startswith(f"avatars/{staff.id}/")

    # Vendor and Manager can upload photos too
    up_v = client.post(
        "/auth/me/avatar",
        headers=_auth(vendor_user),
        files={"file": ("vendor.png", _TINY_PNG, "image/png")},
    )
    assert up_v.status_code == 200
    assert up_v.json()["has_avatar"] is True

    up_m = client.post(
        "/auth/me/avatar",
        headers=_auth(manager),
        files={"file": ("mgr.png", _TINY_PNG, "image/png")},
    )
    assert up_m.status_code == 200
    assert up_m.json()["has_avatar"] is True

    # Serve endpoint returns image bytes for same-tenant authenticated users
    got = client.get(f"/users/{staff.id}/avatar", headers=_auth(manager))
    assert got.status_code == 200
    assert got.headers["content-type"] == "image/png"
    assert got.content == _TINY_PNG

    # Change photo deletes old file and writes new file
    up2 = client.post(
        "/auth/me/avatar",
        headers=_auth(staff),
        files={"file": ("selfie2.png", _TINY_PNG, "image/png")},
    )
    assert up2.status_code == 200
    db.refresh(staff)
    second_path = Path(tmp_path) / staff.avatar_path
    assert second_path.is_file()
    assert not first_path.exists()

    # Invalid file type rejected
    bad = client.post(
        "/auth/me/avatar",
        headers=_auth(staff),
        files={"file": ("doc.txt", b"hello", "text/plain")},
    )
    assert bad.status_code == 415

    # Remove deletes file cleanly
    rm = client.delete("/auth/me/avatar", headers=_auth(staff))
    assert rm.status_code == 200
    assert rm.json()["has_avatar"] is False
    assert not second_path.exists()
    assert client.get(f"/users/{staff.id}/avatar", headers=_auth(manager)).status_code == 404
