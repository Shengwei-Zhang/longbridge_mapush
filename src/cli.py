# src/cli.py
import argparse


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='股票筛选和监听API')
    parser.add_argument('--TEST_SYMBOLS', 
                       type=str, 
                       choices=['True', 'False', 'true', 'false'],
                       help='是否使用测试符号 (True/False)')
    return parser.parse_args()


def process_args():
    """处理命令行参数并返回配置"""
    args = parse_args()
    
    # 处理 TEST_SYMBOLS 参数
    test_symbols = None
    if args.TEST_SYMBOLS:
        test_symbols = args.TEST_SYMBOLS.lower() == 'true'
        print(f"[Config] 命令行设置 TEST_SYMBOLS = {test_symbols}")
    
    return test_symbols
