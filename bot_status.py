#NONE OF THIS WORKS IDK HOW TO MAKE IT WORK
# update- actually a good chunk of it works, but the disconnect part basically detects when i lose packets while i run the bot
import discord
from discord.ext import commands

VOICE_CHANNEL_ID = 1373856333933052024  

class BotStatus(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        channel = self.bot.get_channel(VOICE_CHANNEL_ID)
        if isinstance(channel, discord.VoiceChannel):
            await channel.edit(name="Bot Status: 🟢")
        print(f"{self.bot.user} is online!")

    @commands.Cog.listener()
    async def on_disconnect(self):
        channel = self.bot.get_channel(VOICE_CHANNEL_ID)
        if isinstance(channel, discord.VoiceChannel):
            try:
                await channel.edit(name="Bot Status: 🔴")
            except Exception as e:
                print(f"Couldn't set status to 🔴: {e}")
        print(f"{self.bot.user} disconnected.")

async def setup(bot):
    await bot.add_cog(BotStatus(bot))