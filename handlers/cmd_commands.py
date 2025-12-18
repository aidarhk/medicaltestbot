from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.filters.callback_data import CallbackData
import asyncio
import random
import re
from parse_test import parse_txt_test
from copy import deepcopy

router = Router()

class TestCallback(CallbackData, prefix="test"):
    action: str
    question_id: int
    answer_letter: str = ""

class TestStates(StatesGroup):
    testing = State()
    results = State()

ORIGINAL_TESTS = parse_txt_test("test.txt")

@router.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await message.answer(
        "📚 Тестирование готово! 📚\n\n"
        "Нажмите кнопку чтобы начать тест:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🚀 Начать тест", callback_data="test_start")]
        ])
    )

@router.callback_query(F.data == "test_start")
async def start_test(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.edit_text("🔄 Загрузка теста...")
    await state.set_state(TestStates.testing)
    
    shuffled_questions = deepcopy(ORIGINAL_TESTS)
    random.shuffle(shuffled_questions)
    correct_answers = {i: question[-1] for i, question in enumerate(shuffled_questions)}
    
    await state.update_data(
        shuffled_questions=shuffled_questions,
        current_question=0,
        user_answers={},
        correct_original_letters=correct_answers,
        total_questions=len(shuffled_questions),
        shuffled_answers_per_question={}
    )
    
    await callback.answer()
    await show_question(callback.message, state)

async def show_question(message: types.Message, state: FSMContext):
    user_data = await state.get_data()
    current_q = user_data["current_question"]
    shuffled_questions = user_data["shuffled_questions"]
    question_data = shuffled_questions[current_q]
    
    # Перемешиваем ответы
    answers_texts = [question_data[i] for i in range(1, 5) if question_data[i]]
    random.shuffle(answers_texts)
    
    shuffled_answers = user_data.get("shuffled_answers_per_question", {})
    shuffled_answers[current_q] = answers_texts
    await state.update_data(shuffled_answers_per_question=shuffled_answers)
    
    original_question = question_data[0]
    clean_question = re.sub(r'^\d+\.\s*', '', original_question).strip()
    display_question = f"{current_q + 1}. {clean_question}"
    
    question_text = f"Вопрос {current_q + 1}/{user_data['total_questions']}\n\n{display_question}\n\n"
    
    builder = InlineKeyboardBuilder()
    for i, letter in enumerate('АБВГ'):
        if i < len(answers_texts):
            answer_text = answers_texts[i]
            short_text = answer_text[:50] + '...' if len(answer_text) > 50 else answer_text
            builder.button(
                text=f"{letter}. {short_text}",
                callback_data=TestCallback(action="answer", question_id=current_q, answer_letter=letter).pack()
            )
    
    builder.button(text="⏭️ Пропустить", callback_data=TestCallback(action="next", question_id=current_q).pack())
    builder.adjust(1)
    
    await message.edit_text(question_text, reply_markup=builder.as_markup())

@router.callback_query(TestCallback.filter(F.action == "answer"))
async def process_answer(callback: types.CallbackQuery, state: FSMContext, callback_data: TestCallback):
    user_data = await state.get_data()
    current_q = user_data["current_question"]
    shuffled_questions = user_data["shuffled_questions"]
    question_data = shuffled_questions[current_q]
    
    shuffled_answers = user_data.get("shuffled_answers_per_question", {})
    answers_texts = shuffled_answers[current_q]
    
    user_answer = callback_data.answer_letter
    correct_original_letter = user_data["correct_original_letters"][current_q]
    
    correct_original_index = ord(correct_original_letter) - ord('А') + 1
    correct_original_text = question_data[correct_original_index]
    
    correct_position = answers_texts.index(correct_original_text)
    correct_shuffled_letter = chr(ord('А') + correct_position)
    
    is_correct = user_answer == correct_shuffled_letter
    
    user_answers = user_data.get("user_answers", {})
    user_answers[current_q] = user_answer
    await state.update_data(user_answers=user_answers)
    
    if is_correct:
        result_text = "✅ Правильно!\n"
        await callback.message.edit_text(
            f"{result_text}\n\nВопрос {current_q + 1}/{user_data['total_questions']}\n⏳ Переход к следующему вопросу..."
        )
        await asyncio.sleep(1)
    else:
        result_text = f"❌ Неправильно.\nПравильный ответ ({correct_shuffled_letter}): {correct_original_text}\n"
        await callback.message.edit_text(
            f"{result_text}\n\nВопрос {current_q + 1}/{user_data['total_questions']}\n⏳ Переход к следующему вопросу..."
        )
        await asyncio.sleep(4)
    
    if current_q + 1 < user_data["total_questions"]:
        await state.update_data(current_question=current_q + 1)
        await show_question(callback.message, state)
    else:
        await show_results(callback.message, state)

@router.callback_query(TestCallback.filter(F.action == "next"))
async def skip_question(callback: types.CallbackQuery, state: FSMContext, callback_data: TestCallback):
    user_data = await state.get_data()
    current_q = user_data["current_question"]
    
    await callback.answer("⏭️ Вопрос пропущен")
    
    if current_q + 1 < user_data["total_questions"]:
        await state.update_data(current_question=current_q + 1)
        await show_question(callback.message, state)
    else:
        await show_results(callback.message, state)

async def show_results(message: types.Message, state: FSMContext):
    await state.set_state(TestStates.results)
    
    user_data = await state.get_data()
    user_answers = user_data.get("user_answers", {})
    shuffled_questions = user_data["shuffled_questions"]
    shuffled_answers_dict = user_data.get("shuffled_answers_per_question", {})
    total = user_data["total_questions"]
    
    correct_count = 0
    results_details = []
    
    for q_id in range(total):
        if q_id not in user_answers:
            results_details.append(f"{q_id+1}. ⏭️ пропущен")
            continue
        
        question_data = shuffled_questions[q_id]
        answers_texts = shuffled_answers_dict[q_id]
        user_answer = user_answers[q_id]
        correct_original_letter = user_data["correct_original_letters"][q_id]
        
        correct_original_index = ord(correct_original_letter) - ord('А') + 1
        correct_original_text = question_data[correct_original_index]
        correct_position = answers_texts.index(correct_original_text)
        correct_shuffled_letter = chr(ord('А') + correct_position)
        
        is_correct = user_answer == correct_shuffled_letter
        if is_correct:
            correct_count += 1
        
        #results_details.append(f"{q_id+1}. {'✅' if is_correct else '❌'} Вы: {user_answer} | Правильно: {correct_shuffled_letter}")
    
    results_text = f"📊 Результаты теста\n\n"
    results_text += f"✅ Правильных: {correct_count}/{total}\n"
    results_text += f"📈 Успешность: {correct_count/total*100:.1f}%\n\n"
    #results_text += "Ваши ответы:\n" + "\n".join(results_details)
    
    builder = InlineKeyboardBuilder()
    builder.button(text="🔄 Перепройти тест", callback_data="test_restart")
    builder.button(text="🏠 Главное меню", callback_data="main_menu")
    builder.adjust(1)
    
    await message.edit_text(results_text, reply_markup=builder.as_markup())

@router.callback_query(F.data == "test_restart")
async def restart_test(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await start_test(callback, state)

@router.callback_query(F.data == "main_menu")
async def go_main_menu(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        "🏠 Главное меню\n\nНажмите кнопку чтобы начать тест:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🚀 Начать тест", callback_data="test_start")]
        ])
    )
