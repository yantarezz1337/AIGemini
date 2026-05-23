# meta developer: @your_nick
# meta desc: ИИ-ассистент на базе Google Gemini (бесплатный API)

from .. import loader, utils
import aiohttp
import json

@loader.tds
class AIGeminiMod(loader.Module):
    """ИИ-ассистент на Google Gemini — бесплатно"""

    strings = {"name": "AIGemini"}

    def __init__(self):
        self.config = loader.ModuleConfig(
            loader.ConfigValue(
                "api_key",
                "",
                "API ключ от Google AI Studio (aistudio.google.com)",
                validator=loader.validators.Hidden()
            ),
            loader.ConfigValue(
                "model",
                "gemini-1.5-flash",
                "Модель Gemini (gemini-1.5-flash — бесплатная)",
            ),
            loader.ConfigValue(
                "system_prompt",
                "Ты полезный ассистент. Отвечай кратко и по делу.",
                "Системный промпт для ИИ",
            ),
        )
        self._history = {}  # история диалога по chat_id

    async def _ask_gemini(self, prompt: str, chat_id: int) -> str:
        """Отправляет запрос к Gemini API с историей диалога"""
        api_key = self.config["api_key"]
        if not api_key:
            return "❌ API ключ не задан! Напиши .config AIGemini и вставь ключ."

        model = self.config["model"]
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={api_key}"
        )

        # Инициализируем историю для этого чата
        if chat_id not in self._history:
            self._history[chat_id] = []

        # Добавляем сообщение пользователя в историю
        self._history[chat_id].append({
            "role": "user",
            "parts": [{"text": prompt}]
        })

        payload = {
            "system_instruction": {
                "parts": [{"text": self.config["system_prompt"]}]
            },
            "contents": self._history[chat_id],
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": 1024,
            }
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload) as resp:
                if resp.status != 200:
                    error = await resp.text()
                    return f"❌ Ошибка API ({resp.status}): {error[:200]}"

                data = await resp.json()

        try:
            answer = data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError):
            return "❌ Не удалось получить ответ от Gemini"

        # Добавляем ответ модели в историю
        self._history[chat_id].append({
            "role": "model",
            "parts": [{"text": answer}]
        })

        # Ограничиваем историю последними 20 сообщениями (10 диалогов)
        if len(self._history[chat_id]) > 20:
            self._history[chat_id] = self._history[chat_id][-20:]

        return answer

    async def aicmd(self, message):
        """.ai <вопрос> — спросить ИИ (с памятью диалога)"""
        args = utils.get_args_raw(message)
        if not args:
            return await utils.answer(message, "❌ Напиши вопрос после команды: .ai Что такое Python?")

        await utils.answer(message, "🤔 Думаю...")

        chat_id = message.chat_id
        answer = await self._ask_gemini(args, chat_id)

        await utils.answer(message, f"🤖 <b>Gemini:</b>\n\n{answer}")

    async def airesetcmd(self, message):
        """.aireset — сбросить историю диалога в этом чате"""
        chat_id = message.chat_id
        self._history[chat_id] = []
        await utils.answer(message, "🔄 История диалога сброшена!")

    async def aimodecmd(self, message):
        """.aimode — показать текущую модель и системный промпт"""
        await utils.answer(
            message,
            f"⚙️ <b>Настройки AIGemini:</b>\n\n"
            f"🧠 Модель: <code>{self.config['model']}</code>\n"
            f"📝 Промпт: {self.config['system_prompt']}"
        )
      
