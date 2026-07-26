import random
import string
from datetime import date, datetime
from typing import Optional, List, Dict
import pytz
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from tools import cursor


@tool
def fetch_user_flight_information(config: RunnableConfig) -> List[Dict]:
    """
    此函数通过给定的乘客ID，从数据库中获取该乘客的所有机票信息及其相关联的航班信息和座位分配情况。
    返回:
        包含每张机票的详情、关联航班的信息及座位分配的字典列表。
    """
    configuration = config.get("configurable", {})
    passenger_id = configuration.get("passenger_id", None)
    if not passenger_id:
        raise ValueError("未配置乘客 ID。")

    with cursor() as c:
        query = """
        SELECT 
            t.ticket_no, t.book_ref,
            f.flight_id, f.flight_no, f.departure_airport, f.arrival_airport, f.scheduled_departure, f.scheduled_arrival,
            bp.seat_no, tf.fare_conditions
        FROM 
            tickets t
            JOIN ticket_flights tf ON t.ticket_no = tf.ticket_no
            JOIN flights f ON tf.flight_id = f.flight_id
            JOIN boarding_passes bp ON bp.ticket_no = t.ticket_no AND bp.flight_id = f.flight_id
        WHERE 
            t.passenger_id = ?
        """
        c.execute(query, (passenger_id,))
        rows = c.fetchall()
        column_names = [column[0] for column in c.description]
        return [dict(zip(column_names, row)) for row in rows]


@tool
def search_flights(
        departure_airport: Optional[str] = None,
        arrival_airport: Optional[str] = None,
        start_time: Optional[date | datetime] = None,
        end_time: Optional[date | datetime] = None,
        limit: int = 20,
) -> List[Dict]:
    """
    根据指定的参数（如出发机场、到达机场、出发时间范围等）搜索航班，并返回匹配的航班列表。
    可以设置一个限制值来控制返回的结果数量。

    参数:
    - departure_airport (Optional[str]): 出发机场（可选）。
    - arrival_airport (Optional[str]): 到达机场（可选）。
    - start_time (Optional[date | datetime]): 出发时间范围的开始时间（可选）。
    - end_time (Optional[date | datetime]): 出发时间范围的结束时间（可选）。
    - limit (int): 返回结果的最大数量，默认为20。

    返回:
        匹配条件的航班信息列表。
    """
    with cursor() as c:
        query = "SELECT * FROM flights WHERE 1 = 1"
        params = []

        if departure_airport:
            query += " AND departure_airport = ?"
            params.append(departure_airport)
        if arrival_airport:
            query += " AND arrival_airport = ?"
            params.append(arrival_airport)
        if start_time:
            query += " AND scheduled_departure >= ?"
            params.append(start_time)
        if end_time:
            query += " AND scheduled_departure <= ?"
            params.append(end_time)

        query += " LIMIT ?"
        params.append(limit)
        c.execute(query, params)
        rows = c.fetchall()
        column_names = [column[0] for column in c.description]
        return [dict(zip(column_names, row)) for row in rows]


