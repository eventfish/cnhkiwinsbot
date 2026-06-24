import discord
from discord.ext import commands

LOG_CHANNEL_ID = 1373804133337006142
MEMBER_LOG_CHANNEL_ID = 1372745790891757672

class Logger(commands.Cog):
    def __init__(self,bot):
        self.bot = bot

    async def log(self, embed: discord.Embed, channel_id: int):
        channel = self.bot.get_channel(channel_id)
        if channel:
            await channel.send(embed=embed)

    #member join/leave vc logger
    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after): #Logs when people join and leave vc
        embed = discord.Embed(color=discord.Color.purple())
        embed.set_footer(text=f"User ID: {member.id}")
    
        if before.channel is None and after.channel is not None:
            embed.title = "🔊 Joined Voice Channel"
            embed.add_field(name="User", value=member.mention, inline=True)
            embed.add_field(name="Channel", value=after.channel.name, inline=True)
            await self.log(embed, LOG_CHANNEL_ID)

        elif before.channel is not None and after.channel is None:
            embed.title = "🔇 Left Voice Channel"
            embed.add_field(name="User", value=member.mention, inline=True)
            embed.add_field(name="Channel", value=before.channel.name, inline=True)
            await self.log(embed, LOG_CHANNEL_ID)

        elif before.mute != after.mute:
            actor = "Unknown"
            async for entry in member.guild.audit_logs(
                limit = 5, #so it doesnt iterate indefinitely and crashes the bot
                action = discord.AuditLogAction.member_update
            ):
                if entry.target.id == member.id:
                    actor = entry.user
                    break
            
            embed = discord.Embed(
                title="🔇 Server Muted" if after.mute else "🔊 Server Unmuted",
                color=discord.Color.red() if after.mute else discord.Color.green()
            )
            embed.add_field(name="User", value=member.mention, inline=True)
            embed.add_field(name="By", value=getattr(actor, "mention", "Unknown"), inline=True)
            embed.set_footer(text=f"User ID: {member.id}")
            await self.log(embed, LOG_CHANNEL_ID)

        elif before.deaf != after.deaf:
            actor = "Unknown"
            async for entry in member.guild.audit_logs(
                limit=5,
                action=discord.AuditLogAction.member_update
            ):
                if entry.target.id == member.id:
                    actor = entry.user
                    break
                
            embed = discord.Embed(
                title="🔕 Server Deafened" if after.deaf else "🔔 Server Undeafened",
                color=discord.Color.dark_gray() if after.deaf else discord.Color.green()
            )
            embed.add_field(name="User", value=member.mention, inline=True)
            embed.add_field(name="By", value=getattr(actor, "mention", "Unknown"), inline=True)
            embed.set_footer(text=f"User ID: {member.id}")
            await self.log(embed, LOG_CHANNEL_ID)

    #member join logger
    @commands.Cog.listener()
    async def on_member_join(self,member): #Logs when members join 
        embed = discord.Embed(title="💚 Member Joined", description=member.mention, color=discord.Color.green())
        embed.set_footer(text=f"User ID: {member.id}")
        await self.log(embed, MEMBER_LOG_CHANNEL_ID)

    #member leave logger
    @commands.Cog.listener()
    async def on_member_remove(self,member): #Logs when members leave
        embed = discord.Embed(title="💔 Member Left", description=member.mention, color=discord.Color.red())
        embed.set_footer(text=f"User ID: {member.id}")
        await self.log(embed, MEMBER_LOG_CHANNEL_ID)

    #message edit logger
    @commands.Cog.listener() 
    async def on_message_edit(self, before, after): #Logs when message is editted
        if before.author.bot or before.content == after.content:
            return

        embed = discord.Embed(title="✏️ Message Edited", color=discord.Color.orange())
        embed.add_field(name="Author", value=before.author.mention, inline=True)
        embed.add_field(name="Channel", value=before.channel.mention, inline=True)
        embed.add_field(name="Before", value=before.content or "[No Text]", inline=False) #no text mean no option
        embed.add_field(name="After", value=after.content or "[No Text]", inline=False)
        embed.set_footer(text=f"User ID: {before.author.id}")
        await self.log(embed, LOG_CHANNEL_ID)
    
    #message delete logger
    @commands.Cog.listener()
    async def on_message_delete(self, message):
        if message.author.bot:
            return

        embed = discord.Embed(title="🗑️ Message Deleted", color=discord.Color.red())
        embed.add_field(name="Author", value=message.author.mention, inline=True)
        embed.add_field(name="Channel", value=message.channel.mention, inline=True)
        embed.add_field(name="Content", value=message.content or "[No Text]", inline=False)
        embed.set_footer(text=f"User ID: {message.author.id}")
        await self.log(embed, LOG_CHANNEL_ID)

    #ban logger
    @commands.Cog.listener()
    async def on_member_ban(self, guild, user):
        async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.ban):
            if entry.target.id == user.id:
                embed = discord.Embed(title="🔨 Member Banned", color=discord.Color.dark_red())
                embed.add_field(name="User", value=f"{user.mention} ({user.id})", inline=False)
                embed.add_field(name="Banned by", value=f"{entry.user.mention}", inline=False)
                embed.add_field(name="Reason", value=entry.reason or "No reason provided", inline=False)
                embed.set_footer(text=f"User ID: {user.id}")
                await self.log(embed, LOG_CHANNEL_ID)

    #kick logger
    @commands.Cog.listener()
    async def on_member_remove(self, member):
        guild = member.guild
        #check for a ban (if true then dont continue iterating)
        async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.ban):
            if entry.target.id == member.id:
                return
        #iterates if the member removed is NOT a ban
        async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.kick):
            if entry.target.id == member.id:
                embed = discord.Embed(title="👟 Member Kicked", color=discord.Color.orange())
                embed.add_field(name="User", value=f"{member.mention} ({member.id})", inline=False)
                embed.add_field(name="Kicked by", value=f"{entry.user.mention}", inline=False)
                embed.add_field(name="Reason", value=entry.reason or "No reason provided", inline=False)
                embed.set_footer(text=f"User ID: {member.id}")
                await self.log(embed, LOG_CHANNEL_ID)
                return
        # normal leave log jic not a kick
        embed = discord.Embed(title="💔 Member Left", description=member.mention, color=discord.Color.red())
        embed.set_footer(text=f"User ID: {member.id}")
        await self.log(embed, MEMBER_LOG_CHANNEL_ID)

    @commands.Cog.listener()
    async def on_member_update(self, before, after):
        #nick logger
        if before.nick != after.nick:
            embed = discord.Embed(title="📝 Nickname Changed", color=discord.Color.blurple())
            embed.add_field(name="User", value=after.mention, inlnie=True)
            embed.add_field(name="Before", value=before.nick or before.name, inline=False)
            embed.add_field(name="After", value=after.nick or after.name, inline=False)
            embed.set_footer(text=f"User ID: {after.id}")
            await self.log(embed, LOG_CHANNEL_ID)

        #role add remove logger
        if before.roles != after.roles:
            before_roles = set(before.roles)
            after_roles = set(after.roles)

            added_roles = after_roles - before_roles
            removed_roles = before_roles - after_roles

            actor = "Unknown"
            async for entry in after.guild.audit_logs(limit=5, action=discord.AuditLogAction.member_role_update):
                if entry.target.id == after.id:
                    actor = entry.user
                    break
            else:
                actor = "Unknown"

            if added_roles:
                for role in added_roles:
                    embed = discord.Embed(title="➕ Role Added", color=discord.Color.blue())
                    embed.add_field(name="User", value=after.mention, inline=True)
                    embed.add_field(name="Role", value=role.mention, inline=True)
                    embed.add_field(name="By", value=getattr(actor, "mention", actor), inline=True)
                    embed.set_footer(text=f"User ID: {after.id}")
                    await self.log(embed, LOG_CHANNEL_ID)

            if removed_roles:
                for role in removed_roles:
                    embed = discord.Embed(title="➖ Role Removed", color=discord.Color.dark_gold())
                    embed.add_field(name="User", value=after.mention, inline=True)
                    embed.add_field(name="Role", value=role.mention, inline=True)
                    embed.add_field(name="By", value=getattr(actor, "mention", actor), inline=True)
                    embed.set_footer(text=f"User ID: {after.id}")
                    await self.log(embed, LOG_CHANNEL_ID)

async def setup(bot):
    await bot.add_cog(Logger(bot))
    print(f"✅ 'logger.py' Loaded")