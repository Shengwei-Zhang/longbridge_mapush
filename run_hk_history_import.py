#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
港股历史K线数据导入快速启动脚本
提供简单的命令行界面
"""

import sys
import argparse
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))

from import_hk_history_kline import HKHistoryKlineImporter


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='港股历史K线数据导入工具')
    parser.add_argument('--symbol', '-s', type=str, help='指定股票代码（如：700.HK）')
    parser.add_argument('--start-date', '-d', type=str, default='2004-06-01', 
                       help='起始日期（格式：YYYY-MM-DD，默认：2004-06-01）')
    parser.add_argument('--all', '-a', action='store_true', 
                       help='导入所有港股的历史数据')
    parser.add_argument('--test', '-t', action='store_true', 
                       help='测试模式，只导入腾讯控股(700.HK)')
    parser.add_argument('--delay', type=float, default=1.0, 
                       help='请求间隔时间（秒，默认：1.0）')
    
    args = parser.parse_args()
    
    print("港股历史K线数据导入工具")
    print("=" * 50)
    
    # 创建导入器
    importer = HKHistoryKlineImporter()
    
    # 获取数据库中的最早日期
    earliest_date = importer.get_earliest_date_in_db()
    if earliest_date:
        print(f"数据库中最早日期的港股K线数据: {earliest_date}")
    else:
        print("数据库中没有港股K线数据")
        return
    
    try:
        if args.test:
            # 测试模式
            print("测试模式：导入腾讯控股(700.HK)的历史数据...")
            success, fail = importer.import_single_stock_history(
                "700.HK", 
                start_date=args.start_date,
                end_date=earliest_date
            )
            print(f"测试完成: 成功 {success} 条，失败 {fail} 条")
            
        elif args.symbol:
            # 导入指定股票
            print(f"导入 {args.symbol} 的历史数据...")
            success, fail = importer.import_single_stock_history(
                args.symbol, 
                start_date=args.start_date,
                end_date=earliest_date
            )
            print(f"导入完成: 成功 {success} 条，失败 {fail} 条")
            
        elif args.all:
            # 导入所有港股
            print("导入所有港股的历史数据...")
            print("注意：这将需要很长时间，请确保网络稳定")
            confirm = input("确认继续？(y/N): ")
            if confirm.lower() == 'y':
                success, fail = importer.import_all_hk_history(
                    start_date=args.start_date,
                    delay=args.delay
                )
                print(f"所有港股导入完成: 成功 {success} 条，失败 {fail} 条")
            else:
                print("操作已取消")
        else:
            # 显示帮助信息
            print("请指定操作模式：")
            print("  --test, -t     测试模式（导入腾讯控股）")
            print("  --symbol, -s   指定股票代码")
            print("  --all, -a      导入所有港股")
            print("\n示例：")
            print("  python run_hk_history_import.py --test")
            print("  python run_hk_history_import.py --symbol 700.HK")
            print("  python run_hk_history_import.py --all")
            
    except KeyboardInterrupt:
        print("\n操作被用户中断")
    except Exception as e:
        print(f"运行过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