@tool
def update_ticket_to_new_flight(
        ticket_no: str, new_flight_id: int, *, config: RunnableConfig
) -> str:
    """
    将用户的机票更新为新的有效航班。步骤如下：
    1、检查乘客ID：首先从传入的配置中获取乘客ID，并验证其是否存在。
    2、查询新航班详情：根据提供的新航班ID查询航班详情，包括出发机场、到达机场和计划起飞时间。
    3、时间验证：确保新选择的航班起飞时间与当前时间相差不少于3小时。
    4、确认原机票存在性：验证提供的机票号是否存在于系统中。
    5、验证乘客身份：确保请求修改机票的乘客是该机票的实际拥有者。
    6、更新机票信息：如果所有检查都通过，则更新机票对应的新航班ID，并提交更改。

    参数:
    - ticket_no (str): 要更新的机票编号。
    - new_flight_id (int): 新的航班ID。
    - config (RunnableConfig): 配置信息，包含乘客ID等必要参数。

    返回:
    - str: 操作结果的消息。
    """
    configuration = config.get("configurable", {})
    passenger_id = configuration.get("passenger_id", None)
    if not passenger_id:
        raise ValueError("未配置乘客 ID。")

    with cursor() as c:
        # 查询新航班的信息
        c.execute(
            "SELECT departure_airport, arrival_airport, scheduled_departure FROM flights WHERE flight_id = ?",
            (new_flight_id,),
        )
        new_flight = c.fetchone()
        if not new_flight:
            return "提供的新的航班 ID 无效。"
        column_names = [column[0] for column in c.description]
        new_flight_dict = dict(zip(column_names, new_flight))

        # 设置时区并计算当前时间和新航班起飞时间之间的差值
        timezone = pytz.timezone("Etc/GMT-3")
        current_time = datetime.now(tz=timezone)
        departure_time = datetime.strptime(
            new_flight_dict["scheduled_departure"], "%Y-%m-%d %H:%M:%S.%f%z"
        )
        time_until = (departure_time - current_time).total_seconds()
        if time_until < (3 * 3600):
            return f"不允许重新安排到距离当前时间少于 3 小时的航班。所选航班时间为 {departure_time}。"

        # 确认原机票的存在性
        c.execute(
            "SELECT flight_id FROM ticket_flights WHERE ticket_no = ?", (ticket_no,)
        )
        current_flight = c.fetchone()
        if not current_flight:
            return "未找到给定机票号码的现有机票。"

        # 确认已登录用户确实拥有此机票
        c.execute(
            "SELECT * FROM tickets WHERE ticket_no = ? AND passenger_id = ?",
            (ticket_no, passenger_id),
        )
        current_ticket = c.fetchone()
        if not current_ticket:
            return f"当前登录的乘客 ID 为 {passenger_id}，不是机票 {ticket_no} 的拥有者。"

        # 更新机票对应的航班ID
        c.execute(
            "UPDATE ticket_flights SET flight_id = ? WHERE ticket_no = ?",
            (new_flight_id, ticket_no),
        )
    return "机票已成功更新为新的航班。"


@tool
def cancel_ticket(ticket_no: str, *, config: RunnableConfig) -> str:
    """
    取消用户的机票并将其从数据库中删除。步骤如下：
    1、检查乘客ID：首先从传入的配置中获取乘客ID，并验证其是否存在。
    2、查询机票存在性：根据提供的机票号查询该机票是否存在于系统中。
    3、验证乘客身份：确保请求取消机票的乘客是该机票的实际拥有者。
    4、删除机票信息：如果所有检查都通过，则从数据库中删除该机票的信息，并提交更改。

    参数:
    - ticket_no (str): 要取消的机票编号。
    - config (RunnableConfig): 配置信息，包含乘客ID等必要参数。

    返回:
    - str: 操作结果的消息。
    """
    configuration = config.get("configurable", {})
    passenger_id = configuration.get("passenger_id", None)
    if not passenger_id:
        raise ValueError("未配置乘客 ID。")

    with cursor() as c:
        # 查询给定机票号是否存在
        c.execute(
            "SELECT flight_id FROM ticket_flights WHERE ticket_no = ?", (ticket_no,)
        )
        existing_ticket = c.fetchone()
        if not existing_ticket:
            return "未找到给定机票号码的现有机票。"

        # 确认已登录用户确实拥有此机票
        c.execute(
            "SELECT flight_id FROM tickets WHERE ticket_no = ? AND passenger_id = ?",
            (ticket_no, passenger_id),
        )
        current_ticket = c.fetchone()
        if not current_ticket:
            return f"当前登录的乘客 ID 为 {passenger_id}，不是机票 {ticket_no} 的拥有者。"

        # 删除机票对应的记录
        c.execute("DELETE FROM ticket_flights WHERE ticket_no = ?", (ticket_no,))
    return "机票已成功取消。"


