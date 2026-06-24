import discord
from discord import app_commands
from discord.ext import commands
from board_member_checker import is_dues_paid_member, is_board_member

#manual rejects
class RejectReasonModal(discord.ui.Modal, title="Reject Verification"):
    reason = discord.ui.TextInput(label="Reason for rejection", style=discord.TextStyle.paragraph, required=True)

    def __init__(self, view: 'ApprovalView'):
        super().__init__()
        self.parent_view = view

    async def on_submit(self, interaction: discord.Interaction):
        embed = interaction.message.embeds[0]
        user_id_str = embed.footer.text.split(": ")[1]
        user_id = int(user_id_str)
        user_to_reject = await interaction.client.fetch_user(user_id)

        if not user_to_reject:
            await interaction.response.send_message("Unable to find who to reject.")
            return
        
        try:
            await user_to_reject.send(f"❌ Your verification was rejected:\n**Reason:** {self.reason.value}")
        except discord.Forbidden:
            pass # means user has dms disabled

        # disables the buttons on the original message
        for item in self.parent_view.children:
            item.disabled = True
        await interaction.message.edit(view=self.parent_view)

        await interaction.response.send_message(f"{user_to_reject.mention} was rejected.", ephemeral=True)

        # logs rejections
        log_channel = interaction.client.get_channel(1374172329109749830) # log channel id
        if log_channel:
            log_embed = discord.Embed(title="❌ Verification Rejected", description=f"{user_to_reject.mention}'s verification was rejected.", color=discord.Color.red())
            log_embed.add_field(name="Rejected By", value=interaction.user.mention, inline=True)
            log_embed.add_field(name="Reason", value=self.reason.value, inline=False)
            log_embed.set_footer(text="Bot made by '25-'26 District Technology Chair, Evan Truong", icon_url=interaction.client.user.avatar.url)
            await log_channel.send(embed=log_embed)


