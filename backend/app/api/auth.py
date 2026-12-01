"""认证接口：注册 / 登录 / 登出 / 获取当前用户 / 账号管理。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.core.security import hash_password, verify_password, create_access_token
from app.db.session import get_db
from app.models import User
from app.schemas.auth import RegisterRequest, LoginRequest, TokenOut, UserOut

router = APIRouter(tags=["auth"])


def _user_out(user: User) -> UserOut:
    return UserOut(id=user.id, username=user.username, role=user.role, is_active=user.is_active)


@router.post("/auth/register", response_model=TokenOut)
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    """开放注册，新用户默认角色为 user（只读）。"""
    exists = db.query(User).filter(User.username == req.username).first()
    if exists:
        raise HTTPException(status_code=400, detail="用户名已存在")
    user = User(
        username=req.username,
        password_hash=hash_password(req.password),
        role="user",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user.username, user.role)
    return TokenOut(access_token=token, user=_user_out(user))


@router.post("/auth/login", response_model=TokenOut)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    """登录，校验用户名密码后签发 token。"""
    user = db.query(User).filter(User.username == req.username).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="账号已被禁用")
    token = create_access_token(user.username, user.role)
    return TokenOut(access_token=token, user=_user_out(user))


@router.post("/auth/logout")
def logout():
    """登出：JWT 无状态，前端丢弃 token 即可；此处返回成功标识。"""
    return {"message": "已登出"}


@router.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    """获取当前登录用户信息。"""
    return _user_out(user)


# --- 账号管理（仅超级管理员） ---


@router.get("/admin/users", response_model=list[UserOut])
def list_users(user: User = Depends(require_roles("super_admin")), db: Session = Depends(get_db)):
    """列出所有用户（超管）。"""
    return [_user_out(u) for u in db.query(User).order_by(User.id).all()]


@router.put("/admin/users/{username}/role")
def set_role(
    username: str,
    role: str,
    user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    """修改用户角色（超管）。role 取值 user/admin/super_admin。"""
    if role not in ("user", "admin", "super_admin"):
        raise HTTPException(status_code=400, detail="角色不合法")
    target = db.query(User).filter(User.username == username).first()
    if not target:
        raise HTTPException(status_code=404, detail="用户不存在")
    # 防止超管自己降级导致系统无超管
    if target.id == user.id and role != "super_admin":
        raise HTTPException(status_code=400, detail="不能降低自己的超级管理员权限")
    target.role = role
    db.commit()
    return {"message": "角色已更新", "username": username, "role": role}


@router.put("/admin/users/{username}/active")
def set_active(
    username: str,
    is_active: bool,
    user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    """启用/禁用用户（超管）。"""
    target = db.query(User).filter(User.username == username).first()
    if not target:
        raise HTTPException(status_code=404, detail="用户不存在")
    if target.id == user.id and not is_active:
        raise HTTPException(status_code=400, detail="不能禁用自己")
    target.is_active = is_active
    db.commit()
    return {"message": "状态已更新", "username": username, "is_active": is_active}
