# src/cli.py
import argparse
import sys
from pathlib import Path

# 添加数据库CLI模块
sys.path.append(str(Path(__file__).parent))
from database.cli import main as db_cli_main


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
    
    else:
        # 默认显示帮助
        print("使用 'python -m src.cli run' 运行股票筛选")
        print("使用 'python -m src.cli stocks_update' 更新股票基本信息")
        print("使用 'python -m src.cli k_update' 更新K线数据到最新日期")
        print("使用 'python -m src.cli db --help' 查看数据库管理命令")
        return None, None
