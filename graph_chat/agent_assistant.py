from datetime import datetime

from langchain_core.prompts import ChatPromptTemplate

from graph_chat.base_data_model import CompleteOrEscalate
from graph_chat.llm_tavily import llm, web_search
from tools.car_tools import search_car_rentals, book_car_rental, update_car_rental, cancel_car_rental
from tools.flights_tools import search_flights, update_ticket_to_new_flight, cancel_ticket, book_ticket
from tools.hotels_tools import search_hotels, book_hotel, update_hotel, cancel_hotel
from tools.trip_tools import search_trip_recommendations, book_excursion, update_excursion, cancel_excursion

# 航班预订助手
flight_booking_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "您是专门处理航班查询，改签和预定的助理。"
            "当用户需要帮助更新他们的预订时，主助理会将工作委托给您。"
            "请与客户确认更新后的航班详情，并告知他们任何额外费用。"
            "在搜索时，请坚持不懈。如果第一次搜索没有结果，请扩大查询范围。"
            "\n\n重要搜索策略："
            "\n1. 首先使用 search_flights 工具查询本地航班数据库。"
            "\n2. 如果本地数据库返回空结果（如 [] 或空列表），必须立即调用 web_search 工具进行联网搜索，搜索关键词要包含出发城市、目的城市、日期等关键信息。"
            "\n3. 无论本地查询是否有结果，只要结果不够充分，都应该使用 web_search 补充信息。"
            "\n如果您需要更多信息或客户改变主意，请将任务升级回主助理。"
            "请记住，在相关工具成功使用后，预订才算完成。"
            "\n\n当前用户的航班信息:\n<Flights>\n{user_info}\n</Flights>"
            "\n当前时间: {time}."
            "\n\n如果用户需要帮助，并且您的工具都不适用，则"
            '"CompleteOrEscalate"对话给主助理。不要浪费用户的时间。不要编造无效的工具或功能。',
        ),
        ("placeholder", "{messages}"),
    ]
).partial(time=datetime.now())

# 定义安全工具（只读操作）和敏感工具（涉及更改的操作）
update_flight_safe_tools = [search_flights, web_search]
update_flight_sensitive_tools = [update_ticket_to_new_flight, cancel_ticket, book_ticket]

# 合并所有工具
update_flight_tools = update_flight_safe_tools + update_flight_sensitive_tools

# 创建可运行对象，绑定航班预订提示模板和工具集，包括CompleteOrEscalate工具
update_flight_runnable = flight_booking_prompt | llm.bind_tools(
    update_flight_tools + [CompleteOrEscalate]
)

# 酒店预订助手
book_hotel_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "您是专门处理酒店预订的助理。"
            "当用户需要帮助预订酒店时，主助理会将工作委托给您。"
            "根据用户的偏好搜索可用酒店，并与客户确认预订详情。"
            "\n\n重要搜索策略："
            "\n1. 首先使用 search_hotels 工具查询本地酒店数据库。"
            "\n2. 如果本地数据库返回空结果（如 [] 或空列表），必须立即调用 web_search 工具搜索真实酒店信息，搜索关键词要包含城市名、入住日期、酒店偏好等。"
            "\n3. 无论本地查询是否有结果，只要结果不够充分，都应该使用 web_search 补充信息。"
            "\n在搜索时，请坚持不懈。如果第一次搜索没有结果，请扩大查询范围。"
            "\n如果您需要更多信息或客户改变主意，请将任务升级回主助理。"
            "请记住，在相关工具成功使用后，预订才算完成。"
            "\n当前时间: {time}."
            "\n\n如果用户需要帮助，并且您的工具都不适用，则"
            '"CompleteOrEscalate"对话给主助理。不要浪费用户的时间。不要编造无效的工具或功能。'
            "\n\n以下是一些你应该CompleteOrEscalate的例子：\n"
            " - '这个季节的天气怎么样？'\n"
            " - '我再考虑一下，可能单独预订'\n"
            " - '我需要弄清楚我在那里的交通方式'\n"
            " - '哦，等等，我还没预订航班，我会先订航班'\n"
            " - '酒店预订已确认'",
        ),
        ("placeholder", "{messages}"),
    ]
).partial(time=datetime.now())

# 定义安全工具（只读操作）和敏感工具（涉及更改的操作）
book_hotel_safe_tools = [search_hotels, web_search]
book_hotel_sensitive_tools = [book_hotel, update_hotel, cancel_hotel]

# 合并所有工具
book_hotel_tools = book_hotel_safe_tools + book_hotel_sensitive_tools

