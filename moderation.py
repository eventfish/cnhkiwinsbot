import discord
from discord import app_commands
from discord.ext import commands
from datetime import timedelta

class Moderation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="purge", description="Deletes a number of messages.")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def purge(self, interaction: discord.Interaction, amount: int):
        if amount < 1:
            await interaction.response.send_message("Specify a number **GREATER** than 0.", ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=amount + 1)
        await interaction.followup.send(f"🧹 Deleted {len(deleted) - 1} messages.", ephemeral=True)
    @purge.error
    async def purge_error(self, interaction: discord.Interaction, error):
        if isinstance(error, app_commands.errors.MissingPermissions):
            await interaction.response.send_message("❌ You do not have permissions to use this command.", ephemeral=True)

    @app_commands.command(name="timeout", description="Times out a user for x amount of seconds.")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def timeout(self, interaction: discord.Interaction, member: discord.Member, duration: int, *, reason: str = "No reason provided"):
        if duration < 1:
            await interaction.response.send_message("Duration **MUST** be at least 1 second.", delete_after=5)
            return

        try:
            until = timedelta(seconds=duration)
            await member.timeout(until, reason=reason)
            await interaction.response.send_message(f"⌛ {member.mention} has been timed out for {duration} seconds.", delete_after=5)
        except discord.Forbidden:
            await interaction.response.send_message("❌ I don't have permission to timeout that user.", delete_after=5)
        except Exception as e:
            await interaction.response.send_message("❌ Error occurred when attempting to timeout the user.", delete_after=5)
            print(f"Timeout error: {e}")

    @app_commands.command(name="removeallroles", description="Removes all roles from a user.")
    @app_commands.checks.has_permissions(administrator=True)
    async def removeallroles(self, interaction: discord.Interaction, user: discord.Member):
        try:
            roles_to_remove = [role for role in user.roles if role != interaction.guild.default_role]
            if not roles_to_remove:
                await interaction.response.send_message(f"{user.mention} has no roles to remove.")
                return

            await user.remove_roles(*roles_to_remove, reason=f"Roles removed by {interaction.user}")
            await interaction.response.send_message(f"✅ Removed all roles from {user.mention}.")
        except discord.Forbidden:
            await interaction.response.send_message("❌ I don't have permission to modify that user.")
        except Exception as e:
            await interaction.response.send_message(f"❌ Error: {str(e)}")

    @app_commands.command(name="purgeroles", description="purges all roles from all users in the discord server (except role id 1373523525847224370)")
    @app_commands.checks.has_permissions(administrator=True)
    async def purgeroles(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True)

        PROTECTED_ROLE_ID = 1373523525847224370

        success = 0
        failed = 0
        skipped = 0

        for member in interaction.guild.members:
            try:
                roles_to_remove = [
                    role for role in member.roles
                    if role != interaction.guild.default_role
                    and role.id != PROTECTED_ROLE_ID
                    and role < interaction.guild.me.top_role
                ]

                if not roles_to_remove:
                    skipped += 1
                    continue
                
                await member.remove_roles(
                    *roles_to_remove,
                    reason=f"Roles purged by {interaction.user}"
                )

                success += 1

            except discord.Forbidden:
                failed += 1
            except Exception as e:
                failed += 1
                print(f"Error with {member}: {e}")

        await interaction.followup.send(
            f"""✅ **Purge Complete**
            
            👥 Success: {success}
            ⚠️ Failed: {failed}
            ⏭️ Skipped: {skipped}
            """
                    )

async def setup(bot):
    await bot.add_cog(Moderation(bot))
    print(f"✅ 'moderation.py' Loaded")