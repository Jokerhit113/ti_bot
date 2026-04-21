from aiogram import Router, F, Bot
from aiogram.enums import ParseMode
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove

from handlers.core.get_info_user_to_db import get_info_user_to_db
from keyboards.main_menu_inline import back_to_main_menu_kb
from keyboards.preparation_task import get_keyboard_preparation_task, end_start_preparation_task, menu_preparation_task
from keyboards.preparation_work_kb import get_services_categories_keyboard
from keyboards.reply_keyboard.preparation_task_reply import get_services_reply_keyboard
from setting import AWAIT_PREPARATION
from services.get_datetime import get_datetime
from states import PreparationState

to_preparation_router = Router()


@to_preparation_router.callback_query(F.data == "to_preparation")
async def to_preparation(callback: CallbackQuery, state: FSMContext):
    await state.update_data(photo=callback.message.photo[0].file_id)
    await state.update_data(caption=callback.message.caption)
    await state.set_state(PreparationState.get_preparation)
    await callback.message.answer(text="<b>Выбери и Напиши работы которые нужно сделать с автомобилем:</b>",
                                  reply_markup=await get_services_reply_keyboard())
    sent_message = await callback.message.answer(text=f"<b>Задачи по подготовке:</b>\n\n",
                         reply_markup=await get_keyboard_preparation_task(),
                         parse_mode=ParseMode.HTML)
    message_id = sent_message.message_id
    await state.update_data(message_id=message_id)
    await state.update_data(tasks=[])
    await callback.message.delete_reply_markup()
    await callback.answer()

@to_preparation_router.message(PreparationState.get_preparation)
async def get_text_preparation(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    message_id = data.get("message_id")
    current_tasks = data.get("tasks", [])
    # Текст от пользователя
    new_task = message.text.strip()
    current_tasks.append(new_task)
    await state.update_data(tasks=current_tasks)
    tasks_text = "\n".join([f"• {task}" for task in current_tasks])
    updated_text = (
        f"<b>📋 Задачи по подготовке:</b>\n"
        f"{tasks_text}\n\n"
    )
    await bot.edit_message_text(
        chat_id=message.chat.id,
        message_id=message_id,
        text=updated_text,
        reply_markup=await get_keyboard_preparation_task(),
        parse_mode=ParseMode.HTML
    )
    await state.update_data(text_preparation=current_tasks)


@to_preparation_router.callback_query(F.data == "that_right")
async def that_right_preparation_text(callback: CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data()
    photo = data.get("photo")
    caption = data.get("caption")
    lines = caption.splitlines()
    text = f"{lines[4]}\n{lines[0]}\n{lines[1]}\n{lines[5]}"
    text_preparation = callback.message.text.strip()
    await callback.message.delete_reply_markup()
    await bot.send_photo(chat_id=AWAIT_PREPARATION,
                         photo=photo,
                         caption=f"{text} \n\n"
                                 f"{text_preparation}",
                         reply_markup=await menu_preparation_task())
    await callback.message.answer(text="<b>Задача по подготовке автомобиля отправлена подготовщикам!</b>",
                                  reply_markup=ReplyKeyboardRemove(),
                          parse_mode=ParseMode.HTML)
    await callback.message.answer(text="<b>Для возврата в меню нажми кнопку</b>",
                                  reply_markup=await back_to_main_menu_kb(),
                                  parse_mode=ParseMode.HTML)




@to_preparation_router.callback_query(F.data == "start_preparation")
async def start_preparation(callback: CallbackQuery):
    user_id = callback.from_user.id
    existing = await get_info_user_to_db(user_id)
    if existing:
        if existing.position in ["Техник", "Главный техник", "Главный Администратор"]:
            date_time = await get_datetime()
            await callback.message.edit_caption(caption=f"{callback.message.caption}\n\n"
                                                        f"{existing.last_name} {existing.first_name} <b>Взял автомобиль в работу! {date_time}</b>",
                                                parse_mode=ParseMode.HTML,
                                                reply_markup=await end_start_preparation_task())
            await callback.answer()
        else:
            await callback.answer("Подготовку может делать только ТЕХНИК", show_alert=True)
    else:
        await callback.answer("Нет Доступа к Подготовке", show_alert=True)


@to_preparation_router.callback_query(F.data == "end_preparation")
async def end_preparation(callback: CallbackQuery):
    user_id = callback.from_user.id
    existing = await get_info_user_to_db(user_id)
    if existing:
        if existing.position in ["Техник", "Главный техник", "Главный Администратор"]:
            date_time = await get_datetime()
            await callback.message.edit_caption(caption=f"{callback.message.caption}\n\n"
                                                        f"{existing.last_name} {existing.first_name} <b>Завершил подготовку! {date_time}</b>",
                                                parse_mode=ParseMode.HTML,
                                                reply_markup=await get_services_categories_keyboard())
            await callback.answer()
        else:
            await callback.answer("Подготовку может делать только ТЕХНИК", show_alert=True)
    else:
        await callback.answer("Нет Доступа к Подготовке", show_alert=True)


@to_preparation_router.callback_query(F.data == "preparation_is_completed")
async def preparation_is_completed(callback: CallbackQuery):
    user_id = callback.from_user.id
    existing = await get_info_user_to_db(user_id)
    if existing:
        if existing.position in ["Техник", "Главный техник", "Главный Администратор"]:
            date_time = await get_datetime()
            await callback.message.edit_caption(caption=f"{callback.message.caption}\n\n"
                                                        f"Подготовка Завершена! {date_time}",
                                                reply_markup=None)
            await callback.answer(text="Подготовка авто завершена! Если есть дополнительные работы - пропиши их в комментариях!", show_alert=True)
        else:
            await callback.answer("Подготовку может делать только ТЕХНИК", show_alert=True)
    else:
        await callback.answer("Нет Доступа к Подготовке", show_alert=True)