from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from tools import cursor


@tool
def list_all_bookings(*, config: RunnableConfig) -> str:
    """
    查询当前登录用户在所有模块中的预订记录，包括：
    1. 航班/机票预订
    2. 酒店预订
    3. 租车预订
    4. 旅行景点/活动预订

    返回格式化的汇总信息。如果某个模块没有记录，会明确提示。

    参数:
        config (RunnableConfig): 配置信息，包含乘客ID。

    返回:
        str: 格式化的所有预订信息汇总。
    """
    configuration = config.get("configurable", {})
    passenger_id = configuration.get("passenger_id", None)
    if not passenger_id:
        return "未配置乘客 ID，请先登录。"

    pid = str(passenger_id)
    parts = []

    with cursor() as c:
        # ── 1. 航班/机票 ──
        c.execute(
            """SELECT t.ticket_no, t.book_ref, f.flight_no,
                      f.departure_airport, f.arrival_airport,
                      f.scheduled_departure, f.scheduled_arrival,
                      tf.fare_conditions, tf.amount, bp.seat_no
               FROM tickets t
                   JOIN ticket_flights tf ON t.ticket_no = tf.ticket_no
                   JOIN flights f ON tf.flight_id = f.flight_id
                   LEFT JOIN boarding_passes bp ON bp.ticket_no = t.ticket_no AND bp.flight_id = f.flight_id
               WHERE t.passenger_id = ?""",
            (pid,),
        )
        flight_rows = c.fetchall()
        if flight_rows:
            cols = [d[0] for d in c.description]
            lines = ["【✈️ 航班/机票预订】"]
            for row in flight_rows:
                r = dict(zip(cols, row))
                lines.append(
                    f"  • 机票号: {r['ticket_no']} | 航班: {r['flight_no']} | "
                    f"{r['departure_airport']}→{r['arrival_airport']} | "
                    f"时间: {str(r['scheduled_departure'])[:16]} → {str(r['scheduled_arrival'])[:16]} | "
                    f"舱位: {r['fare_conditions']} | 金额: {r['amount']}"
                )
            parts.append("\n".join(lines))
        else:
            parts.append("【✈️ 航班/机票预订】暂无记录")

        # ── 2. 酒店 ──
        c.execute(
            "SELECT id, name, location, price_tier, checkin_date, checkout_date "
            "FROM hotels WHERE booked = 1 AND booked_by = ?",
            (pid,),
        )
        hotel_rows = c.fetchall()
        if hotel_rows:
            cols = [d[0] for d in c.description]
            lines = ["【🏨 酒店预订】"]
            for row in hotel_rows:
                r = dict(zip(cols, row))
                lines.append(
                    f"  • #{r['id']} {r['name']} ({r['location']}) | "
                    f"价位: {r['price_tier']} | 入住: {r['checkin_date']} → 退房: {r['checkout_date']}"
                )
            parts.append("\n".join(lines))
        else:
            parts.append("【🏨 酒店预订】暂无记录")

        # ── 3. 租车 ──
        c.execute(
            "SELECT id, name, location, price_tier, start_date, end_date "
            "FROM car_rentals WHERE booked = 1 AND booked_by = ?",
            (pid,),
        )
        car_rows = c.fetchall()
        if car_rows:
            cols = [d[0] for d in c.description]
            lines = ["【🚗 租车预订】"]
            for row in car_rows:
                r = dict(zip(cols, row))
                lines.append(
                    f"  • #{r['id']} {r['name']} ({r['location']}) | "
                    f"价位: {r['price_tier']} | 起租: {r['start_date']} → 还车: {r['end_date']}"
                )
            parts.append("\n".join(lines))
        else:
            parts.append("【🚗 租车预订】暂无记录")

        # ── 4. 景点/活动 ──
        c.execute(
            "SELECT id, name, location, details FROM trip_recommendations WHERE booked = 1 AND booked_by = ?",
            (pid,),
        )
        trip_rows = c.fetchall()
        if trip_rows:
            cols = [d[0] for d in c.description]
            lines = ["【🎯 景点/活动预订】"]
            for row in trip_rows:
                r = dict(zip(cols, row))
                lines.append(f"  • #{r['id']} {r['name']} ({r['location']}): {r['details']}")
            parts.append("\n".join(lines))
        else:
            parts.append("【🎯 景点/活动预订】暂无记录")

    return "\n\n".join(parts)
