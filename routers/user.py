"""
用户注册 / 登录 API
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from starlette import status

from db.system_mgt.user_dao import UserDao, CreateOrUpdateUserSchema
from utils.dependencies import get_db
from utils.jwt_utils import create_token
from utils.password_hash import get_hashed_password, verify_password

router = APIRouter(prefix="/api", tags=["用户管理"])
user_dao = UserDao()


# ─── 请求/响应模型 ───
class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=20, description="用户名")
    password: str = Field(..., min_length=6, max_length=100, description="密码")


class LoginRequest(BaseModel):
    username: str = Field(..., description="用户名")
    password: str = Field(..., description="密码")


class UserResponse(BaseModel):
    id: int
    username: str
    token: str


def _db_error():
    """返回统一的数据库连接错误"""
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="数据库服务不可用，请确保 MySQL 已启动",
    )


# ─── API 端点 ───

@router.post("/register", response_model=UserResponse)
def register(req: RegisterRequest, session: Session = Depends(get_db)):
    """用户注册"""
    try:
        existing = user_dao.get_user_by_username(session, req.username)
    except OperationalError:
        raise _db_error()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="用户名已存在",
        )

    try:
        hashed_pw = get_hashed_password(req.password)
        user = user_dao.create(session, CreateOrUpdateUserSchema(
            username=req.username,
            password=hashed_pw,
        ))
    except OperationalError:
        raise _db_error()

    token = create_token(f"user:{user.username}")
    return UserResponse(id=user.id, username=user.username, token=token)


@router.post("/login", response_model=UserResponse)
def login(req: LoginRequest, session: Session = Depends(get_db)):
    """用户登录"""
    try:
        user = user_dao.get_user_by_username(session, req.username)
    except OperationalError:
        raise _db_error()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
        )

    if not verify_password(req.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
        )

    token = create_token(f"user:{user.username}")
    return UserResponse(id=user.id, username=user.username, token=token)
