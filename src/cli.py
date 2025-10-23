# src/cli.py
import argparse
import sys
from pathlib import Path

# 添加数据库CLI模块
sys.path.append(str(Path(__file__).parent))
from database.cli import main as db_cli_main


def show_help():
    """显示帮助信息"""
    print("=" * 60)
    print("📈 LB Listen API - 股票筛选和监听系统")
    print("=" * 60)
    print()
    print("🚀 快速开始:")
    print("  python -m src.main run                    # 运行股票筛选 + 跌幅预警推送")
    print("  python -m src.main stocks_update          # 更新股票基本信息")
    print("  python -m src.main k_update               # 更新K线数据")
    print()
    print("📋 可用命令:")
    print("  run                    # 运行股票筛选和监听（包含跌幅预警）")
    print("  stocks_update          # 更新股票基本信息到数据库")
    print("  k_update               # 更新K线数据到最新日期")
    print("  db                     # 数据库管理工具")
    print("  notify_drops           # 单独推送市值分组跌幅预警")
    print()
    print("💡 使用示例:")
    print("  python -m src.main run --TEST_SYMBOLS=True     # 测试模式")
    print("  python -m src.main k_update --market hk        # 更新港股K线")
    print("  python -m src.main k_update --days 7           # 更新最近7天")
    print()
    print("📖 更多帮助:")
    print("  python -m src.main run --help              # 查看运行命令帮助")
    print("  python -m src.main k_update --help         # 查看K线更新帮助")
    print("  python -m src.main db --help               # 查看数据库管理帮助")
    print()
    print("=" * 60)


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='股票筛选和监听API')
    
    # 创建子命令解析器
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    # 运行股票筛选
    run_parser = subparsers.add_parser('run', help='运行股票筛选')
    run_parser.add_argument('--TEST_SYMBOLS', 
                           type=str, 
                           choices=['True', 'False', 'true', 'false'],
                           help='是否使用测试符号 (True/False)')
    run_parser.add_argument('--no-sync-db', 
                           action='store_true',
                           help='不同步数据到数据库')
    run_parser.add_argument('--date', 
                           type=str,
                           help='指定交易日期 (格式: YYYY-MM-DD，如: 2025-09-30)')
    
    # 更新股票基本信息
    stocks_update_parser = subparsers.add_parser('stocks_update', help='更新股票基本信息')
    
    # 更新K线数据
    k_update_parser = subparsers.add_parser('k_update', help='更新K线数据到最新日期')
    k_update_parser.add_argument('--market', 
                                type=str, 
                                choices=['hk', 'us', 'all'],
                                default='all',
                                help='指定要更新的市场 (hk: 港股, us: 美股, all: 全部)')
    k_update_parser.add_argument('--days', 
                                type=int, 
                                default=30,
                                help='更新最近N天的数据 (默认30天)')
    
    # 数据库管理
    db_parser = subparsers.add_parser('db', help='数据库管理')
    db_parser.add_argument('db_args', nargs='*', help='数据库命令参数')

    # 市值跌幅推送
    notify_parser = subparsers.add_parser('notify_drops', help='推送市值分组跌幅预警')
    notify_parser.add_argument('--limit', type=int, default=None, help='最多推送条数（可选）')
    
    return parser.parse_args()


def process_args():
    """处理命令行参数并返回配置"""
    args = parse_args()
    
    if args.command == 'run':
        # 处理运行命令
        test_symbols = None
        if args.TEST_SYMBOLS:
            test_symbols = args.TEST_SYMBOLS.lower() == 'true'
            print(f"[Config] 命令行设置 TEST_SYMBOLS = {test_symbols}")
        
        sync_to_db = not args.no_sync_db
        return test_symbols, sync_to_db
    
    elif args.command == 'stocks_update':
        # 处理股票信息更新命令
        return 'stocks_update', None
    
    elif args.command == 'k_update':
        # 处理K线数据更新命令
        return 'k_update', {'market': args.market, 'days': args.days}
    
    elif args.command == 'db':
        # 处理数据库命令
        # 重新构建数据库命令的参数
        db_args = args.db_args
        sys.argv = [sys.argv[0]] + db_args
        db_cli_main()
        return None, None
    
    elif args.command == 'notify_drops':
        return 'notify_drops', {'limit': getattr(args, 'limit', None)}
    
    else:
        # 没有匹配的命令，返回None表示不执行任何操作
        return None, None