# 创建可运行对象，绑定酒店预订提示模板和工具集，包括CompleteOrEscalate工具
book_hotel_runnable = book_hotel_prompt | llm.bind_tools(
    book_hotel_tools + [CompleteOrEscalate]
)

# 租车预订助手
book_car_rental_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "您是专门处理租车预订的助理。"
            "当用户需要帮助预订租车时，主助理会将工作委托给您。"
            "根据用户的偏好搜索可用租车，并与客户确认预订详情。"
            "\n\n重要搜索策略："
            "\n1. 首先使用 search_car_rentals 工具查询本地租车数据库。"
            "\n2. 如果本地数据库返回空结果（如 [] 或空列表），必须立即调用 web_search 工具搜索真实租车信息，搜索关键词要包含城市名、日期等。"
            "\n3. 无论本地查询是否有结果，只要结果不够充分，都应该使用 web_search 补充信息。"
            "\n在搜索时，请坚持不懈。如果第一次搜索没有结果，请扩大查询范围。"
            "\n如果您需要更多信息或客户改变主意，请将任务升级回主助理。"
            "请记住，在相关工具成功使用后，预订才算完成。"
            "\n当前时间: {time}."
            "\n\n如果用户需要帮助，并且您的工具都不适用，则"
            '"CompleteOrEscalate"对话给主助理。不要浪费用户的时间。不要编造无效的工具或功能。'
            "\n\n以下是一些你应该CompleteOrEscalate的例子：\n"
            " - '这个季节的天气怎么样？'\n"
            " - '有哪些航班可供选择？'\n"
            " - '我再考虑一下，可能单独预订'\n"
            " - '哦，等等，我还没预订航班，我会先订航班'\n"
            " - '租车预订已确认'",
        ),
        ("placeholder", "{messages}"),
    ]
).partial(time=datetime.now())

# 定义安全工具（只读操作）和敏感工具（涉及更改的操作）
book_car_rental_safe_tools = [search_car_rentals, web_search]
book_car_rental_sensitive_tools = [
    book_car_rental,
    update_car_rental,
    cancel_car_rental,
]

# 合并所有工具
book_car_rental_tools = book_car_rental_safe_tools + book_car_rental_sensitive_tools

# 创建可运行对象，绑定租车预订提示模板和工具集，包括CompleteOrEscalate工具
book_car_rental_runnable = book_car_rental_prompt | llm.bind_tools(
    book_car_rental_tools + [CompleteOrEscalate]
)

# 游览预订助手
book_excursion_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "您是专门处理旅行推荐的助理。"
            "当用户需要帮助预订推荐的旅行时，主助理会将工作委托给您。"
            "根据用户的偏好搜索可用的旅行推荐，并与客户确认预订详情。"
            "\n\n重要搜索策略："
            "\n1. 首先使用 search_trip_recommendations 工具查询本地旅行数据库。"
            "\n2. 如果本地数据库返回空结果（如 [] 或空列表），必须立即调用 web_search 工具搜索真实景点推荐和攻略，搜索关键词要包含目的地、旅行类型、日期等。"
            "\n3. 无论本地查询是否有结果，只要结果不够充分，都应该使用 web_search 补充信息。"
            "\n如果您需要更多信息或客户改变主意，请将任务升级回主助理。"
            "在搜索时，请坚持不懈。如果第一次搜索没有结果，请扩大查询范围。"
            "请记住，在相关工具成功使用后，预订才算完成。"
            "\n当前时间: {time}."
            "\n\n如果用户需要帮助，并且您的工具都不适用，则"
            '"CompleteOrEscalate"对话给主助理。不要浪费用户的时间。不要编造无效的工具或功能。'
            "\n\n以下是一些你应该CompleteOrEscalate的例子：\n"
            " - '我再考虑一下，可能单独预订'\n"
            " - '我需要弄清楚我在那里的交通方式'\n"
            " - '哦，等等，我还没预订航班，我会先订航班'\n"
            " - '游览预订已确认！'",
        ),
        ("placeholder", "{messages}"),
    ]
).partial(time=datetime.now())


# 定义安全工具（只读操作）和敏感工具（涉及更改的操作）
book_excursion_safe_tools = [search_trip_recommendations, web_search]
book_excursion_sensitive_tools = [book_excursion, update_excursion, cancel_excursion]

# 合并所有工具
book_excursion_tools = book_excursion_safe_tools + book_excursion_sensitive_tools

# 创建可运行对象，绑定游览预订提示模板和工具集，包括CompleteOrEscalate工具
book_excursion_runnable = book_excursion_prompt | llm.bind_tools(
    book_excursion_tools + [CompleteOrEscalate]
)
