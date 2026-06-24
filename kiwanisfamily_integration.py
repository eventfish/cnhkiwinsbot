import discord
from discord import app_commands
from discord.ext import commands

#constants

REQUEST_CHANNEL_ID = 1475725995737874575  # k-fam approval (accept/reject)
LOG_CHANNEL_ID = 1374172329109749830      # approval/rejection logs

BRANCH_ROLE_MAP = { 
    "KIWIN'S Alumni": 1475716801944879258,
    "Key Club": 1475716635536003072,
    "Circle K": 1475727029436547114
}

#rejection

class KFamRejectModal(discord.ui.Modal, title="Reject K-Fam Verification"):

    def __init__(self, parent_view: "KFamApprovalView"):
        super().__init__()
        self.parent_view = parent_view

        self.reason = discord.ui.TextInput(
            label="Reason for rejection",
            style=discord.TextStyle.paragraph,
            required=True
        )

        self.add_item(self.reason)

    async def on_submit(self, interaction: discord.Interaction):
        embed = interaction.message.embeds[0]

        user_id = int(embed.footer.text.split(": ")[1])
        branch = next(field.value for field in embed.fields if field.name == "K-Fam Branch")

        member = interaction.guild.get_member(user_id)

        if member:
            try:
                await member.send(
                    f"❌ Your Kiwanis Family verification was rejected.\n\n"
                    f"**Branch:** {branch}\n"
                    f"**Reason:** {self.reason.value}"
                )
            except discord.Forbidden:
                pass

        # log rejection
        log_channel = interaction.client.get_channel(LOG_CHANNEL_ID)
        if log_channel:
            reject_embed = discord.Embed(
                title="❌ Kiwanis Family Verification Rejected",
                color=discord.Color.red()
            )
            reject_embed.add_field(name="User", value=f"<@{user_id}>", inline=False)
            reject_embed.add_field(name="Rejected By", value=interaction.user.mention, inline=False)
            reject_embed.add_field(name="Branch", value=branch, inline=False)
            reject_embed.add_field(name="Reason", value=self.reason.value, inline=False)
            reject_embed.set_footer(text=f"User ID: {user_id}")

            await log_channel.send(embed=reject_embed)

        # Ddisable
        for item in self.parent_view.children:
            item.disabled = True

        await interaction.message.edit(view=self.parent_view)
        await interaction.response.send_message("❌ Request rejected.", ephemeral=True)

#approval view

class KFamApprovalView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if any(role.id == self.bot.TECHNOLOGY_COMMITTEE_ID or role.id == self.bot.DISTRICT_BOARD_ID for role in interaction.user.roles):
            return True

        await interaction.response.send_message(
            "❌ Only Technology Committee Members or District Board Members may approve/reject this.",
            ephemeral=True
        )
        return False

    @discord.ui.button(label="✅ Approve", style=discord.ButtonStyle.success, custom_id="kfam_approve")
    async def approve(self, interaction: discord.Interaction, button: discord.ui.Button):

        if button.disabled:
            await interaction.response.send_message(
                "This request has already been handled.",
                ephemeral=True
            )
            return

        embed = interaction.message.embeds[0]
        guild = interaction.guild

        user_id = int(embed.footer.text.split(": ")[1])
        branch = next(field.value for field in embed.fields if field.name == "K-Fam Branch")
        full_name = next(field.value for field in embed.fields if field.name == "Full Name")

        member = guild.get_member(user_id)
        if not member:
            await interaction.response.send_message("User not found.", ephemeral=True)
            return

        roles_to_add = []

        branch_role_id = BRANCH_ROLE_MAP.get(branch)
        if branch_role_id:
            role = guild.get_role(branch_role_id)
            if role:
                roles_to_add.append(role)

        verified_role = guild.get_role(self.bot.VERIFIED_ROLE_ID)
        if verified_role:
            roles_to_add.append(verified_role)

        try:
            await member.add_roles(*roles_to_add, reason="Kiwanis Family Verification Approved")
            await member.edit(nick=full_name)
        except discord.Forbidden:
            await interaction.response.send_message(
                "❌ Cannot assign roles due to hierarchy.",
                ephemeral=True
            )
            return

        try:
            await member.send("🎉 Your Kiwanis Family verification has been approved!")
        except discord.Forbidden:
            pass

        # Log approval
        log_channel = self.bot.get_channel(LOG_CHANNEL_ID)
        if log_channel:
            approval_embed = discord.Embed(
                title="✅ Kiwanis Family Verification Approved",
                color=discord.Color.green()
            )
            approval_embed.add_field(name="User", value=member.mention, inline=False)
            approval_embed.add_field(name="Approved By", value=interaction.user.mention, inline=False)
            approval_embed.add_field(name="Branch", value=branch, inline=False)
            approval_embed.set_footer(text=f"User ID: {member.id}")

            await log_channel.send(embed=approval_embed)

        await interaction.response.send_message(
            f"✅ {member.mention} has been approved.",
            ephemeral=False
        )

        for item in self.children:
            item.disabled = True

        await interaction.message.edit(view=self)

    @discord.ui.button(label="❌ Reject", style=discord.ButtonStyle.danger, custom_id="kfam_reject")
    async def reject(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(KFamRejectModal(self))

#dropdown

class KFAMBranchSelect(discord.ui.Select):
    def __init__(self, bot):
        self.bot = bot

        options = [
            discord.SelectOption(label="Key Club"),
            discord.SelectOption(label="Circle K"),
            discord.SelectOption(label="KIWIN'S Alumni")
        ]

        super().__init__(
            placeholder="Select your Kiwanis Family branch...",
            options=options,
            min_values=1,
            max_values=1
        )

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.send_modal(
            KFAMVerifyModal(self.bot, self.values[0])
        )

class KFamStartView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=300)
        self.add_item(KFAMBranchSelect(bot))