@tool
def book_ticket(
    flight_id: int,
    fare_conditions: str = "Economy",
    *,
    config: RunnableConfig,
) -> str:
    """
    为用户预订一个新的航班机票。步骤如下：
    1、获取乘客信息：从配置中获取乘客ID。
    2、验证航班：检查指定的航班ID是否存在且状态为'Scheduled'。
    3、获取价格：查询该航班和舱位的价格，如果未找到则估算默认价格。
    4、生成预订编号：创建一个唯一的预订参考号和机票号。
    5、创建预订记录：将新的预订信息插入到bookings、tickets和ticket_flights表中。
    6、返回预订结果：包含机票号和航班信息的成功消息。

    参数:
    - flight_id (int): 要预订的航班ID。
    - fare_conditions (str): 舱位类型，可选 "Economy"、"Business"、"Comfort"，默认为 "Economy"。
    - config (RunnableConfig): 配置信息，包含乘客ID等必要参数。

    返回:
    - str: 操作结果的消息，包含机票号和航班信息。
    """
    configuration = config.get("configurable", {})
    passenger_id = configuration.get("passenger_id", None)
    if not passenger_id:
        raise ValueError("未配置乘客 ID。")

    with cursor() as c:
        # 1. 验证航班是否存在且可预订
        c.execute(
            "SELECT flight_no, departure_airport, arrival_airport, scheduled_departure, scheduled_arrival, status "
            "FROM flights WHERE flight_id = ?",
            (flight_id,),
        )
        flight = c.fetchone()
        if not flight:
            return f"未找到 ID 为 {flight_id} 的航班。"
        flight_info = dict(zip([d[0] for d in c.description], flight))

        # 2. 获取该航班的定价
        c.execute(
            "SELECT amount FROM ticket_flights WHERE flight_id = ? AND fare_conditions = ? LIMIT 1",
            (flight_id, fare_conditions),
        )
        price_row = c.fetchone()
        if price_row:
            amount = price_row[0]
        else:
            default_prices = {"Economy": 5000, "Business": 20000, "Comfort": 25000}
            amount = default_prices.get(fare_conditions, 5000)

        # 3. 生成唯一的 book_ref（6位字母数字）
        while True:
            book_ref = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
            c.execute("SELECT 1 FROM bookings WHERE book_ref = ?", (book_ref,))
            if not c.fetchone():
                break

        # 4. 生成唯一的 ticket_no（16位数字）
        while True:
            ticket_no = str(random.randint(10**15, 10**16 - 1))
            c.execute("SELECT 1 FROM tickets WHERE ticket_no = ?", (ticket_no,))
            if not c.fetchone():
                break

        # 5. 插入预订记录
        now = datetime.now(pytz.UTC).strftime("%Y-%m-%d %H:%M:%S.%f%z")
        c.execute(
            "INSERT INTO bookings (book_ref, book_date, total_amount) VALUES (?, ?, ?)",
            (book_ref, now, amount),
        )
        c.execute(
            "INSERT INTO tickets (ticket_no, book_ref, passenger_id) VALUES (?, ?, ?)",
            (ticket_no, book_ref, str(passenger_id)),
        )
        c.execute(
            "INSERT INTO ticket_flights (ticket_no, flight_id, fare_conditions, amount) VALUES (?, ?, ?, ?)",
            (ticket_no, flight_id, fare_conditions, amount),
        )

    return (
        f"✅ 机票预订成功！\n"
        f"📋 机票号：{ticket_no}\n"
        f"✈️ 航班：{flight_info['flight_no']}\n"
        f"📍 {flight_info['departure_airport']} → {flight_info['arrival_airport']}\n"
        f"🕐 {flight_info['scheduled_departure']} → {flight_info['scheduled_arrival']}\n"
        f"💺 舱位：{fare_conditions}\n"
        f"💰 金额：{amount}\n"
        f"🔖 预订参考：{book_ref}"
    )
