import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

from config import BOT_TOKEN, ADMIN_ID
from database import Database
from price_checker import price_checker

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Инициализация бота и диспетчера
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
db = Database()

# Состояния FSM
class AlertStates(StatesGroup):
    choosing_crypto = State()
    choosing_alert_type = State()
    setting_price_alert = State()
    setting_stop_loss = State()

# Клавиатуры
def get_main_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📊 Текущие цены")],
            [KeyboardButton(text="🔔 Установить алерт"), KeyboardButton(text="🚫 Стоп-лосс")],
            [KeyboardButton(text="📋 Мои алерты"), KeyboardButton(text="❌ Удалить алерт")]
        ],
        resize_keyboard=True
    )

def get_crypto_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="BTC"), KeyboardButton(text="ETH")],
            [KeyboardButton(text="🔙 Назад")]
        ],
        resize_keyboard=True
    )

# Команды
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    db.add_user(message.from_user.id, message.from_user.username)
    await message.answer(
        "🤖 Добро пожаловать в Crypto Alert Bot!\n\n"
        "Я помогу отслеживать цены BTC и ETH, а также устанавливать стоп-лосс уведомления.\n\n"
        "Доступные команды:\n"
        "• /start - начать работу\n"
        "• /price - текущие цены\n"
        "• /alerts - мои алерты\n"
        "• /help - помощь",
        reply_markup=get_main_keyboard()
    )

@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    await message.answer(
        "📖 Помощь по боту:\n\n"
        "🔹 <b>Текущие цены</b> - актуальные курсы BTC и ETH\n"
        "🔹 <b>Установить алерт</b> - уведомление при достижении цены\n"
        "🔹 <b>Стоп-лосс</b> - уведомление при падении ниже цены\n"
        "🔹 <b>Мои алерты</b> - список активных уведомлений\n"
        "🔹 <b>Удалить алерт</b> - отключение уведомления\n\n"
        "Пример цены: 50000 или 3500.50",
        parse_mode="HTML"
    )

@dp.message(Command("price"))
async def cmd_price(message: types.Message):
    await show_current_prices(message)

@dp.message(Command("alerts"))
async def cmd_alerts(message: types.Message):
    await show_user_alerts(message)

# Обработчики кнопок
@dp.message(F.text == "📊 Текущие цены")
async def show_current_prices(message: types.Message):
    await message.answer("🔄 Запрашиваю актуальные цены...")
    
    btc_price = await price_checker.get_current_price('BTC')
    eth_price = await price_checker.get_current_price('ETH')
    
    if btc_price and eth_price:
        response = (
            "💱 <b>Текущие цены:</b>\n\n"
            f"💰 <b>BTC:</b> ${btc_price:,.2f}\n"
            f"💎 <b>ETH:</b> ${eth_price:,.2f}"
        )
    else:
        response = "❌ Не удалось получить цены. Попробуйте позже."
    
    await message.answer(response, parse_mode="HTML")

@dp.message(F.text == "🔔 Установить алерт")
async def set_price_alert_start(message: types.Message, state: FSMContext):
    await state.set_state(AlertStates.choosing_crypto)
    await message.answer(
        "Выберите криптовалюту:",
        reply_markup=get_crypto_keyboard()
    )

@dp.message(F.text == "🚫 Стоп-лосс")
async def set_stop_loss_start(message: types.Message, state: FSMContext):
    await state.set_state(AlertStates.choosing_crypto)
    await state.update_data(alert_type='stop_loss')
    await message.answer(
        "Выберите криптовалюту для стоп-лосса:",
        reply_markup=get_crypto_keyboard()
    )

@dp.message(F.text == "📋 Мои алерты")
async def show_user_alerts(message: types.Message):
    alerts = db.get_user_alerts(message.from_user.id)
    
    if not alerts:
        await message.answer("📭 У вас нет активных алертов.")
        return
    
    response = "📋 <b>Ваши активные алерты:</b>\n\n"
    for alert in alerts:
        alert_type = "🔔 Цена" if alert['alert_type'] == 'price' else "🚫 Стоп-лосс"
        response += (
            f"ID: {alert['id']}\n"
            f"Монета: {alert['crypto_symbol']}\n"
            f"Тип: {alert_type}\n"
            f"Цель: ${alert['target_price']:,.2f}\n"
            f"───────────────\n"
        )
    
    await message.answer(response, parse_mode="HTML")

