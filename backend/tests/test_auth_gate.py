from app.core.db import db_session
from app.services.demo_seed import DEMO_EMAIL


def test_demo_login_is_forbidden_when_disabled_and_does_not_seed_demo(client, test_settings) -> None:
    response = client.post("/api/v1/auth/demo-login")

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "Demo login is disabled. Please register or sign in with your farmer account."
    )
    with db_session(test_settings.db_path) as conn:
        seeded_demo = conn.execute(
            "SELECT id FROM auth_users WHERE email = ?", (DEMO_EMAIL,)
        ).fetchone()
    assert seeded_demo is None
