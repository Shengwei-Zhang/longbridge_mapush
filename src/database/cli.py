# src/database/cli.py
"""
数据库命令行管理工具
提供数据库的初始化、备份、恢复等操作
"""
import argparse
import sys
import json
from pathlib import Path
from typing import Optional

from .manager import DatabaseManager
from .migrations import initialize_database, reset_database, get_database_status
from .models import StockInfo, StockInfoFilter


def init_database(args):
    """初始化数据库"""
    print("正在初始化数据库...")
    if initialize_database():
        print("✅ 数据库初始化成功")
        return 0
    else:
        print("❌ 数据库初始化失败")
        return 1


def reset_database_cmd(args):
    """重置数据库"""
    if not args.force:
        confirm = input("⚠️  这将删除所有数据，确定要继续吗？(y/N): ")
        if confirm.lower() != 'y':
            print("操作已取消")
            return 0
    
    print("正在重置数据库...")
    if reset_database():
        print("✅ 数据库重置成功")
        return 0
    else:
        print("❌ 数据库重置失败")
        return 1


def backup_database(args):
    """备份数据库"""
    db_manager = DatabaseManager()
    
    print("正在备份数据库...")
    if db_manager.backup_database(args.name):
        print("✅ 数据库备份成功")
        return 0
    else:
        print("❌ 数据库备份失败")
        return 1


def restore_database(args):
    """恢复数据库"""
    if not Path(args.backup_path).exists():
        print(f"❌ 备份文件不存在: {args.backup_path}")
        return 1
    
    db_manager = DatabaseManager()
    
    print("正在恢复数据库...")
    if db_manager.restore_database(args.backup_path):
        print("✅ 数据库恢复成功")
        return 0
    else:
        print("❌ 数据库恢复失败")
        return 1


def show_status(args):
    """显示数据库状态"""
    status = get_database_status()
    
    if "error" in status:
        print(f"❌ 获取状态失败: {status['error']}")
        return 1
    
    print("📊 数据库状态信息:")
    print(f"  当前版本: {status['current_version']}")
    print(f"  最新版本: {status['total_migrations']}")
    print(f"  是否最新: {'✅' if status['is_latest'] else '❌'}")
    
    db_info = status['database_info']
    if db_info:
        print(f"  数据库路径: {db_info['database_path']}")
        print(f"  数据库大小: {db_info['database_size_mb']} MB")
        print(f"  股票数量: {db_info['stock_count']}")
        print(f"  表数量: {len(db_info['tables'])}")
        print(f"  表列表: {', '.join(db_info['tables'])}")
    
    return 0


def list_stocks(args):
    """列出股票信息"""
    db_manager = DatabaseManager()
    
    # 构建过滤条件
    filter_obj = StockInfoFilter()
    
    if args.exchange:
        filter_obj.exchange = args.exchange
    if args.currency:
        filter_obj.currency = args.currency
    if args.board:
        filter_obj.board = args.board
    if args.limit:
        filter_obj.limit = args.limit
    
    stocks = db_manager.get_stocks(filter_obj)
    
    if not stocks:
        print("📝 没有找到符合条件的股票")
        return 0
    
    print(f"📝 找到 {len(stocks)} 只股票:")
    print("-" * 80)
    
    for stock in stocks:
        print(f"代码: {stock.symbol}")
        print(f"  中文名: {stock.name_cn or 'N/A'}")
        print(f"  英文名: {stock.name_en or 'N/A'}")
        print(f"  交易所: {stock.exchange or 'N/A'}")
        print(f"  货币: {stock.currency or 'N/A'}")
        print(f"  每手股数: {stock.lot_size or 'N/A'}")
        print("-" * 80)
    
    return 0


def add_stock(args):
    """添加股票信息"""
    db_manager = DatabaseManager()
    
    # 创建股票信息对象
    stock = StockInfo(
        symbol=args.symbol,
        name_cn=args.name_cn,
        name_en=args.name_en,
        name_hk=args.name_hk,
        exchange=args.exchange,
        currency=args.currency,
        lot_size=args.lot_size,
        total_shares=args.total_shares,
        circulating_shares=args.circulating_shares,
        hk_shares=args.hk_shares,
        eps=args.eps,
        eps_ttm=args.eps_ttm,
        bps=args.bps,
        dividend_yield=args.dividend_yield,
        board=args.board
    )
    
    # 处理衍生品信息
    if args.derivatives:
        try:
            stock.stock_derivatives = json.loads(args.derivatives)
        except json.JSONDecodeError:
            print("❌ 衍生品信息格式错误，应为JSON数组格式，如: [1, 2]")
            return 1
    
    if db_manager.insert_stock(stock):
        print(f"✅ 成功添加股票: {args.symbol}")
        return 0
    else:
        print(f"❌ 添加股票失败: {args.symbol}")
        return 1