@dp.message(F.text == "❌ Удалить алерт")
async def delete_alert_start(message: types.Message):
    alerts = db.get_user_alerts(message.from_user.id)
    
    if not alerts:
        await message.answer("📭 У вас нет активных алертов для удаления.")
        return
    
    response = "❌ <b>Выберите ID алерта для удаления:</b>\n\n"
    for alert in alerts:
        alert_type = "🔔 Цена" if alert['alert_type'] == 'price' else "🚫 Стоп-лосс"
        response += f"ID: {alert['id']} | {alert['crypto_symbol']} | {alert_type} | ${alert['target_price']:,.2f}\n"
    
    response += "\nОтправьте ID алерта для удаления:"
    await message.answer(response, parse_mode="HTML")

@dp.message(F.text.regexp(r'^\d+$'))
async def delete_alert_by_id(message: types.Message):
    # Проверяем, не находится ли пользователь в состоянии FSM
    current_state = await dp.fsm.get_context(bot, message.chat.id, message.from_user.id).get_state()
    if current_state:
        return  # Если в состоянии FSM, игнорируем цифры
    
    alert_id = int(message.text)
    alerts = db.get_user_alerts(message.from_user.id)
    
    alert_ids = [alert['id'] for alert in alerts]
    if alert_id in alert_ids:
        db.deactivate_alert(alert_id)
        await message.answer(
            f"✅ Алерт ID {alert_id} удален.",
            reply_markup=get_main_keyboard()
        )
    else:
        await message.answer(
            "❌ Алерт с таким ID не найден или не принадлежит вам.",
            reply_markup=get_main_keyboard()
        )

# FSM обработчики
# FSM обработчики
@dp.message(AlertStates.choosing_crypto, F.text.in_(["BTC", "ETH"]))
async def crypto_chosen(message: types.Message, state: FSMContext):
    await state.update_data(crypto_symbol=message.text)
    
    data = await state.get_data()
    crypto_symbol = message.text
    
    # Получаем текущую цену
    current_price = await price_checker.get_current_price(crypto_symbol)
    
    if not current_price:
        await message.answer("❌ Не удалось получить текущую цену. Попробуйте позже.")
        await state.clear()
        return
    
    if data.get('alert_type') == 'stop_loss':
        await state.set_state(AlertStates.setting_stop_loss)
        await message.answer(
            f"💰 Текущая цена {crypto_symbol}: ${current_price:,.2f}\n\n"
            "Введите стоп-цену (уведомление при падении НИЖЕ этой цены):\n"
            f"Пример: {current_price * 0.95:,.0f} (на 5% ниже текущей)"
        )
    else:
        await state.set_state(AlertStates.setting_price_alert)
        await message.answer(
            f"💰 Текущая цена {crypto_symbol}: ${current_price:,.2f}\n\n"
            "Введите целевую цену (уведомление при достижении ВЫШЕ этой цены):\n"
            f"Пример: {current_price * 1.05:,.0f} (на 5% выше текущей)"
        )

@dp.message(AlertStates.setting_price_alert)
async def price_alert_set(message: types.Message, state: FSMContext):
    try:
        target_price = float(message.text.replace(',', ''))
        
        if target_price <= 0:
            await message.answer("❌ Цена должна быть положительным числом. Попробуйте еще раз:")
            return
            
        data = await state.get_data()
        crypto_symbol = data['crypto_symbol']
        
        # Получаем текущую цену для проверки
        current_price = await price_checker.get_current_price(crypto_symbol)
        
        if current_price and target_price <= current_price:
            await message.answer(
                f"⚠️ Целевая цена (${target_price:,.2f}) уже ниже или равна текущей (${current_price:,.2f}).\n"
                "Уведомление сработает сразу. Введите цену ВЫШЕ текущей:"
            )
            return
        
        alert_id = db.add_alert(
            user_id=message.from_user.id,
            crypto_symbol=crypto_symbol,
            alert_type='price',
            target_price=target_price
        )
        
        if alert_id:
            await message.answer(
                f"✅ <b>Алерт установлен!</b>\n\n"
                f"💰 Монета: {crypto_symbol}\n"
                f"🎯 Целевая цена: ${target_price:,.2f}\n"
                f"📊 Текущая цена: ${current_price:,.2f}\n"
                f"🆔 ID алерта: {alert_id}\n\n"
                f"Я уведомлю вас, когда цена достигнет ${target_price:,.2f}",
                parse_mode="HTML",
                reply_markup=get_main_keyboard()
            )
        else:
            await message.answer(
                "❌ Ошибка при создании алерта. Попробуйте еще раз.",
                reply_markup=get_main_keyboard()
            )
            
        await state.clear()
        
    except ValueError:
        await message.answer("❌ Пожалуйста, введите корректное число (например: 50000 или 3500.50):")

