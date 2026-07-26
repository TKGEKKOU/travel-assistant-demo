from datetime import date, datetime
from typing import Optional, Union

from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig

from tools import cursor
from tools.location_trans import transform_location


@tool
def search_car_rentals(
        location: Optional[str] = None,
        name: Optional[str] = None
) -> list[dict]:
    """
    根据位置、名称、价格层级、开始日期和结束日期搜索汽车租赁信息。

    参数:
    - location (Optional[str]): 汽车租赁的位置。默认为None。
    - name (Optional[str]): 汽车租赁公司的名称。默认为None。
    返回:
    - list[dict]: 包含匹配搜索条件的汽车租赁信息的字典列表。
    """
    location = transform_location(location)
    query = "SELECT * FROM car_rentals WHERE 1=1"
    params = []

    if location:
        query += " AND location LIKE ?"
        params.append(f"%{location}%")
    if name:
        query += " AND name LIKE ?"
        params.append(f"%{name}%")

    with cursor() as c:
        c.execute(query, params)
        results = c.fetchall()
        return [
            dict(zip([column[0] for column in c.description], row)) for row in results
        ]


@tool
def book_car_rental(rental_id: int, *, config: RunnableConfig = None) -> str:
    """
    通过ID预订汽车租赁服务。

    参数:
    - rental_id (int): 要预订的汽车租赁服务的ID。
    - config (RunnableConfig, optional): 配置信息，包含乘客ID。

    返回:
    - str: 表明汽车租赁是否成功预订的消息。
    """
    passenger_id = str(config.get("configurable", {}).get("passenger_id", "")) if config else ""
    with cursor() as c:
        c.execute(
            "UPDATE car_rentals SET booked = 1, booked_by = ? WHERE id = ?",
            (passenger_id, rental_id),
        )
        if c.rowcount > 0:
            return f"汽车租赁 {rental_id} 成功预订。"
        else:
            return f"未找到ID为 {rental_id} 的汽车租赁服务。"


@tool
def update_car_rental(
        rental_id: int,
        start_date: Optional[Union[datetime, date]] = None,
        end_date: Optional[Union[datetime, date]] = None,
) -> str:
    """
    根据ID更新汽车租赁的开始和结束日期。

    参数:
        rental_id (int): 要更新的汽车租赁服务的ID。
        start_date (Optional[Union[datetime, date]]): 汽车租赁的新开始日期。默认为None。
        end_date (Optional[Union[datetime, date]]): 汽车租赁的新结束日期。默认为None。

    返回:
        str: 表明汽车租赁是否成功更新的消息。
    """
    with cursor() as c:
        if start_date:
            c.execute(
                "UPDATE car_rentals SET start_date = ? WHERE id = ?",
                (start_date, rental_id),
            )
        if end_date:
            c.execute(
                "UPDATE car_rentals SET end_date = ? WHERE id = ?", (end_date, rental_id)
            )
        if c.rowcount > 0:
            return f"汽车租赁 {rental_id} 成功更新。"
        else:
            return f"未找到ID为 {rental_id} 的汽车租赁服务。"


@tool
def cancel_car_rental(rental_id: int, *, config: RunnableConfig = None) -> str:
    """
    根据ID取消汽车租赁服务。

    参数:
        rental_id (int): 要取消的汽车租赁服务的ID。
        config (RunnableConfig, optional): 配置信息，包含乘客ID。

    返回:
        str: 表明汽车租赁是否成功取消的消息。
    """
    passenger_id = str(config.get("configurable", {}).get("passenger_id", "")) if config else ""
    with cursor() as c:
        c.execute(
            "UPDATE car_rentals SET booked = 0, booked_by = NULL WHERE id = ? AND booked_by = ?",
            (rental_id, passenger_id),
        )
        if c.rowcount > 0:
            return f"汽车租赁 {rental_id} 成功取消。"
        else:
            return f"未找到ID为 {rental_id} 的汽车租赁服务或该预订不属于您。"