def get_stock(args):
    """获取单只股票信息"""
    db_manager = DatabaseManager()
    
    stock = db_manager.get_stock(args.symbol)
    if not stock:
        print(f"❌ 未找到股票: {args.symbol}")
        return 1
    
    print(f"📊 股票信息: {args.symbol}")
    print("-" * 50)
    print(f"代码: {stock.symbol}")
    print(f"中文名: {stock.name_cn or 'N/A'}")
    print(f"英文名: {stock.name_en or 'N/A'}")
    print(f"港名: {stock.name_hk or 'N/A'}")
    print(f"交易所: {stock.exchange or 'N/A'}")
    print(f"货币: {stock.currency or 'N/A'}")
    print(f"每手股数: {stock.lot_size or 'N/A'}")
    print(f"总股本: {stock.total_shares or 'N/A'}")
    print(f"流通股本: {stock.circulating_shares or 'N/A'}")
    print(f"港股股本: {stock.hk_shares or 'N/A'}")
    print(f"每股收益: {stock.eps or 'N/A'}")
    print(f"每股收益TTM: {stock.eps_ttm or 'N/A'}")
    print(f"每股净资产: {stock.bps or 'N/A'}")
    print(f"股息收益率: {stock.dividend_yield or 'N/A'}")
    print(f"衍生品: {stock.stock_derivatives or 'N/A'}")
    print(f"板块: {stock.board or 'N/A'}")
    print(f"创建时间: {stock.created_at or 'N/A'}")
    print(f"更新时间: {stock.updated_at or 'N/A'}")
    
    return 0


def delete_stock(args):
    """删除股票信息"""
    if not args.force:
        confirm = input(f"⚠️  确定要删除股票 {args.symbol} 吗？(y/N): ")
        if confirm.lower() != 'y':
            print("操作已取消")
            return 0
    
    db_manager = DatabaseManager()
    
    if db_manager.delete_stock(args.symbol):
        print(f"✅ 成功删除股票: {args.symbol}")
        return 0
    else:
        print(f"❌ 删除股票失败: {args.symbol}")
        return 1


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="数据库管理工具")
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    # 初始化数据库
    init_parser = subparsers.add_parser('init', help='初始化数据库')
    init_parser.set_defaults(func=init_database)
    
    # 重置数据库
    reset_parser = subparsers.add_parser('reset', help='重置数据库')
    reset_parser.add_argument('--force', action='store_true', help='强制重置，不询问确认')
    reset_parser.set_defaults(func=reset_database_cmd)
    
    # 备份数据库
    backup_parser = subparsers.add_parser('backup', help='备份数据库')
    backup_parser.add_argument('--name', help='备份文件名（可选）')
    backup_parser.set_defaults(func=backup_database)
    
    # 恢复数据库
    restore_parser = subparsers.add_parser('restore', help='恢复数据库')
    restore_parser.add_argument('backup_path', help='备份文件路径')
    restore_parser.set_defaults(func=restore_database)
    
    # 显示状态
    status_parser = subparsers.add_parser('status', help='显示数据库状态')
    status_parser.set_defaults(func=show_status)
    
    # 列出股票
    list_parser = subparsers.add_parser('list', help='列出股票信息')
    list_parser.add_argument('--exchange', help='按交易所过滤')
    list_parser.add_argument('--currency', help='按货币过滤')
    list_parser.add_argument('--board', help='按板块过滤')
    list_parser.add_argument('--limit', type=int, help='限制返回数量')
    list_parser.set_defaults(func=list_stocks)
    
    # 添加股票
    add_parser = subparsers.add_parser('add', help='添加股票信息')
    add_parser.add_argument('symbol', help='股票代码')
    add_parser.add_argument('--name-cn', help='中文名称')
    add_parser.add_argument('--name-en', help='英文名称')
    add_parser.add_argument('--name-hk', help='港名')
    add_parser.add_argument('--exchange', help='交易所')
    add_parser.add_argument('--currency', help='货币')
    add_parser.add_argument('--lot-size', type=int, help='每手股数')
    add_parser.add_argument('--total-shares', type=int, help='总股本')
    add_parser.add_argument('--circulating-shares', type=int, help='流通股本')
    add_parser.add_argument('--hk-shares', type=int, help='港股股本')
    add_parser.add_argument('--eps', help='每股收益')
    add_parser.add_argument('--eps-ttm', help='每股收益TTM')
    add_parser.add_argument('--bps', help='每股净资产')
    add_parser.add_argument('--dividend-yield', help='股息收益率')
    add_parser.add_argument('--derivatives', help='衍生品信息（JSON格式）')
    add_parser.add_argument('--board', help='板块')
    add_parser.set_defaults(func=add_stock)
    
    # 获取股票
    get_parser = subparsers.add_parser('get', help='获取股票信息')
    get_parser.add_argument('symbol', help='股票代码')
    get_parser.set_defaults(func=get_stock)
    
    # 删除股票
    delete_parser = subparsers.add_parser('delete', help='删除股票信息')
    delete_parser.add_argument('symbol', help='股票代码')
    delete_parser.add_argument('--force', action='store_true', help='强制删除，不询问确认')
    delete_parser.set_defaults(func=delete_stock)
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    return args.func(args)


if __name__ == '__main__':
    sys.exit(main())
