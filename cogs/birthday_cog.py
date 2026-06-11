import discord
from discord.ext import commands, tasks
from discord import app_commands
import database
import datetime
import logging
import random
from typing import Optional, List

logger = logging.getLogger("birthday_bot.cog")

MONTH_NAMES_RU = {
    1: "января",
    2: "февраля",
    3: "марта",
    4: "апреля",
    5: "мая",
    6: "июня",
    7: "июля",
    8: "августа",
    9: "сентября",
    10: "октября",
    11: "ноября",
    12: "декабря"
}

# Список красивых и теплых поздравлений для рандомизации
WISHES = [
    "Желаем, чтобы каждый день приносил вдохновение, новые свершения и море искренних улыбок! 🌟",
    "Пусть ваша жизнь будет наполнена яркими красками, верными друзьями и потрясающими моментами! 🚀",
    "Желаем безграничного счастья, крепкого здоровья, любви и реализации всех самых смелых планов! 💎",
    "Пусть удача сопутствует во всех начинаниях, а каждый миг дарит радость и тепло! 🎉",
    "Желаем гармонии во всем, неиссякаемой энергии, верных единомышленников и грандиозных побед! 🏆",
    "Пусть каждый день открывает новые возможности, а близкие всегда окружают теплом и заботой! 🔥",
    "Желаем крепкого здоровья, финансового благополучия, неиссякаемого оптимизма и душевного равновесия! 🌟"
]

def validate_date(day: int, month: int, year: Optional[int] = None) -> bool:
    """
    Проверяет, является ли дата корректной.
    Если год не указан, используется високосный год (2000) для поддержки 29 февраля.
    """
    check_year = year if year is not None else 2000
    try:
        datetime.date(check_year, month, day)
        return True
    except ValueError:
        return False


def create_birthday_embed(guild_name: str, guild_icon_url: Optional[str], active_celebrants: List[tuple], day: int, month: int) -> discord.Embed:
    """
    Создает премиальный и красивый Embed для поздравления.
    """
    embed = discord.Embed(
        title="🎉 С ДНЕМ РОЖДЕНИЯ! 🎉",
        color=discord.Color.from_rgb(255, 107, 139),  # Красивый неоново-розовый цвет
        timestamp=datetime.datetime.now()
    )
    
    # Выбираем случайное поздравление
    wish = random.choice(WISHES)
    
    # Форматируем упоминания пользователей и рассчитываем возраст
    mentions_list = []
    for member, year in active_celebrants:
        if year:
            current_year = datetime.datetime.now().year
            age = current_year - year
            mentions_list.append(f"✨ {member.mention} — **исполняется {age}!** 🎈")
        else:
            mentions_list.append(f"✨ {member.mention} 🎁")

    celebrants_str = "\n".join(mentions_list)
    month_name = MONTH_NAMES_RU[month]
    
    embed.description = (
        f"🌟 Сегодня особенный день для нашего сервера **{guild_name}**! 🌟\n\n"
        f"С радостью поздравляем именинников дня (**{day} {month_name}**):\n"
        f"{celebrants_str}\n\n"
        f"> **{wish}**\n\n"
        f"Друзья, давайте засыпем их поздравлениями и теплыми словами! 🎉🥂🎂"
    )
    
    # Качественная картинка праздничного торта со свечами
    embed.set_thumbnail(url="https://i.imgur.com/x0RjT5O.png")
    
    footer_text = f"С любовью, Администрация {guild_name}"
    if guild_icon_url:
        embed.set_footer(text=footer_text, icon_url=guild_icon_url)
    else:
        embed.set_footer(text=footer_text)
        
    return embed


class BirthdayCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        # Запуск фоновой задачи
        self.daily_birthday_check.start()

    async def cog_load(self):
        # Запускаем фоновое обновление кэша имен при запуске бота
        self.bot.loop.create_task(self.update_names_cache())

    def cog_unload(self):
        self.daily_birthday_check.cancel()

    async def update_names_cache(self):
        logger.info("Запуск фонового обновления кэша имен участников и серверов...")
        try:
            # Даем боту время подключиться и загрузить кэш
            await self.bot.wait_until_ready()
            
            db = database.load_db()
            
            # Обновляем имена серверов в конфигах
            guilds = db.get("guilds", {})
            for guild_id, cfg in guilds.items():
                guild = self.bot.get_guild(int(guild_id))
                if not guild:
                    try:
                        guild = await self.bot.fetch_guild(int(guild_id))
                    except Exception:
                        pass
                if guild:
                    cfg["guild_name"] = guild.name

            # Обновляем имена в списке дней рождения
            birthdays = db.get("birthdays", [])
            for b in birthdays:
                g_id = b.get("guild_id")
                u_id = b.get("user_id")

                guild = self.bot.get_guild(int(g_id))
                if not guild:
                    try:
                        guild = await self.bot.fetch_guild(int(g_id))
                    except Exception:
                        pass
                if guild:
                    b["guild_name"] = guild.name
                    member = guild.get_member(int(u_id))
                    if member is None:
                        try:
                            member = await guild.fetch_member(int(u_id))
                        except Exception:
                            pass
                    if member:
                        b["username"] = member.display_name
                    else:
                        if "username" not in b:
                            b["username"] = f"Участник ({u_id})"
                else:
                    if "guild_name" not in b:
                        b["guild_name"] = f"Сервер ({g_id})"
                    if "username" not in b:
                        b["username"] = f"Участник ({u_id})"

            db["guilds"] = guilds
            db["birthdays"] = birthdays
            database.save_db(db)
            logger.info("Кэш имен успешно обновлен.")
        except Exception as e:
            logger.error(f"Ошибка при обновлении кэша имен: {e}")

    @app_commands.command(name="set_channel", description="Настроить канал для отправки поздравлений с днем рождения")
    @app_commands.describe(channel="Канал для поздравлений")
    @commands.has_permissions(administrator=True)
    async def set_channel(self, interaction: discord.Interaction, channel: discord.TextChannel):
        guild_id = str(interaction.guild_id)
        success = database.set_guild_config(guild_id, str(channel.id), guild_name=interaction.guild.name)
        
        if success:
            embed = discord.Embed(
                title="✅ Настройка выполнена",
                description=f"Канал для поздравлений успешно установлен на {channel.mention}.",
                color=discord.Color.green()
            )
            await interaction.response.send_message(embed=embed)
        else:
            await interaction.response.send_message("❌ Не удалось сохранить настройки в базу данных. Попробуйте еще раз.", ephemeral=True)

    @app_commands.command(name="set_birthday", description="Установить или обновить дату своего рождения")
    @app_commands.describe(
        day="День (1-31)",
        month="Месяц (1-12)",
        year="Год (необязательно)"
    )
    async def set_birthday(self, interaction: discord.Interaction, day: int, month: int, year: Optional[int] = None):
        # Проверка валидности даты
        if not (1 <= month <= 12):
            await interaction.response.send_message("❌ Месяц должен быть числом от 1 до 12.", ephemeral=True)
            return

        if not (1 <= day <= 31):
            await interaction.response.send_message("❌ День должен быть числом от 1 до 31.", ephemeral=True)
            return

        if year is not None and not (1900 <= year <= datetime.datetime.now().year):
            await interaction.response.send_message(f"❌ Год должен быть в диапазоне от 1900 до {datetime.datetime.now().year}.", ephemeral=True)
            return

        if not validate_date(day, month, year):
            await interaction.response.send_message("❌ Указана некорректная дата (например, 31 февраля). Проверьте введенные значения.", ephemeral=True)
            return

        user_id = str(interaction.user.id)
        guild_id = str(interaction.guild_id)

        # Сначала убедимся, что сервер настроен (есть канал для поздравлений)
        guild_config = database.get_guild_config(guild_id)
        if not guild_config:
            await interaction.response.send_message(
                "⚠️ На этом сервере еще не настроен канал для поздравлений. Пожалуйста, попросите администратора настроить его с помощью `/set_channel`.",
                ephemeral=True
            )
            return

        success = database.set_user_birthday(
            user_id, 
            guild_id, 
            day, 
            month, 
            year, 
            username=interaction.user.display_name, 
            guild_name=interaction.guild.name
        )
        
        if success:
            month_name = MONTH_NAMES_RU[month]
            date_str = f"{day} {month_name}"
            if year:
                date_str += f" {year} года"
                
            embed = discord.Embed(
                title="🎉 День рождения сохранен!",
                description=f"Ваш день рождения успешно установлен на **{date_str}**.",
                color=discord.Color.blue()
            )
            await interaction.response.send_message(embed=embed)
        else:
            await interaction.response.send_message("❌ Не удалось сохранить дату. Пожалуйста, попробуйте позже.", ephemeral=True)

    @app_commands.command(name="remove_birthday", description="Удалить информацию о своем дне рождения")
    async def remove_birthday(self, interaction: discord.Interaction):
        user_id = str(interaction.user.id)
        guild_id = str(interaction.guild_id)

        # Проверим, есть ли день рождения в БД
        existing = database.get_user_birthday(user_id, guild_id)
        if not existing:
            await interaction.response.send_message("ℹ️ Ваш день рождения не был зарегистрирован в системе.", ephemeral=True)
            return

        success = database.remove_user_birthday(user_id, guild_id)
        if success:
            embed = discord.Embed(
                title="🗑️ Данные удалены",
                description="Ваш день рождения успешно удален из базы данных.",
                color=discord.Color.orange()
            )
            await interaction.response.send_message(embed=embed)
        else:
            await interaction.response.send_message("❌ Не удалось удалить данные. Пожалуйста, попробуйте позже.", ephemeral=True)

    @app_commands.command(name="birthdays", description="Показать список всех дней рождения участников сервера")
    async def birthdays_list(self, interaction: discord.Interaction):
        guild_id = str(interaction.guild_id)
        records = database.get_birthdays_by_guild(guild_id)

        if not records:
            await interaction.response.send_message("ℹ️ На этом сервере еще никто не указал свой день рождения.", ephemeral=True)
            return

        active_birthdays = []
        guild = interaction.guild

        await interaction.response.defer()  # Откладываем ответ, так как проверка участников может занять время

        for rec in records:
            member_id = int(rec["user_id"])
            member = guild.get_member(member_id)
            if member is None:
                try:
                    member = await guild.fetch_member(member_id)
                except discord.NotFound:
                    # Участник покинул сервер
                    continue
                except discord.HTTPException:
                    continue

            active_birthdays.append((member, rec["birth_day"], rec["birth_month"], rec.get("birth_year")))

        if not active_birthdays:
            await interaction.followup.send("ℹ️ Все пользователи, зарегистрировавшие дни рождения, покинули сервер.")
            return

        # Сортируем по месяцу и дню
        active_birthdays.sort(key=lambda x: (x[2], x[1]))

        embed = discord.Embed(
            title=f"🎂 Дни рождения участников {guild.name}",
            color=discord.Color.purple(),
            timestamp=datetime.datetime.now()
        )

        description_lines = []
        for member, day, month, year in active_birthdays:
            month_name = MONTH_NAMES_RU[month]
            date_str = f"**{day} {month_name}**"
            if year:
                current_year = datetime.datetime.now().year
                age = current_year - year
                today = datetime.date.today()
                if (today.month, today.day) < (month, day):
                    age -= 1
                age_str = f" ({age} л.)"
            else:
                age_str = ""

            description_lines.append(f"• {member.mention} — {date_str}{age_str}")

        embed.description = "\n".join(description_lines)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="test_birthdays", description="[Админ] Протестировать отправку поздравлений (можно указать конкретный день и месяц)")
    @app_commands.describe(
        day="День (1-31), по умолчанию сегодня",
        month="Месяц (1-12), по умолчанию сегодня"
    )
    @commands.has_permissions(administrator=True)
    async def test_birthdays(self, interaction: discord.Interaction, day: Optional[int] = None, month: Optional[int] = None):
        await interaction.response.defer(ephemeral=True)

        now = datetime.datetime.now()
        target_day = day if day is not None else now.day
        target_month = month if month is not None else now.month

        if not (1 <= target_month <= 12) or not (1 <= target_day <= 31) or not validate_date(target_day, target_month):
            await interaction.followup.send("❌ Указана некорректная дата для тестирования.", ephemeral=True)
            return

        # Проверим, настроен ли канал
        guild_id = str(interaction.guild_id)
        config = database.get_guild_config(guild_id)
        if not config or not config.get("congrats_channel_id"):
            await interaction.followup.send(
                "❌ На этом сервере не настроен канал для поздравлений. Используйте `/set_channel` перед тестированием.",
                ephemeral=True
            )
            return

        congratulated = await self.congratulate_for_date(target_day, target_month, target_guild=interaction.guild)

        if congratulated:
            names = ", ".join([m.display_name for m in congratulated])
            await interaction.followup.send(
                f"✅ Тест успешно выполнен! Отправлено поздравление для участников: **{names}** на дату {target_day}.{target_month}.",
                ephemeral=True
            )
        else:
            await interaction.followup.send(
                f"ℹ️ Тест выполнен, но на дату **{target_day}.{target_month}** не найдено зарегистрированных участников на этом сервере. "
                "Зарегистрируйте день рождения на эту дату с помощью `/set_birthday`, чтобы проверить отправку.",
                ephemeral=True
            )

    async def congratulate_for_date(self, day: int, month: int, target_guild: Optional[discord.Guild] = None) -> List[discord.Member]:
        """
        Основная логика отправки поздравлений на указанную дату.
        Если target_guild передан, поздравление отправляется только для этого сервера.
        Возвращает список пользователей, которые были поздравлены.
        """
        todays_birthdays = database.get_todays_birthdays(day, month)
        if not todays_birthdays:
            logger.info(f"На дату {day}.{month} нет именинников.")
            return []

        # Группируем именинников по серверам (guild_id)
        birthdays_by_guild = {}
        for rec in todays_birthdays:
            g_id = rec["guild_id"]
            if target_guild and g_id != str(target_guild.id):
                continue
            if g_id not in birthdays_by_guild:
                birthdays_by_guild[g_id] = []
            birthdays_by_guild[g_id].append(rec)

        congratulated_members = []

        for guild_id, records in birthdays_by_guild.items():
            if target_guild and str(target_guild.id) == guild_id:
                guild = target_guild
            else:
                guild = self.bot.get_guild(int(guild_id))
                if not guild:
                    try:
                        guild = await self.bot.fetch_guild(int(guild_id))
                    except Exception as e:
                        logger.error(f"Не удалось получить сервер {guild_id}: {e}")
                        continue

            # Получаем настройки канала
            config = database.get_guild_config(guild_id)
            if not config or not config.get("congrats_channel_id"):
                logger.warning(f"Канал для поздравлений не настроен на сервере {guild.name} ({guild_id}).")
                continue

            channel_id = int(config["congrats_channel_id"])
            channel = guild.get_channel(channel_id)
            if not channel:
                try:
                    channel = await guild.fetch_channel(channel_id)
                except Exception as e:
                    logger.error(f"Не удалось получить канал {channel_id} на сервере {guild.name}: {e}")
                    continue

            # Фильтруем именинников, проверяя их членство на сервере
            active_celebrants = []
            for rec in records:
                user_id = int(rec["user_id"])
                member = guild.get_member(user_id)
                if member is None:
                    try:
                        member = await guild.fetch_member(user_id)
                    except discord.NotFound:
                        # Участник покинул сервер! Пропускаем его.
                        logger.info(f"Пользователь {user_id} покинул сервер {guild.name}, поздравление пропущено.")
                        continue
                    except Exception as e:
                        logger.error(f"Ошибка при проверке членства {user_id} на сервере {guild.name}: {e}")
                        continue
                
                active_celebrants.append((member, rec.get("birth_year")))
                congratulated_members.append(member)

            if not active_celebrants:
                continue

            # Создаем красивое поздравление
            guild_icon_url = guild.icon.url if guild.icon else None
            embed = create_birthday_embed(guild.name, guild_icon_url, active_celebrants, day, month)

            # Отправляем
            try:
                # Тегаем именинников и указанную роль 1500867553944272957
                pings = [member.mention for member, _ in active_celebrants]
                pings.append("<@&1500867553944272957>")
                content = " ".join(pings)
                await channel.send(content=content, embed=embed)
                logger.info(f"Успешно отправлено поздравление в {channel.name} на сервере {guild.name}.")
            except Exception as e:
                logger.error(f"Ошибка при отправке поздравления на сервер {guild.name}: {e}")

        return congratulated_members

    # Фоновая задача, запускается каждые 24 часа.
    # Запуск в 9:00 по московскому времени (UTC+3 -> 6:00 UTC)
    @tasks.loop(time=datetime.time(hour=6, minute=0, tzinfo=datetime.timezone.utc))
    async def daily_birthday_check(self):
        logger.info("Запуск фоновой проверки дней рождения...")
        try:
            today = datetime.datetime.now()
            day = today.day
            month = today.month
            await self.congratulate_for_date(day, month)
        except Exception as e:
            logger.error(f"Критическая ошибка в фоновой задаче daily_birthday_check: {e}")

    @daily_birthday_check.before_loop
    async def before_daily_birthday_check(self):
        await self.bot.wait_until_ready()

    # Обработка ошибок прав для команд
    @set_channel.error
    @test_birthdays.error
    async def admin_commands_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, app_commands.MissingPermissions):
            await interaction.response.send_message("❌ У вас должны быть права Администратора для выполнения этой команды.", ephemeral=True)
        else:
            await interaction.response.send_message(f"❌ Произошла ошибка при выполнении команды: {error}", ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(BirthdayCog(bot))
