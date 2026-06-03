from datetime import datetime

from storage import get_conn, atomic_deduct_inventory

VALID_TYPES = {"音乐会", "戏剧", "相声", "舞蹈", "其他"}


def _validate_positive_int(value, field_name):
    if not isinstance(value, int) or value <= 0:
        print(f"错误：{field_name} 必须是正整数")
        return False
    return True


def add_show(name, date, venue, show_type, capacity):
    if show_type not in VALID_TYPES:
        print(f"错误：演出类型必须是 {', '.join(sorted(VALID_TYPES))} 之一")
        return
    if not _validate_positive_int(capacity, "场地容量"):
        return
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT id FROM shows WHERE name = ?", (name,))
    if c.fetchone():
        print(f"错误：演出「{name}」已存在")
        conn.close()
        return
    c.execute(
        "INSERT INTO shows (name, date, venue, type, capacity) VALUES (?, ?, ?, ?, ?)",
        (name, date, venue, show_type, capacity)
    )
    conn.commit()
    conn.close()
    print(f"已添加演出「{name}」")


def add_ticket_type(show_name, name, price, qty):
    if not _validate_positive_int(price, "票价"):
        return
    if not _validate_positive_int(qty, "可售数量"):
        return
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT id, capacity FROM shows WHERE name = ?", (show_name,))
    show = c.fetchone()
    if not show:
        print(f"错误：演出「{show_name}」不存在")
        conn.close()
        return
    show_id = show["id"]
    capacity = show["capacity"]
    c.execute("SELECT id FROM ticket_types WHERE show_id = ? AND name = ?", (show_id, name))
    if c.fetchone():
        print(f"错误：票种「{name}」在演出「{show_name}」中已存在")
        conn.close()
        return
    c.execute("SELECT SUM(qty) as total FROM ticket_types WHERE show_id = ?", (show_id,))
    total_existing = c.fetchone()["total"] or 0
    if total_existing + qty > capacity:
        remaining = capacity - total_existing
        print(f"错误：可分配票数不足，场地剩余可分配容量为 {remaining}")
        conn.close()
        return
    c.execute(
        "INSERT INTO ticket_types (show_id, name, price, qty, remaining) VALUES (?, ?, ?, ?, ?)",
        (show_id, name, price, qty, qty)
    )
    conn.commit()
    conn.close()
    print(f"已为演出「{show_name}」添加票种「{name}」")


def sell(show_name, ticket_type, qty, buyer, phone):
    if not _validate_positive_int(qty, "购买数量"):
        return
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT id FROM shows WHERE name = ?", (show_name,))
    show = c.fetchone()
    if not show:
        print(f"错误：演出「{show_name}」不存在")
        conn.close()
        return
    show_id = show["id"]
    c.execute(
        "SELECT id, price, remaining FROM ticket_types WHERE show_id = ? AND name = ?",
        (show_id, ticket_type)
    )
    tt = c.fetchone()
    if not tt:
        print(f"错误：票种「{ticket_type}」在演出「{show_name}」中不存在")
        conn.close()
        return
    ticket_type_id = tt["id"]
    price = tt["price"]
    remaining = tt["remaining"]

    if not atomic_deduct_inventory(ticket_type_id, qty):
        print(f"错误：库存不足，票种「{ticket_type}」仅剩 {remaining} 张")
        conn.close()
        return

    c.execute(
        "INSERT INTO sales (show_id, ticket_type_id, ticket_type_name, qty, buyer, phone, timestamp) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (show_id, ticket_type_id, ticket_type, qty, buyer, phone, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    conn.commit()
    conn.close()
    total_price = price * qty
    print(f"售票成功：{buyer} 购买 {ticket_type} {qty} 张，合计 {total_price} 分")


def show_stats(show_name):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT * FROM shows WHERE name = ?", (show_name,))
    show = c.fetchone()
    if not show:
        print(f"错误：演出「{show_name}」不存在")
        conn.close()
        return
    print(f"演出：{show_name}")
    print(f"日期：{show['date']}  场地：{show['venue']}  类型：{show['type']}  容量：{show['capacity']}")
    print("-" * 60)
    print(f"{'票种':<10}{'单价(分)':<12}{'已售':<8}{'剩余':<8}{'收入(分)':<12}")
    print("-" * 60)
    c.execute("SELECT * FROM ticket_types WHERE show_id = ?", (show["id"],))
    ticket_types = c.fetchall()
    total_revenue = 0
    total_sold = 0
    total_remaining = 0
    for tt in ticket_types:
        sold = tt["qty"] - tt["remaining"]
        remaining = tt["remaining"]
        revenue = tt["price"] * sold
        total_revenue += revenue
        total_sold += sold
        total_remaining += remaining
        print(f"{tt['name']:<10}{tt['price']:<12}{sold:<8}{remaining:<8}{revenue:<12}")
    print("-" * 60)
    print(f"{'合计':<10}{'':<12}{total_sold:<8}{total_remaining:<8}{total_revenue:<12}")
    conn.close()


def monthly_revenue(month):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT * FROM shows WHERE date LIKE ?", (month + "%",))
    shows = c.fetchall()
    if not shows:
        print(f"{month} 月暂无演出数据")
        conn.close()
        return
    revenue_by_type = {}
    for show in shows:
        show_type = show["type"]
        c.execute(
            "SELECT price, qty, remaining FROM ticket_types WHERE show_id = ?",
            (show["id"],)
        )
        tts = c.fetchall()
        revenue = sum(tt["price"] * (tt["qty"] - tt["remaining"]) for tt in tts)
        if show_type not in revenue_by_type:
            revenue_by_type[show_type] = {"revenue": 0, "shows": []}
        revenue_by_type[show_type]["revenue"] += revenue
        revenue_by_type[show_type]["shows"].append(show["name"])
    print(f"{month} 月收入汇总")
    print("-" * 50)
    print(f"{'演出类型':<12}{'收入(分)':<15}{'演出':<20}")
    print("-" * 50)
    total = 0
    for show_type in sorted(revenue_by_type):
        info = revenue_by_type[show_type]
        shows_str = ", ".join(info["shows"])
        print(f"{show_type:<12}{info['revenue']:<15}{shows_str:<20}")
        total += info["revenue"]
    print("-" * 50)
    print(f"{'总计':<12}{total:<15}")
    conn.close()
