import discord
from discord.ext import commands
import settings
import datetime
import asyncio
import os
from zoneinfo import ZoneInfo

PST = ZoneInfo("America/Los_Angeles")

intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.members = True
intents.presences = True
intents.messages = True
intents.voice_states = True 

bot = commands.Bot(command_prefix="!", intents=intents)
bot.launch_time = datetime.datetime.utcnow()
bot.has_started = False

# Constants
bot.BOARD_ROLE_IDS = {
    "President": 1373523810724348054,
    "Vice President": 1373523781150179368,
    "Treasurer": 1373523722874654821,
    "Secretary": 1373523747981496391,
    "DLT": 1373524100827320411,
    "Board Member": 1373523935567675482,
    "Member": 1373513492992229447,
    "Bulletin Editor": 1378496487713018020
}
# channel ids
bot.LOG_CHANNEL_ID = 1373513599829545052
bot.VERIFIED_ROLE_ID = 1373513492992229447
bot.TECHNOLOGY_COMMITTEE_ID = 1373554310809518081
bot.DISTRICT_BOARD_ID = 1373523388412465182
bot.MISSING_ROLE_ID = 1373542887467520011
GUILD_ID = 1372745790447030407
ACTIVITY_LOGGER = 1455313178757169263


@bot.event
async def on_ready():
    if bot.has_started:
        return
    bot.has_started = True

    await bot.change_presence(activity=discord.Activity(
        type=discord.ActivityType.watching,
        name="CNH KIWIN'S 2025-2026!"
    ))

    channel = bot.get_channel(ACTIVITY_LOGGER)
    now_pst = datetime.datetime.now(tz=PST)

    if channel:
        await channel.send(
            f"🟢 **Bot is now active!**\n"
            f"🕒 **Started at:** {now_pst.strftime('%B %d, %Y at %I:%M %p PST')}"
        )
    
    print(f"🟢 Bot is online as {bot.user} (ID: {bot.user.id})")

    try:
        synced = await bot.tree.sync()
        print(f"✅ Synced {len(synced)} slash commands to guild {GUILD_ID}")
    except Exception as e:
        print(f"❌ Failed to sync slash commands: {e}")
@bot.event
async def on_disconnect(): #usually doesn't work half the time but logic is correct!
    channel = bot.get_channel(ACTIVITY_LOGGER)
    now_pst = datetime.datetime.now(tz=PST)

    if channel:
        await channel.send(
            "🔴 **Bot is now INACTIVE**\n"
            f"🕒 **Disconnected:** {now_pst.strftime('%B %d, %Y at %I:%M %p PST')}"
        )

    print("🔴 Bot disconnected")

#easier cog loader imo 
async def load_cogs():
    for filename in os.listdir("."):
        if filename.endswith(".py") and filename not in ["main.py", "settings.py", "school_info_getter.py", "verify.py", "board_member_checker.py"]:
            extension = filename[:-3]
            try:
                await bot.load_extension(extension)
                print(f"✅ Loaded {extension}")
            except Exception as e:
                print(f"❌ Failed to load {extension}: {e}")


async def main():
    async with bot:
        await load_cogs()
        await bot.start(settings.DISCORD_API_SECRET)


if __name__ == "__main__":
    asyncio.run(main())