#verification modal

class KFAMVerifyModal(discord.ui.Modal, title="Kiwanis Family Verification Form"):

    def __init__(self, bot, branch):
        super().__init__()
        self.bot = bot
        self.branch = branch

        self.full_name = discord.ui.TextInput(label="Full Name (First, Last)", required=True)
        self.division = discord.ui.TextInput(label="Division / Region", required=True)
        self.reason = discord.ui.TextInput(
            label="Reason for Joining",
            style=discord.TextStyle.paragraph,
            required=True
        )

        self.add_item(self.full_name)
        self.add_item(self.division)
        self.add_item(self.reason)

    async def on_submit(self, interaction: discord.Interaction):

        request_channel = self.bot.get_channel(1475725995737874575) #kfam-approvals
        log_channel = self.bot.get_channel(1374172329109749830) #approve-reject-logs

        if not request_channel or not log_channel:
            await interaction.response.send_message(
                "❌ Config error.",
                ephemeral=True
            )
            return

        embed = discord.Embed(
            title="📩 New Kiwanis Family Verification Request!",
            color=discord.Color.blue()
        )

        embed.add_field(name="User", value=interaction.user.mention, inline=False)
        embed.add_field(name="K-Fam Branch", value=self.branch, inline=False)
        embed.add_field(name="Full Name", value=self.full_name.value, inline=False)
        embed.add_field(name="Division / Region", value=self.division.value, inline=False)
        embed.add_field(name="Reason", value=self.reason.value, inline=False)
        embed.set_footer(text=f"User ID: {interaction.user.id}")

        await request_channel.send(
            content = f"<@&{self.bot.TECHNOLOGY_COMMITTEE_ID}> New Kiwanis Family Verification Request!",
            embed = embed,
            view=KFamApprovalView(self.bot)
        )

        await interaction.response.send_message(
            "✅ Your verification request has been submitted.",
            ephemeral=True
        )

class KFamPanelView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(
        label="CLICK HERE TO VERIFY",
        style=discord.ButtonStyle.primary,
        custom_id="kfam_start_verification"
    )
    async def start_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(
            "Please select your Kiwanis Family branch below:",
            view=KFamStartView(self.bot),
            ephemeral=True
        )

#cog

class KiwanisFamilyIntegration(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(
        name="kfamverification",
        description="Submit Kiwanis Family verification Request Panel"
        
    )
    @app_commands.checks.has_permissions(administrator=True)
    async def kfamverification(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title = "Kiwanis Family Verification",
            description=(
                "Click the button below if you would like to verify your Kiwanis Family identity. If the button does not work, "
                "please contact the District Technology Chair.\n\n You **MUST** provide a valid reason of the branch you are"
                "requesting. You may also submit evidence to the District Technology Chair to add validity to your reason.\n\n"
                "**Example KIWIN'S ALUMNI Verification:**\nFullName: **Evan Truong**\nDivision / Region : **Jet**\nReason: **Graduated Class of 2026, back as KIWIN'S Alumni**\n\n"
                "**Example KEY CLUB Verification:**\nFull Name: **Evan Truong**\nDivision / Region: **D04N** / **Region 3**\nReason: **I am a part of D04N Otters in Region 3**\n\n"
                "**Example CIRCLE K Verification:**\nFull Name: **Evan Truong**\nDivision / Region: **Golden Gate**\nReason: **I attend [...] in the Golden Gate Division**"
                "\n\nIf the bot is not working, the bot is down (it is a self-hosted bot by Evan, only running when his computer is running)."
            ),
            color=discord.Color.gold()
        )

        embed.set_footer(text="Bot made by '25-'26 District Technology Chair, Evan Truong", icon_url=interaction.client.user.avatar.url)

        await interaction.response.send_message(
            embed=embed,
            view=KFamPanelView(self.bot)
        )

    @commands.Cog.listener()
    async def on_ready(self):
        self.bot.add_view(KFamApprovalView(self.bot))
        self.bot.add_view(KFamPanelView(self.bot))
        print("✅ Kiwanis Family Integration Loaded")

async def setup(bot):
    await bot.add_cog(KiwanisFamilyIntegration(bot))