# ==============================================================================
# TỆP: src/08_web_dashboard/auth.py
# PHÂN HỆ: Phần 8 — Kiến trúc Web Dashboard Tập trung
# PHỤ TRÁCH: Nguyễn Hữu Dũng (20235052) | Nhóm 8 — IT5425
# VAI TRÒ: Đăng nhập & phân quyền theo vai trò (RBAC): Chuyên viên Nghiệp vụ vs. Quản trị viên.
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P8-AUTH-HASH]    Băm mật khẩu PBKDF2-HMAC-SHA256 + salt, so sánh hằng thời gian
#   - [P8-AUTH-RBAC]    Ánh xạ vai trò -> chế độ khung nhìn được phép (least privilege)
#   - [P8-AUTH-LOCKOUT] Khóa tạm sau nhiều lần sai & hết hạn phiên khi không thao tác
# ==============================================================================
"""
Mô-đun xác thực cho Web Dashboard.

Thiết kế:
- Không lưu mật khẩu dạng rõ: mỗi tài khoản chỉ lưu chuỗi băm
  ``pbkdf2_sha256$<số vòng lặp>$<salt hex>$<hash hex>``.
- Danh sách tài khoản đọc từ ``.streamlit/secrets.toml`` (mục ``[auth.users.<tên>]``);
  nếu không có thì dùng 2 tài khoản DEMO bên dưới để chạy thử khi bảo vệ đồ án.
- Phân quyền theo nguyên tắc đặc quyền tối thiểu: vai trò ``business`` chỉ thấy 4 Tab
  nghiệp vụ; chỉ ``admin`` mới mở được Tab 5–6 (nạp API, Retrain VAR, Reset Sandbox).

Sinh chuỗi băm cho mật khẩu mới:
    python src/08_web_dashboard/auth.py hash "<mật khẩu>"
"""

import hashlib
import hmac
import secrets
import sys
import time
from typing import Any, Dict, List, Mapping, Optional

try:
    import streamlit as st
    HAS_STREAMLIT = True
except ImportError:
    HAS_STREAMLIT = False

# ------------------------------------------------------------------------------
# 1. CẤU HÌNH VAI TRÒ & CHÍNH SÁCH PHIÊN
# ------------------------------------------------------------------------------
ROLE_BUSINESS = "business"
ROLE_ADMIN = "admin"

# [P8-AUTH-RBAC] Vai trò -> danh sách chế độ khung nhìn (khóa trong MODES_CONFIG)
ROLE_PERMISSIONS: Dict[str, List[str]] = {
    ROLE_BUSINESS: ["business"],
    ROLE_ADMIN: ["business", "governance"],
}

ROLE_LABELS: Dict[str, str] = {
    ROLE_BUSINESS: "Chuyên viên Nghiệp vụ",
    ROLE_ADMIN: "Quản trị viên Hệ thống",
}

PBKDF2_ITERATIONS = 240_000
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_SECONDS = 60
SESSION_TIMEOUT_SECONDS = 30 * 60

# Tài khoản DEMO (mật khẩu: analyst@2026 / admin@2026). Chỉ dùng khi chưa cấu hình
# secrets.toml; khi triển khai thật phải thay bằng chuỗi băm riêng.
DEMO_USERS: Dict[str, Dict[str, str]] = {
    "analyst": {
        "display_name": "Chuyên viên Phân tích",
        "role": ROLE_BUSINESS,
        "password_hash": "pbkdf2_sha256$240000$8446322655eddcc0c4ea00285556e899$"
                         "c2ba94862df61acb27dd544ef0d7a4d4b35e9600350643a1a0b5ba68b1d28d3b",
    },
    "admin": {
        "display_name": "Quản trị viên Dữ liệu",
        "role": ROLE_ADMIN,
        "password_hash": "pbkdf2_sha256$240000$2d2800109e54bda18095d9f2931b7010$"
                         "6917eaedc88f1e3c9fe365bd133dfa229f4b946bc7b7218897850720d4924cde",
    },
}


