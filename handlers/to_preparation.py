from aiogram import Router, F
from aiogram.enums import ParseMode
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from keyboards.preparation_task import get_keyboard_preparation_task, start_preparation_task
from states import PreparationState

to_preparation_router = Router()

@to_preparation_router.callback_query(F.data == "to_preparation")
async def to_preparation(callback: CallbackQuery, state: FSMContext):
    await state.update_data(photo=callback.message.photo[0].file_id)
    await state.update_data(caption=callback.message.caption)
    await state.set_state(PreparationState.get_preparation)
    await callback.message.answer(text="<b>Напиши работы которые нужно сделать с автомобилем:</b>")
    await callback.message.delete_reply_markup()
    await callback.answer()

@to_preparation_router.message(PreparationState.get_preparation)
async def get_text_preparation(message: Message, state: FSMContext):
    await state.update_data(text_preparation=message.text)
    await message.answer(text=f"Задачи по подготовке:\n\n"
                              f"<b>{message.text}</b>",
                         reply_markup=await get_keyboard_preparation_task(),
                         parse_mode=ParseMode.HTML)

@to_preparation_router.callback_query(F.data == "that_right")
async def that_right_preparation_text(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    photo = data.get("photo")
    caption = data.get("caption")
    lines = caption.splitlines()
    text = f"{lines[4]}\n{lines[0]}\n{lines[1]}\n{lines[5]}"
    text_preparation = data.get("text_preparation")
    await callback.message.delete_reply_markup()
    await callback.message.answer_photo(photo=photo,
                                        caption=f"{text} \n\n"
                                                f"{text_preparation}",
                                        reply_markup=await start_preparation_task())