# meta developer: @spylaq
# meta desc: ИИ-ассистент на OpenRouter (бесплатные модели)

from .. import loader, utils
import aiohttp

@loader.tds
class AIGeminiMod(loader.Module):
    """ИИ-ассистент на OpenRouter — бесплатно"""

    strings = {"name": "AIGemini"}

    def __init__(self):
        self.config = loader.ModuleConfig(
            loader.ConfigValue(
                "api_key",
                "",
                "API ключ от openrouter.ai/settings/keys",
                validator=loader.validators.Hidden()
            ),
            loader.ConfigValue(
                "model",
                "meta-llama/llama-3.1-8b-instruct:free",
                "Модель (бесплатные: meta-llama/llama-3.1-8b-instruct:free)",
            ),
            loader.ConfigValue(
                "system_prompt",
                "Ты полезный ассистент. Отвечай кратко и по делу.",
                "Системный промпт для ИИ",
            ),
        )
        self._history = {}

    async def _ask_ai(self, prompt: str, chat_id: int) -> str:
        api_key = self.config["api_key"]
        if not api_key:
            return "❌ API ключ не задан! Напиши .config AIGemini и вставь ключ."

        if chat_id not in self._history:
            self._history[chat_id] = []

        self._history[chat_id].append({
            "role": "user",
            "content": prompt
        })

        messages = [
            {"role": "system", "content": self.config["system_prompt"]}
        ] + self._history[chat_id]

        payload = {
            "model": self.config["model"],
            "messages": messages,
            "max_tokens": 1024,
        }

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://hikka.io",
            "X-Title": "Hikka Userbot",
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://openrouter.ai/api/v1/chat/completions",
                json=payload,
                headers=headers
            ) as resp:
                if resp.status != 200:
                    error = await resp.text()
                    return f"❌ Ошибка API ({resp.status}): {error[:300]}"
                data = await resp.json()

        try:
            answer = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError):
            return f"❌ Неожиданный ответ: {str(data)[:200]}"

        self._history[chat_id].append({
            "role": "assistant",
            "content": answer
        })

        if len(self._history[chat_id]) > 20:
            self._history[chat_id] = self._history[chat_id][-20:]

        return answer

    async def aicmd(self, message):
        """.ai <вопрос> — спросить ИИ"""
        args = utils.get_args_raw(message)
        if not args:
            return await utils.answer(message, "❌ Напиши вопрос: .ai Что такое Python?")

        await utils.answer(message, "🤔 Думаю...")
        answer = await self._ask_ai(args, message.chat_id)
        await utils.answer(message, f"🤖 <b>AI:</b>\n\n{answer}")

    async def airesetcmd(self, message):
        """.aireset — сбросить историю диалога"""
        self._history[message.chat_id] = []
        await utils.answer(message, "🔄 История сброшена!")

    async def aimodecmd(self, message):
        """.aimode — показать настройки"""
        await utils.answer(
            message,
            f"⚙️ <b>Настройки:</b>\n\n"
            f"🧠 Модель: <code>{self.config['model']}</code>\n"
            f"📝 Промпт: {self.config['system_prompt']}"
        )
        
