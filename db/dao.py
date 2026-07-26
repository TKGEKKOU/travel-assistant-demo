"""通用 CRUD DAO 基类"""
from typing import Any, Generic, List, TypeVar

from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel
from sqlalchemy import select, delete
from sqlalchemy.orm import Session

ModelType = TypeVar("ModelType")
CreateSchema = TypeVar("CreateSchema", bound=BaseModel)
UpdateSchema = TypeVar("UpdateSchema", bound=BaseModel)


class BaseDAO(Generic[ModelType, CreateSchema, UpdateSchema]):
    """通用数据访问对象基类"""

    model: type[ModelType]  # 具体的数据库模型类

    def get(self, session: Session) -> List[ModelType]:
        """查询所有模型对象"""
        return list(session.scalars(select(self.model)).all())

    def get_by_id(self, session: Session, pk: int) -> ModelType | None:
        """根据主键查询"""
        return session.get(self.model, pk)

    def create(self, session: Session, obj_in: CreateSchema) -> ModelType:
        """创建一条记录"""
        obj = self.model(**jsonable_encoder(obj_in))
        session.add(obj)
        session.commit()
        session.refresh(obj)
        return obj

    def update(self, session: Session, pk: int, obj_in: UpdateSchema) -> ModelType | None:
        """更新一条记录"""
        obj = self.get_by_id(session, pk)
        if not obj:
            return None
        update_data = obj_in.model_dump(exclude_unset=True)
        for key, val in update_data.items():
            setattr(obj, key, val)
        session.add(obj)
        session.commit()
        session.refresh(obj)
        return obj

    def delete(self, session: Session, pk: int) -> bool:
        """删除一条记录"""
        obj = self.get_by_id(session, pk)
        if not obj:
            return False
        session.delete(obj)
        session.commit()
        return True

    def count(self, session: Session) -> int:
        """返回数据总条数"""
        return session.query(self.model).count()

    def deletes(self, session: Session, ids: List[int]):
        """批量删除"""
        stmt = delete(self.model).where(self.model.id.in_(ids))
        session.execute(stmt)
        session.commit()
