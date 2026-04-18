# states.py
from aiogram.fsm.state import State, StatesGroup


class NavigationState(StatesGroup):
    """Состояния навигации по каталогу"""
    main_menu = State()
    brands_list = State()
    models_list = State()
    vehicles_list = State()
    vehicle_details = State()


class SearchState(StatesGroup):
    """Состояния поиска"""
    vin_search = State()
    vin_input = State()


class MenuState(StatesGroup):
    """Состояния главного меню"""
    main = State()
    catalog = State()
    stats = State()
    refresh = State()

class TuskState(StatesGroup):
    engine_number = State()

class PreparationState(StatesGroup):
    get_preparation = State()


class AdminState(StatesGroup):
    """Состояния панели администратора"""
    # Добавление пользователя через контакт
    waiting_contact = State()  # Ожидание контакта
    waiting_position = State()  # Ожидание должности

    # Редактирование
    edit_field = State()
    edit_user_id = State()
    edit_field_name = State()

# states.py
class WorkState(StatesGroup):
    """Состояния для учёта работ"""
    preparation_work = State()
    report_select = State()


