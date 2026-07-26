"""
统一 MySQL 数据库初始化脚本
- 建表（用户表 + 全部业务表）
- 从 SQLite 导入业务数据
- 创建默认管理员账号

用法：
    python -m db.init_mysql_full
"""

import sqlite3
from datetime import datetime

from sqlalchemy import create_engine, text

from config import settings

db_url = (
    f"mysql+pymysql://{settings.DATABASE.USERNAME}:{settings.DATABASE.PASSWORD}"
    f"@{settings.DATABASE.HOST}:{settings.DATABASE.PORT}/{settings.DATABASE.NAME}?charset=utf8mb4"
)
engine = create_engine(db_url, echo=False)

SQLITE_PATH = "travel_new.sqlite"


# ─── 建表 DDL ───

CREATE_USERS = """
CREATE TABLE IF NOT EXISTS t_usermodel (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    username VARCHAR(20) UNIQUE NOT NULL COMMENT '用户名',
    password VARCHAR(200) NOT NULL COMMENT '密码哈希',
    phone VARCHAR(20) COMMENT '手机号',
    email VARCHAR(50) COMMENT '邮箱',
    real_name VARCHAR(50) COMMENT '真实姓名',
    icon VARCHAR(100) DEFAULT '/static/user_icon/default.jpg' COMMENT '头像',
    dept_id INT COMMENT '部门ID',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
"""

CREATE_ROLES = """
CREATE TABLE IF NOT EXISTS t_role (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    role_name VARCHAR(50) UNIQUE NOT NULL COMMENT '角色名称',
    description VARCHAR(200) COMMENT '角色描述',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
"""

CREATE_USER_ROLE = """
CREATE TABLE IF NOT EXISTS t_user_role (
    user_id INT NOT NULL COMMENT '用户ID',
    role_id INT NOT NULL COMMENT '角色ID',
    PRIMARY KEY (user_id, role_id),
    FOREIGN KEY (user_id) REFERENCES t_usermodel(id) ON DELETE CASCADE,
    FOREIGN KEY (role_id) REFERENCES t_role(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
"""

