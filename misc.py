import discord
from discord import app_commands
from discord.ext import commands
import datetime
from zoneinfo import ZoneInfo

PACIFIC = ZoneInfo("America/Los_Angeles") #pst timezone boy

def format_timestamp(dt: datetime.datetime, style: str = "") -> str:
    """Formats a datetime object into a Discord timestamp string."""
    unix = int(dt.timestamp())
    return f"<t:{unix}{f':{style}' if style else ''}>"


class Misc(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="uptime", description="Shows how long the bot has been up for")
    async def uptime(self, interaction: discord.Interaction):
        launch = self.bot.launch_time.replace(tzinfo=ZoneInfo("UTC")).astimezone(PACIFIC)
        now = datetime.datetime.now(PACIFIC)

        absolute = format_timestamp(launch, "F")   # FULL formatted time
        relative = format_timestamp(launch, "R")   # relative time from activation (x seconds, minutes, hours, days ago)

        await interaction.response.send_message(f"🕒 Bot has been up since {absolute} ({relative}).")      

async def setup(bot):
    await bot.add_cog(Misc(bot))
    print(f"✅ 'misc.py' Loaded")