@dp.message(AlertStates.setting_stop_loss)
async def stop_loss_set(message: types.Message, state: FSMContext):
    try:
        target_price = float(message.text.replace(',', ''))
        
        if target_price <= 0:
            await message.answer("❌ Цена должна быть положительным числом. Попробуйте еще раз:")
            return
            
        data = await state.get_data()
        crypto_symbol = data['crypto_symbol']
        
        # Получаем текущую цену для проверки
        current_price = await price_checker.get_current_price(crypto_symbol)
        
        if current_price and target_price >= current_price:
            await message.answer(
                f"⚠️ Стоп-цена (${target_price:,.2f}) уже выше или равна текущей (${current_price:,.2f}).\n"
                "Уведомление сработает сразу. Введите цену НИЖЕ текущей:"
            )
            return
        
        alert_id = db.add_alert(
            user_id=message.from_user.id,
            crypto_symbol=crypto_symbol,
            alert_type='stop_loss',
            target_price=target_price
        )
        
        if alert_id:
            await message.answer(
                f"✅ <b>Стоп-лосс установлен!</b>\n\n"
                f"💰 Монета: {crypto_symbol}\n"
                f"🛑 Стоп-цена: ${target_price:,.2f}\n"
                f"📊 Текущая цена: ${current_price:,.2f}\n"
                f"🆔 ID алерта: {alert_id}\n\n"
                f"Я уведомлю вас, когда цена упадет ниже ${target_price:,.2f}",
                parse_mode="HTML",
                reply_markup=get_main_keyboard()
            )
        else:
            await message.answer(
                "❌ Ошибка при создании стоп-лосса. Попробуйте еще раз.",
                reply_markup=get_main_keyboard()
            )
            
        await state.clear()
        
    except ValueError:
        await message.answer("❌ Пожалуйста, введите корректное число (например: 50000 или 3500.50):")

@dp.message(F.text == "🔙 Назад")
async def back_to_main(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("Главное меню:", reply_markup=get_main_keyboard())

# Фоновая задача для проверки алертов
async def check_alerts_periodically():
    while True:
        try:
            alerts = db.get_all_active_alerts()
            
            for alert in alerts:
                current_price = await price_checker.get_current_price(alert['crypto_symbol'])
                
                if current_price:
                    db.update_alert_price(alert['id'], current_price)
                    
                    should_trigger = False
                    message_text = ""
                    
                    if alert['alert_type'] == 'price' and current_price >= alert['target_price']:
                        should_trigger = True
                        message_text = (
                            f"🔔 <b>Целевая цена достигнута!</b>\n\n"
                            f"Монета: {alert['crypto_symbol']}\n"
                            f"Текущая цена: ${current_price:,.2f}\n"
                            f"Целевая цена: ${alert['target_price']:,.2f}"
                        )
                    elif alert['alert_type'] == 'stop_loss' and current_price <= alert['target_price']:
                        should_trigger = True
                        message_text = (
                            f"🚫 <b>Стоп-лосс сработал!</b>\n\n"
                            f"Монета: {alert['crypto_symbol']}\n"
                            f"Текущая цена: ${current_price:,.2f}\n"
                            f"Стоп-цена: ${alert['target_price']:,.2f}"
                        )
                    
                    if should_trigger:
                        try:
                            await bot.send_message(
                                alert['user_id'],
                                message_text,
                                parse_mode="HTML"
                            )
                            # Деактивируем алерт после срабатывания
                            db.deactivate_alert(alert['id'])
                        except Exception as e:
                            logger.error(f"Не удалось отправить уведомление пользователю {alert['user_id']}: {e}")
            
            await asyncio.sleep(60)  # Проверка каждую минуту
            
        except Exception as e:
            logger.error(f"Ошибка в фоновой задаче: {e}")
            await asyncio.sleep(60)

# Запуск бота
async def main():
    # Запускаем фоновую задачу
    asyncio.create_task(check_alerts_periodically())
    
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())