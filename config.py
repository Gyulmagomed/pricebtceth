import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv('BOT_TOKEN')
ADMIN_ID = os.getenv('ADMIN_ID')  # Ваш ID для уведомлений

# Настройки API
COINGECKO_API_URL = "https://api.coingecko.com/api/v3/simple/price"

# Поддерживаемые криптовалюты
CRYPTO_SYMBOLS = {
    'BTC': 'bitcoin',
    'ETH': 'ethereum'
}