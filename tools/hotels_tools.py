from datetime import date, datetime
from typing import Optional, Union

from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig

from tools import cursor
from tools.location_trans import transform_location

@tool
def search_hotels(
        location: Optional[str] = None,
        name: Optional[str] = None
) -> list[dict]:
    """
    根据位置、名称、价格层级、入住日期和退房日期搜索酒店。

    参数:
        location (Optional[str]): 酒店的位置。默认为None。
        name (Optional[str]): 酒店的名称。默认为None。

    返回:
        list[dict]: 包含匹配搜索条件的酒店信息的字典列表。
    """
    location = transform_location(location)
    query = "SELECT * FROM hotels WHERE 1=1"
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
def book_hotel(hotel_id: int, *, config: RunnableConfig = None) -> str:
    """
    通过ID预订酒店。

    参数:
        hotel_id (int): 要预订的酒店的ID。
        config (RunnableConfig, optional): 配置信息，包含乘客ID。

    返回:
        str: 表明酒店是否成功预订的消息。
    """
    passenger_id = str(config.get("configurable", {}).get("passenger_id", "")) if config else ""
    with cursor() as c:
        c.execute(
            "UPDATE hotels SET booked = 1, booked_by = ? WHERE id = ?",
            (passenger_id, hotel_id),
        )
        if c.rowcount > 0:
            return f"Hotel {hotel_id} 成功预定。"
        else:
            return f"未找到ID为 {hotel_id} 的酒店。"


@tool
def update_hotel(
        hotel_id: int,
        checkin_date: Optional[Union[datetime, date]] = None,
        checkout_date: Optional[Union[datetime, date]] = None,
) -> str:
    """
    根据ID更新酒店预订的入住和退房日期。

    参数:
        hotel_id (int): 要更新的酒店预订的ID。
        checkin_date (Optional[Union[datetime, date]]): 酒店的新入住日期。默认为None。
        checkout_date (Optional[Union[datetime, date]]): 酒店的新退房日期。默认为None。

    返回:
        str: 表明酒店预订是否成功更新的消息。
    """
    with cursor() as c:
        if checkin_date:
            c.execute(
                "UPDATE hotels SET checkin_date = ? WHERE id = ?", (checkin_date, hotel_id)
            )
        if checkout_date:
            c.execute(
                "UPDATE hotels SET checkout_date = ? WHERE id = ?", (checkout_date, hotel_id)
            )
        if c.rowcount > 0:
            return f"Hotel {hotel_id} 成功更新。"
        else:
            return f"未找到ID为 {hotel_id} 的酒店。"


@tool
def cancel_hotel(hotel_id: int, *, config: RunnableConfig = None) -> str:
    """
    根据ID取消酒店预订。

    参数:
        hotel_id (int): 要取消的酒店预订的ID。
        config (RunnableConfig, optional): 配置信息，包含乘客ID。

    返回:
        str: 表明酒店预订是否成功取消的消息。
    """
    passenger_id = str(config.get("configurable", {}).get("passenger_id", "")) if config else ""
    with cursor() as c:
        c.execute(
            "UPDATE hotels SET booked = 0, booked_by = NULL WHERE id = ? AND booked_by = ?",
            (hotel_id, passenger_id),
        )
        if c.rowcount > 0:
            return f"Hotel {hotel_id} 成功取消。"
        else:
            return f"未找到ID为 {hotel_id} 的酒店或该预订不属于您。"
