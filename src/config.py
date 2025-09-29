# src/config.py
import os
from dotenv import load_dotenv

# 从 .env 文件加载环境变量
# 会自动寻找项目根目录下的 .env 文件
load_dotenv()

# LongPort 配置
APP_KEY = os.getenv("LONGBRIDGE_APP_KEY")
APP_SECRET = os.getenv("LONGBRIDGE_APP_SECRET")
ACCESS_TOKEN= os.getenv("LONGBRIDGE_ACCESS_TOKEN")
# LONGPORT_REGION = os.getenv("LONGPORT_REGION", "sg")

# Telegram 配置
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

FALLBACK_SYMBOLS = [
    "700.HK", "BABA.US", "AAPL.US", "NVDA.US", "TSLA.US", "MSFT.US", "GOOG.US", "META.US", "AMZN.US", 
    "UNH.US"
]

TEST_SYMBOLS = True

# PRINT_SYMBOLS_ONLY=True

# 单次调用 LongPort quotes 的最大标的数（保守一点）
LP_MAX_SYMBOLS_PER_CALL = 80 

# （可选）本轮总上限，避免一次性全市场都拉
LP_MAX_TOTAL_SYMBOLS = 800   # 设 None 则不限制

