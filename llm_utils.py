from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
from config import vllm_api_base

llm = ChatOpenAI(
    model="leon-se/gemma-3-27b-it-FP8-Dynamic",
    openai_api_base=vllm_api_base,
    openai_api_key="EMPTY",
    temperature=0.7,
    max_tokens=512,
)

async def determine_position_from_greeting(message_text: str) -> str:
    """
    Эта функция определяет вакансию, на которую претендует пользователь, на основе его приветственного сообщения.
    """
    prompt = (
        "Определите, на какую вакансию претендует соискатель на основе следующего сообщения. "
        "Ответ должен быть строго в формате: '[вакансия]'. "
        "Не добавляйте никаких дополнительных объяснений или текста. "
        "Вакансии: Data Scientist, Data Engineer, Data Analyst, MLOps Engineer, Project Manager.\n\n"
        f"Сообщение соискателя: {message_text}\n"
    )

    response = await llm.ainvoke([HumanMessage(content=prompt)])
    position = response.content.strip()
    return position

async def generate_technology_question(answers: list) -> str:
    """
    Эта функция генерирует технологический вопрос на основе ответов пользователя.
    """
    prompt = (
        "На основе ответов соискателя сгенерируйте конкретный вопрос или задачу по технологиям, "
        "которые соискатель указал (как используемые им), и по его выбору в данном вопросе: "
        "'Что вас больше привлекает в работе с данными: исследование данных и создание отчетов "
        "(визуализация данных и анализ для выявления трендов и паттернов), "
        "построение пайплайнов данных и автоматизация процессов "
        "(разработка инфраструктуры для хранения, обработка и передача данных), "
        "или разработка и обучение моделей машинного обучения "
        "(выбор алгоритмов, настройка гиперпараметров и оценка качества моделей)?', "
        "чтобы определить, обладает ли соискатель "
        "необходимыми навыками для желаемой вакансии или ему больше подходит другая вакансия. "
        "Если соискатель не обладает необходимыми навыками (возникает предположение, что он некомпетентный соискатель), "
        "то никаких вопросов задавать не нужно, а ответ должен быть 'Вы подходите на позицию: [Некомпетентный соискатель]'. "
        "Ответ должен быть строго в формате конкретного вопроса или задачи для соискателя! Не пиши ничего лишнего.\n\n"
        "Ответы соискателя:\n"
    )
    for answer in answers:
        prompt += f"- {answer}\n"

    response = await llm.ainvoke([HumanMessage(content=prompt)])
    question = response.content.strip()
    return question

async def check_answer_and_determine_position(answers: list, final_answer: str) -> str:
    """
    Эта функция проверяет ответ пользователя и определяет, на какую вакансию он больше подходит.
    """
    prompt = (
        "На основе следующих ответов соискателя и его финального ответа определите, "
        "на какую вакансию он больше подходит. "
        "Ответ должен быть строго в формате: 'Вы подходите на позицию: [вакансия]', то есть название вакансии должно быть прописано в квадратных скобках. "
        "Не добавляйте никаких дополнительных объяснений или текста. "
        "Вакансии: [Data Scientist], [Data Engineer], [Data Analyst], [MLOps Engineer], [Project Manager], [Некомпетентный соискатель].\n\n"
        "Ответы соискателя:\n"
    )
    for answer in answers:
        prompt += f"- {answer}\n"

    prompt += f"\nФинальный ответ соискателя: {final_answer}\n"

    response = await llm.ainvoke([HumanMessage(content=prompt)])
    position = response.content.strip()
    return position
