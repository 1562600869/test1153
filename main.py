import argparse
import sys

from storage import init_db
from models import add_show, add_ticket_type, sell, show_stats, monthly_revenue


def main():
    init_db()
    parser = argparse.ArgumentParser(description="演出与票务管理工具")
    subparsers = parser.add_subparsers(dest="command")

    p_add_show = subparsers.add_parser("add-show", help="添加演出")
    p_add_show.add_argument("name", help="演出名称")
    p_add_show.add_argument("--date", required=True, help="演出日期")
    p_add_show.add_argument("--venue", required=True, help="演出场地")
    p_add_show.add_argument("--type", required=True, dest="show_type", help="演出类型")
    p_add_show.add_argument("--capacity", required=True, type=int, help="场地容量")

    p_add_tt = subparsers.add_parser("add-ticket-type", help="添加票种")
    p_add_tt.add_argument("show_name", help="演出名称")
    p_add_tt.add_argument("--name", required=True, help="票种名称")
    p_add_tt.add_argument("--price", required=True, type=int, help="单价(分)")
    p_add_tt.add_argument("--qty", required=True, type=int, help="可售数量")

    p_sell = subparsers.add_parser("sell", help="售票")
    p_sell.add_argument("show_name", help="演出名称")
    p_sell.add_argument("--ticket-type", required=True, dest="ticket_type", help="票种")
    p_sell.add_argument("--qty", required=True, type=int, help="购买数量")
    p_sell.add_argument("--buyer", required=True, help="买家姓名")
    p_sell.add_argument("--phone", required=True, help="买家电话")

    p_stats = subparsers.add_parser("show-stats", help="演出统计")
    p_stats.add_argument("show_name", help="演出名称")

    p_revenue = subparsers.add_parser("monthly-revenue", help="月度收入汇总")
    p_revenue.add_argument("--month", required=True, help="月份(如 2024-07)")

    args = parser.parse_args()

    if args.command == "add-show":
        add_show(args.name, args.date, args.venue, args.show_type, args.capacity)
    elif args.command == "add-ticket-type":
        add_ticket_type(args.show_name, args.name, args.price, args.qty)
    elif args.command == "sell":
        sell(args.show_name, args.ticket_type, args.qty, args.buyer, args.phone)
    elif args.command == "show-stats":
        show_stats(args.show_name)
    elif args.command == "monthly-revenue":
        monthly_revenue(args.month)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