# ------------------------------------------------------------------------------
# 2. BĂM & KIỂM TRA MẬT KHẨU
# ------------------------------------------------------------------------------
# [P8-AUTH-HASH] Băm mật khẩu PBKDF2-HMAC-SHA256 + salt, so sánh hằng thời gian
def hash_password(password: str, salt_hex: Optional[str] = None, iterations: int = PBKDF2_ITERATIONS) -> str:
    """Băm mật khẩu bằng PBKDF2-HMAC-SHA256 với salt ngẫu nhiên 16 byte."""
    salt_hex = salt_hex or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), iterations)
    return f"pbkdf2_sha256${iterations}${salt_hex}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """So khớp mật khẩu với chuỗi băm đã lưu; dùng hmac.compare_digest chống tấn công đo thời gian."""
    try:
        algo, iter_str, salt_hex, hash_hex = stored_hash.split("$")
        if algo != "pbkdf2_sha256":
            return False
        candidate = hash_password(password, salt_hex=salt_hex, iterations=int(iter_str))
        return hmac.compare_digest(candidate.split("$")[3], hash_hex)
    except (ValueError, AttributeError):
        return False


# ------------------------------------------------------------------------------
# 3. NẠP DANH SÁCH TÀI KHOẢN & XÁC THỰC
# ------------------------------------------------------------------------------
def load_users() -> Dict[str, Dict[str, str]]:
    """Đọc tài khoản từ st.secrets['auth']['users'] nếu có, ngược lại dùng tài khoản DEMO."""
    if HAS_STREAMLIT:
        try:
            users_cfg = st.secrets["auth"]["users"]
            users = {str(k): dict(v) for k, v in users_cfg.items()}
            if users:
                return users
        except Exception:
            pass
    return DEMO_USERS


def is_using_demo_accounts() -> bool:
    """Cho biết hệ thống đang chạy bằng tài khoản DEMO (chưa cấu hình secrets.toml)."""
    return load_users() is DEMO_USERS


def authenticate(username: str, password: str, users: Optional[Mapping[str, Mapping[str, Any]]] = None) -> Optional[Dict[str, Any]]:
    """Trả về hồ sơ người dùng (không kèm hash) nếu đúng tài khoản/mật khẩu, ngược lại None."""
    users = users if users is not None else load_users()
    username = (username or "").strip().lower()
    record = users.get(username)
    if record is None:
        # Vẫn băm một lần để thời gian phản hồi không lộ tài khoản có tồn tại hay không
        verify_password(password or "", hash_password("dummy"))
        return None
    if not verify_password(password or "", str(record.get("password_hash", ""))):
        return None
    role = str(record.get("role", ROLE_BUSINESS))
    if role not in ROLE_PERMISSIONS:
        return None
    return {
        "username": username,
        "display_name": str(record.get("display_name", username)),
        "role": role,
    }


def allowed_modes(role: Optional[str]) -> List[str]:
    """Danh sách chế độ khung nhìn mà vai trò được phép truy cập."""
    return list(ROLE_PERMISSIONS.get(role or "", []))


def can_access_mode(role: Optional[str], mode: str) -> bool:
    """Kiểm tra quyền truy cập một chế độ khung nhìn."""
    return mode in allowed_modes(role)


# ------------------------------------------------------------------------------
# 4. QUẢN LÝ PHIÊN ĐĂNG NHẬP TRÊN STREAMLIT
# ------------------------------------------------------------------------------
_SESSION_USER = "auth_user"
_SESSION_LAST_SEEN = "auth_last_seen"
_SESSION_FAILS = "auth_failed_attempts"
_SESSION_LOCK_UNTIL = "auth_locked_until"


def get_current_user() -> Optional[Dict[str, Any]]:
    """Lấy người dùng hiện tại; tự đăng xuất nếu quá SESSION_TIMEOUT_SECONDS không thao tác."""
    if not HAS_STREAMLIT:
        return None
    user = st.session_state.get(_SESSION_USER)
    if user is None:
        return None
    now = time.time()
    last_seen = st.session_state.get(_SESSION_LAST_SEEN, now)
    if now - last_seen > SESSION_TIMEOUT_SECONDS:
        logout(reason="Phiên làm việc đã hết hạn do không thao tác trong 30 phút.")
        return None
    st.session_state[_SESSION_LAST_SEEN] = now
    return user


def logout(reason: Optional[str] = None) -> None:
    """Xóa thông tin đăng nhập và trạng thái giao diện gắn với người dùng."""
    if not HAS_STREAMLIT:
        return
    for key in [_SESSION_USER, _SESSION_LAST_SEEN, "nav_business", "nav_governance", "view_mode"]:
        st.session_state.pop(key, None)
    if reason:
        st.session_state["auth_notice"] = reason


def _attempt_login(username: str, password: str) -> Optional[str]:
    """Xử lý một lần đăng nhập; trả về thông báo lỗi hoặc None nếu thành công."""
    # [P8-AUTH-LOCKOUT] Khóa tạm sau nhiều lần sai
    now = time.time()
    locked_until = st.session_state.get(_SESSION_LOCK_UNTIL, 0.0)
    if now < locked_until:
        return f"Đăng nhập sai quá {MAX_FAILED_ATTEMPTS} lần. Vui lòng thử lại sau {int(locked_until - now)} giây."

    user = authenticate(username, password)
    if user is None:
        fails = st.session_state.get(_SESSION_FAILS, 0) + 1
        st.session_state[_SESSION_FAILS] = fails
        if fails >= MAX_FAILED_ATTEMPTS:
            st.session_state[_SESSION_LOCK_UNTIL] = now + LOCKOUT_SECONDS
            st.session_state[_SESSION_FAILS] = 0
            return f"Đăng nhập sai quá {MAX_FAILED_ATTEMPTS} lần. Tài khoản bị khóa tạm {LOCKOUT_SECONDS} giây."
        return f"Tên đăng nhập hoặc mật khẩu không đúng (còn {MAX_FAILED_ATTEMPTS - fails} lần thử)."

    st.session_state[_SESSION_FAILS] = 0
    st.session_state[_SESSION_USER] = user
    st.session_state[_SESSION_LAST_SEEN] = now
    st.session_state["view_mode"] = allowed_modes(user["role"])[0]
    return None


def render_login_page(palette: Dict[str, str]) -> None:
    """Hiển thị màn hình đăng nhập dạng thẻ ở giữa trang."""
    if not HAS_STREAMLIT:
        return

    notice = st.session_state.pop("auth_notice", None)
    _, center, _ = st.columns([1, 1.25, 1])
    with center:
        st.markdown(
            f"""
            <div class="p8-login-hero">
                <div class="p8-login-logo">IT5425</div>
                <h2>Hệ Thống Phân Tích Vĩ Mô &amp; Thị Trường</h2>
                <p>Đăng nhập để vào không gian làm việc theo vai trò của bạn</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if notice:
            st.info(notice)

        with st.form("p8_login_form", clear_on_submit=False, border=True):
            username = st.text_input("Tên đăng nhập", placeholder="vd: analyst hoặc admin")
            password = st.text_input("Mật khẩu", type="password")
            submitted = st.form_submit_button("Đăng nhập", type="primary", width="stretch")

        if submitted:
            error = _attempt_login(username, password)
            if error:
                st.error(error)
            else:
                st.rerun()

        st.markdown(
            f"""
            <div class="p8-role-grid">
                <div class="p8-role-card">
                    <b>{ROLE_LABELS[ROLE_BUSINESS]}</b>
                    <span>4 Tab kể chuyện: Thị trường, Phân rã STL, VAR &amp; What-if. Không có thao tác ghi dữ liệu.</span>
                </div>
                <div class="p8-role-card">
                    <b>{ROLE_LABELS[ROLE_ADMIN]}</b>
                    <span>Toàn bộ 6 Tab, gồm quản trị Lambda, Pandera Health, Retrain VAR và kiểm định tính dừng.</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if is_using_demo_accounts():
            st.caption(
                "Đang dùng tài khoản DEMO: `analyst` / `analyst@2026` (Nghiệp vụ) · "
                "`admin` / `admin@2026` (Quản trị). Cấu hình tài khoản thật trong `.streamlit/secrets.toml`."
            )


def render_user_badge(user: Dict[str, Any]) -> None:
    """Hiển thị thẻ người dùng và nút đăng xuất trong Sidebar."""
    if not HAS_STREAMLIT:
        return
    initials = "".join(part[0] for part in user["display_name"].split()[:2]).upper()
    st.markdown(
        f"""
        <div class="p8-user-badge">
            <div class="p8-avatar">{initials}</div>
            <div>
                <div class="p8-user-name">{user['display_name']}</div>
                <div class="p8-user-role">{ROLE_LABELS.get(user['role'], user['role'])}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("Đăng xuất", key="p8_logout_btn", width="stretch"):
        logout()
        st.rerun()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "hash":
        print(hash_password(sys.argv[2]))
    else:
        print('Cách dùng: python src/08_web_dashboard/auth.py hash "<mật khẩu>"')
