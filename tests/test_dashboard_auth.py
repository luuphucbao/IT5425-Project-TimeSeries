# test_dashboard_auth.py - Kiểm thử đăng nhập, phân quyền (RBAC) và cổng xác thực của Phần 8
# Nhóm 8 - IT5425. Các ca kiểm thử này KHÔNG cần CSDL Gold.

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
P08_DIR = PROJECT_ROOT / "src" / "08_web_dashboard"
APP_PATH = str(P08_DIR / "app.py")

if str(P08_DIR) in sys.path:
    sys.path.remove(str(P08_DIR))
sys.path.insert(0, str(P08_DIR))
for _m in ["auth"]:
    if _m in sys.modules and "08_web_dashboard" not in str(getattr(sys.modules[_m], "__file__", "")):
        del sys.modules[_m]

import auth  # noqa: E402

AppTest = pytest.importorskip("streamlit.testing.v1").AppTest


# ------------------------------------------------------------------------------
# 1. Băm & xác thực mật khẩu
# ------------------------------------------------------------------------------
def test_hash_is_salted_and_verifiable():
    h1 = auth.hash_password("bi-mat")
    h2 = auth.hash_password("bi-mat")
    assert h1 != h2, "Cùng mật khẩu phải cho hash khác nhau nhờ salt ngẫu nhiên"
    assert auth.verify_password("bi-mat", h1)
    assert not auth.verify_password("sai", h1)
    assert not auth.verify_password("bi-mat", "chuoi-hong")


def test_demo_accounts_and_roles():
    admin = auth.authenticate("admin", "admin@2026", auth.DEMO_USERS)
    analyst = auth.authenticate("ANALYST ", "analyst@2026", auth.DEMO_USERS)
    assert admin["role"] == auth.ROLE_ADMIN
    assert analyst["role"] == auth.ROLE_BUSINESS
    assert "password_hash" not in admin
    assert auth.authenticate("admin", "sai", auth.DEMO_USERS) is None
    assert auth.authenticate("khong-ton-tai", "x", auth.DEMO_USERS) is None


def test_rbac_least_privilege():
    assert auth.allowed_modes(auth.ROLE_BUSINESS) == ["business"]
    assert auth.allowed_modes(auth.ROLE_ADMIN) == ["business", "governance"]
    assert not auth.can_access_mode(auth.ROLE_BUSINESS, "governance")
    assert auth.can_access_mode(auth.ROLE_ADMIN, "governance")
    assert auth.allowed_modes("unknown") == []


def test_unknown_role_is_rejected():
    users = {"x": {"role": "superuser", "password_hash": auth.hash_password("p")}}
    assert auth.authenticate("x", "p", users) is None


# ------------------------------------------------------------------------------
# 2. Cổng đăng nhập trên ứng dụng thật (AppTest chạy headless)
# ------------------------------------------------------------------------------
def _login(at, username, password):
    at.text_input[0].input(username)
    at.text_input[1].input(password)
    at.button[0].click()
    return at.run(timeout=60)


def test_login_page_is_shown_before_any_data_access():
    at = AppTest.from_file(APP_PATH, default_timeout=60).run()
    assert not at.exception
    assert len(at.text_input) == 2
    assert "auth_user" not in at.session_state


def test_wrong_password_shows_error_and_counts_attempts():
    at = AppTest.from_file(APP_PATH, default_timeout=60).run()
    at = _login(at, "admin", "sai-mat-khau")
    assert any("không đúng" in e.value for e in at.error)
    assert at.session_state["auth_failed_attempts"] == 1
    assert "auth_user" not in at.session_state


def test_lockout_after_max_failed_attempts():
    at = AppTest.from_file(APP_PATH, default_timeout=60).run()
    for _ in range(auth.MAX_FAILED_ATTEMPTS):
        at = _login(at, "admin", "sai")
    assert any("khóa tạm" in e.value for e in at.error)
    at = _login(at, "admin", "admin@2026")  # Đúng mật khẩu nhưng vẫn đang bị khóa
    assert "auth_user" not in at.session_state


@pytest.mark.parametrize(
    "username,password,role",
    [("analyst", "analyst@2026", "business"), ("admin", "admin@2026", "admin")],
)
def test_successful_login_sets_role(username, password, role):
    at = AppTest.from_file(APP_PATH, default_timeout=120).run()
    at = _login(at, username, password)
    assert at.session_state["auth_user"]["role"] == role
    assert at.session_state["view_mode"] == "business"


def test_business_user_cannot_force_governance_mode():
    at = AppTest.from_file(APP_PATH, default_timeout=120).run()
    at = _login(at, "analyst", "analyst@2026")
    # Giả lập người dùng tự sửa session_state để vào chế độ Quản trị
    at.session_state["view_mode"] = "governance"
    at = at.run(timeout=120)
    assert not any("Tab 5" in str(getattr(t, "value", "")) for t in at.markdown)
    assert at.session_state["auth_user"]["role"] == "business"
