from typing import List

from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from db.dao import BaseDAO
from db.system_mgt.models import UserModel


class CreateOrUpdateUserSchema(BaseModel):
    """用户创建/更新请求模型"""
    username: str = Field(..., min_length=2, max_length=20)
    password: str = Field(..., min_length=6, max_length=200)
    phone: str | None = None
    email: str | None = None
    real_name: str | None = None
    icon: str | None = None
    dept_id: int | None = None


class UserDao(BaseDAO[UserModel, CreateOrUpdateUserSchema, CreateOrUpdateUserSchema]):
    """
    用户数据访问对象
    """
    model = UserModel
    # 获取 Model 中实际存在的列名
    _model_columns = {c.name for c in UserModel.__table__.columns}

    def get_user_by_username(self, session: Session, username: str) -> UserModel | None:
        """根据用户名查询用户"""
        stmt = select(self.model).where(self.model.username == username)
        return session.execute(stmt).scalars().first()

    def search_user(self, session: Session, uid: int = None, username: str = None, real_name: str = None):
        """根据条件查询用户列表"""
        q = session.query(self.model)
        if uid:
            q = q.filter(self.model.id == uid)
        if username:
            q = q.filter(self.model.username == username)
        if real_name:
            q = q.filter(self.model.real_name.like(f'%{real_name}%'))
        return q

    def deletes(self, session: Session, ids: List[int]):
        """批量删除用户（含角色关联清理）"""
        session.execute(text('delete from t_user_role where user_id in :ids'), {'ids': ids})
        super().deletes(session, ids)

    def create(self, session: Session, obj_in: CreateOrUpdateUserSchema) -> UserModel:
        """插入用户（只保留模型存在的字段）"""
        data = {k: v for k, v in jsonable_encoder(obj_in).items() if k in self._model_columns}
        obj = self.model(**data)
        session.add(obj)
        session.commit()
        return obj

    def update(self, session: Session, pk: int, obj_in: CreateOrUpdateUserSchema) -> UserModel | None:
        """更新用户"""
        obj = self.get_by_id(session, pk)
        if not obj:
            return None
        update_data = {k: v for k, v in obj_in.model_dump(exclude_unset=True).items() if k in self._model_columns}
        for key, val in update_data.items():
            setattr(obj, key, val)
        session.add(obj)
        session.commit()
        session.refresh(obj)
        return obj
