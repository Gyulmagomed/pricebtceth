import aiohttp
import asyncio
from typing import Dict, Optional
from config import COINGECKO_API_URL, CRYPTO_SYMBOLS

class PriceChecker:
    def __init__(self):
        self.session = None

    async def get_session(self) -> aiohttp.ClientSession:
        if self.session is None:
            self.session = aiohttp.ClientSession()
        return self.session

    async def get_current_price(self, crypto_symbol: str) -> Optional[float]:
        """Получить текущую цену криптовалюты"""
        if crypto_symbol not in CRYPTO_SYMBOLS:
            return None

        session = await self.get_session()
        try:
            params = {
                'ids': CRYPTO_SYMBOLS[crypto_symbol],
                'vs_currencies': 'usd'
            }
            
            async with session.get(COINGECKO_API_URL, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    coin_id = CRYPTO_SYMBOLS[crypto_symbol]
                    return data[coin_id]['usd']
                else:
                    print(f"Ошибка API: {response.status}")
                    return None
        except Exception as e:
            print(f"Ошибка получения цены: {e}")
            return None

    async def close(self):
        if self.session:
            await self.session.close()

# Глобальный экземпляр
price_checker = PriceChecker()