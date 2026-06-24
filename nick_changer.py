import discord
from discord.ext import commands

class NameChanger(discord.ui.Modal, title="Change Nickname"):
    name = discord.ui.TextInput(
        label="Full Name",
        placeholder="Enter your FULL name",
        required=True
    )

    async def on_submit(self, interaction: discord.Interaction):
        new_name = self.name.value.strip()
        try:
            await interaction.user.edit(nick=new_name)
            await interaction.response.send_message(
                f"✅ Your nickname has been successfully changed to **{new_name}**.",
                ephemeral=True,
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                "❌ Unable to change nickname. Please contact Evan about this.",
                ephemeral=True,
            )

class NameChangeView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)  # timeout=None = persistent view

    @discord.ui.button(
        label="📝 Change Name",
        style=discord.ButtonStyle.primary,
        custom_id="name_change_button"  # custom_id = persistence key
    )
    async def change_name_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(NameChanger())

class NameChangeCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command()
    @commands.has_guild_permissions(administrator=True)
    async def sendnamepanel(self, ctx):
        """Send name change panel"""
        embed = discord.Embed(
            title="Change Your Nickname (to your real name)",
            description="Press the button below to update your server nickname.\n\n"
                        "PLEASE make sure you enter your **FULL REAL NAME**.",
            color=discord.Color.blurple()
        )
        await ctx.send(embed=embed, view=NameChangeView())

    @commands.Cog.listener()
    async def on_ready(self):
        # register the persistent view when the bot starts up
        self.bot.add_view(NameChangeView())

async def setup(bot):
    await bot.add_cog(NameChangeCog(bot))
    print("✅ 'nick_changer.py' Loaded")