# only for manual accept/reject (if person is NOT dues paid, will send manual verification for tech comm)
class ApprovalView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
    
    #gets data from message embed
    async def _get_data_from_embed(self, interaction: discord.Interaction):
        embed = interaction.message.embeds[0]
        user_id_str = embed.footer.text.split(": ")[1]
        user_id = int(user_id_str)
        member = interaction.guild.get_member(user_id)

        user_name = next((field.value for field in embed.fields if field.name == "Name"), None)
        division_name = next((field.value for field in embed.fields if field.name == "Division"), None)

        return member, user_name, division_name

    @discord.ui.button(label="✅ Approve Manually", style=discord.ButtonStyle.success, custom_id="approve_verification")
    async def approve(self, interaction: discord.Interaction, button: discord.ui.Button):
        bot = interaction.client
        member, user_name, division_name = await self._get_data_from_embed(interaction)
        if not member or not user_name or not division_name:
            await interaction.response.send_message("❌ User not found.", ephemeral=True)
            return

        await interaction.response.defer()

        roles_applied = []
        # add the verified role
        verified_role = interaction.guild.get_role(bot.VERIFIED_ROLE_ID)
        if verified_role:
            await member.add_roles(verified_role)
            roles_applied.append(verified_role.name)

        # add the divisional role
        user_division_input = division_name.strip().lower()
        division_role = discord.utils.find(lambda r: r.name.lower().startswith(user_division_input) and "division" in r.name.lower(), interaction.guild.roles)
        if division_role:
            await member.add_roles(division_role)
            roles_applied.append(division_role.name)

        # add the board role(s)
        board_titles = is_board_member(user_name)
        for title in board_titles:
            role = interaction.guild.get_role(bot.BOARD_ROLE_IDS.get(title))
            if role:
                await member.add_roles(role)
                roles_applied.append(role.name)

        await member.edit(nick=user_name)
        await interaction.followup.send(f"{member.mention} has been manually verified ✅", ephemeral=False)

        log_channel = interaction.client.get_channel(1374172329109749830) #reassigning log channel to check

        if log_channel:
            log_embed = discord.Embed(
                title="✅ Verification Approved",
                description=f"{member.mention}'s verification was approved.",
                color=discord.Color.green()
            )
            log_embed.add_field(name="Approved By", value=interaction.user.mention, inline=True)
            log_embed.add_field(name="Name Submitted", value=user_name, inline=True)
            log_embed.add_field(name="Division", value=division_name, inline=True)
            log_embed.add_field(name="Roles Applied", value=", ".join(roles_applied) or "None", inline=False)
            log_embed.set_footer(
                text="Bot made by '25-'26 District Technology Chair, Evan Truong",
                icon_url=interaction.client.user.avatar.url
            )

            await log_channel.send(embed=log_embed)
        
        # disable stuff
        for item in self.children:
            item.disabled = True
        await interaction.message.edit(view=self)


    @discord.ui.button(label="❌ Reject", style=discord.ButtonStyle.danger, custom_id="reject_verification")
    async def reject(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(RejectReasonModal(view=self))


# easuier new mdoal
class VerifyModal(discord.ui.Modal, title="Verification Form"):
    def __init__(self, bot):
        super().__init__()
        self.bot = bot

    name = discord.ui.TextInput(label="Full Name", placeholder="Enter your full, real name EXACTLY as you wrote when you were paying DUES.", required=True)
    division = discord.ui.TextInput(label="KIWIN'S Division", placeholder="Example: 'Jet Division'", required=True)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        user_name = self.name.value
        division_name = self.division.value
        member = interaction.user

        is_verified_member = is_dues_paid_member(user_name)

        if is_verified_member:
            roles_to_add = []
            roles_applied_names = []

            # add verify role
            verified_role = interaction.guild.get_role(self.bot.VERIFIED_ROLE_ID)
            if verified_role:
                roles_to_add.append(verified_role)
                roles_applied_names.append(verified_role.name)

            # add divisional role
            user_division_input = division_name.strip().lower()
            division_role = discord.utils.find(lambda r: r.name.lower().startswith(user_division_input) and "division" in r.name.lower(), interaction.guild.roles)
            if division_role:
                roles_to_add.append(division_role)
                roles_applied_names.append(division_role.name)

            # logic loop to finally check what board they fall under
            board_titles = is_board_member(user_name)
            for title in board_titles:
                role_id = self.bot.BOARD_ROLE_IDS.get(title)
                if role_id:
                    board_role_obj = interaction.guild.get_role(role_id)
                    if board_role_obj:
                        roles_to_add.append(board_role_obj)
                        roles_applied_names.append(board_role_obj.name)
            
            #FINALLY adds all the roles
            try:
                await member.add_roles(*roles_to_add, reason="Automatic Verification")
                await member.edit(nick=user_name)
            except discord.Forbidden:
                await interaction.followup.send("❌ I couldn't assign roles or change your name. Please check my role hierarchy.", ephemeral=True)
                return
            
            log_channel = self.bot.get_channel(self.bot.LOG_CHANNEL_ID)
            if log_channel:
                embed = discord.Embed(title="✅ Auto-Verification Successful", color=discord.Color.green())
                embed.add_field(name="User", value=member.mention, inline=False)
                embed.add_field(name="Name", value=user_name, inline=True)
                embed.add_field(name="Roles Applied", value=", ".join(roles_applied_names) or "None", inline=False)
                embed.set_footer(text=f"User ID: {member.id}")
                await log_channel.send(embed=embed)
            
            await interaction.followup.send("🎉 **You have been automatically verified!** Welcome.", ephemeral=True)
            try: 
                await member.send("You have been automatically verified in the CNH KIWIN'S Discord Server.")
            except discord.Forbidden:
                pass

        else:
            # manual from here on
            log_channel = self.bot.get_channel(self.bot.LOG_CHANNEL_ID)
            tech_committee_id = self.bot.TECHNOLOGY_COMMITTEE_ID

            if log_channel is None:
                await interaction.followup.send("❌ Error: Log channel not found. Please contact an admin.", ephemeral=True)
                return
            
            view = ApprovalView()
            embed = discord.Embed(title="⚠️ Manual Verification Required", color=discord.Color.orange())
            embed.description = "This user was not found in the Dues-Paid Members list."
            embed.add_field(name="User", value=member.mention, inline=False)
            embed.add_field(name="Name", value=user_name, inline=False)
            embed.add_field(name="Division", value=division_name, inline=False)
            embed.set_footer(text=f"User ID: {member.id}")

            await log_channel.send(
                content=f"<@&{tech_committee_id}>, a new manual verification request has been submitted.",
                embed=embed,
                view=view
            )
            await interaction.followup.send("✅ Your name was not found for auto-verification. Your request has been sent for manual review.", ephemeral=True)

# main verify button handler
class VerifyView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="CLICK HERE TO VERIFY", style=discord.ButtonStyle.primary, custom_id="persistent_verify_button")
    async def verify_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(VerifyModal(self.bot))

# cog to start
class VerificationCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="sendverify", description="Sends the verification message.")
    @app_commands.checks.has_permissions(administrator=True)
    async def sendverify(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="Verification Required",
            description="Click the button below to verify yourself. If the button does not work, please contact the District Technology Chair. **EVERYTHING IS CASE-SENSITIVE.**\n\nYou **MUST** be a **DUES-PAID MEMBER** of the 2024-2025, or 2025-2026 term. If you are not, you will be unable to be verified and your access to the server will be limited.\n\nIf you serve on your **executive** board at your home club, your roles will be automatically assigned. If not assigned, please fill out the missing roles form in <#1373542887467520011>, stating your name, club, and what roles you are missing. \n\n**Example Verification:**\nFull Name: **Evan Truong**\nKIWIN'S Division: **Jet**\n\nIf the bot is not working, the bot is down (it is a **self-hosted** bot by Evan, only running when his computer is running).",
            color=discord.Color.green()
        )
        embed.set_footer(text="Bot made by '25-'26 District Technology Chair, Evan Truong", icon_url=interaction.client.user.avatar.url)
        await interaction.channel.send(embed=embed, view=VerifyView(self.bot))
        await interaction.response.send_message("✅ Verification panel sent.", ephemeral=True)

    @commands.Cog.listener()
    async def on_ready(self):
        self.bot.add_view(VerifyView(self.bot))
        self.bot.add_view(ApprovalView())

async def setup(bot):
    await bot.add_cog(VerificationCog(bot))
    print(f"✅ 'verifyv2.py' Loaded")