CREATE_FLIGHTS = """
CREATE TABLE IF NOT EXISTS flights (
    flight_id INT PRIMARY KEY,
    flight_no VARCHAR(20),
    scheduled_departure VARCHAR(40),
    scheduled_arrival VARCHAR(40),
    departure_airport VARCHAR(10),
    arrival_airport VARCHAR(10),
    status VARCHAR(20),
    aircraft_code VARCHAR(10),
    actual_departure VARCHAR(40),
    actual_arrival VARCHAR(40)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

CREATE_BOOKINGS = """
CREATE TABLE IF NOT EXISTS bookings (
    book_ref VARCHAR(20) PRIMARY KEY,
    book_date VARCHAR(40),
    total_amount INT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

CREATE_TICKETS = """
CREATE TABLE IF NOT EXISTS tickets (
    ticket_no VARCHAR(30) PRIMARY KEY,
    book_ref VARCHAR(20),
    passenger_id VARCHAR(30)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

CREATE_TICKET_FLIGHTS = """
CREATE TABLE IF NOT EXISTS ticket_flights (
    ticket_no VARCHAR(30),
    flight_id INT,
    fare_conditions VARCHAR(20),
    amount INT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

CREATE_BOARDING_PASSES = """
CREATE TABLE IF NOT EXISTS boarding_passes (
    ticket_no VARCHAR(30),
    flight_id INT,
    boarding_no INT,
    seat_no VARCHAR(10)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

CREATE_HOTELS = """
CREATE TABLE IF NOT EXISTS hotels (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    location VARCHAR(100),
    price_tier VARCHAR(20),
    checkin_date VARCHAR(20),
    checkout_date VARCHAR(20),
    booked INT DEFAULT 0,
    booked_by VARCHAR(30) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

CREATE_CAR_RENTALS = """
CREATE TABLE IF NOT EXISTS car_rentals (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    location VARCHAR(100),
    price_tier VARCHAR(20),
    start_date VARCHAR(20),
    end_date VARCHAR(20),
    booked INT DEFAULT 0,
    booked_by VARCHAR(30) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

CREATE_TRIP_RECOMMENDATIONS = """
CREATE TABLE IF NOT EXISTS trip_recommendations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    location VARCHAR(100),
    keywords VARCHAR(200),
    details TEXT,
    booked INT DEFAULT 0,
    booked_by VARCHAR(30) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

CREATE_SEATS = """
CREATE TABLE IF NOT EXISTS seats (
    aircraft_code VARCHAR(10),
    seat_no VARCHAR(10),
    fare_conditions VARCHAR(20)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""


# ─── 工具函数 ───

def drop_all_tables(conn):
    """按依赖顺序删表"""
    tables = [
        "boarding_passes", "ticket_flights", "tickets", "bookings",
        "flights", "seats",
        "hotels", "car_rentals", "trip_recommendations",
        "t_user_role", "t_role", "t_usermodel",
    ]
    for t in tables:
        conn.execute(text(f"DROP TABLE IF EXISTS {t}"))
    conn.commit()
    print("✅ 已删除所有旧表")


def create_all_tables(conn):
    """建表"""
    for ddl in [
        CREATE_USERS, CREATE_ROLES, CREATE_USER_ROLE,
        CREATE_FLIGHTS, CREATE_BOOKINGS, CREATE_TICKETS,
        CREATE_TICKET_FLIGHTS, CREATE_BOARDING_PASSES,
        CREATE_HOTELS, CREATE_CAR_RENTALS, CREATE_TRIP_RECOMMENDATIONS, CREATE_SEATS,
    ]:
        conn.execute(text(ddl))
    conn.commit()
    print("✅ 已创建所有表")


def import_from_sqlite(conn):
    """将 SQLite 数据导入 MySQL"""
    sl = sqlite3.connect(SQLITE_PATH)
    sl.row_factory = sqlite3.Row
    sc = sl.cursor()

    # 获取所有业务表
    sc.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = [r["name"] for r in sc.fetchall() if not r["name"].startswith("sqlite_")]

    total = 0
    # 只导入 MySQL 中已存在的表
    result = conn.execute(text("SHOW TABLES"))
    mysql_tables = {row[0] for row in result.fetchall()}

    for table in tables:
        if table not in mysql_tables:
            print(f"  ⏭️ {table}: MySQL 中无此表，跳过")
            continue
        sc.execute(f"SELECT * FROM [{table}]")
        rows = sc.fetchall()
        if not rows:
            continue
        cols = list(rows[0].keys())
        # backtick-quote column names for MySQL reserved word safety
        quoted = [f"`{c}`" for c in cols]
        placeholders = ", ".join([f":{c}" for c in cols])
        col_names = ", ".join(quoted)
        sql = f"INSERT INTO `{table}` ({col_names}) VALUES ({placeholders})"
        for row in rows:
            conn.execute(text(sql), dict(row))
        conn.commit()
        print(f"  📦 {table}: {len(rows)} 行")
        total += len(rows)

    sl.close()
    print(f"✅ 共导入 {total} 条数据")


def create_default_admin(conn):
    """创建默认管理员和 demo 用户"""
    from utils.password_hash import get_hashed_password

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    users = [
        ("admin", get_hashed_password("admin123")),
        ("demo", get_hashed_password("123456")),
    ]
    for username, pw in users:
        conn.execute(
            text("INSERT IGNORE INTO t_usermodel (username, password, create_time, update_time) VALUES (:u, :p, :t, :t)"),
            {"u": username, "p": pw, "t": now},
        )
    conn.commit()
    print("✅ 已创建默认用户: admin / demo")


# ─── 主流程 ───

def main():
    print("=" * 50)
    print("旅行助手 - MySQL 数据库初始化")
    print("=" * 50)

    with engine.connect() as conn:
        drop_all_tables(conn)
        create_all_tables(conn)
        import_from_sqlite(conn)
        create_default_admin(conn)

    print("\n🎉 全部完成！MySQL 数据库已就绪。")


if __name__ == "__main__":
    main()
