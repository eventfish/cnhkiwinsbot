import discord
from discord.ext import commands
from discord import app_commands

# Constants
TECH_COMMITTEE_ROLE_ID = 1373554310809518081
LOG_CHANNEL_ID = 1385841865311653959

# role ids
ROLE_MAP = {
    "Verified": 1373513492992229447,
    "President": 1373523810724348054,
    "Vice President": 1373523781150179368,
    "Treasurer": 1373523722874654821,
    "Secretary": 1373523747981496391,
    "DLT": 1373524100827320411,
    "Board Member": 1373523935567675482
}

# options to apply for when missing
MISSING_ROLE_OPTIONS = [
    discord.SelectOption(label="Verified", value="Verified"),
    discord.SelectOption(label="Division Role (Manual Assignment)", value="division_manual"),
    discord.SelectOption(label="President", value="President"),
    discord.SelectOption(label="Vice President", value="Vice President"),
    discord.SelectOption(label="Treasurer", value="Treasurer"),
    discord.SelectOption(label="Secretary", value="Secretary"),
    discord.SelectOption(label="DLT", value="DLT"),
    discord.SelectOption(label="Board Member", value="Board Member"),
]

# easy req button
class MissingRolesRequestView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Request Missing Roles", style=discord.ButtonStyle.primary, custom_id="request_missing_roles_button")
    async def request_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(MissingRolesModal())

# sending the verify command
class MissingRolesModal(discord.ui.Modal, title="Missing Roles Form"):
    def __init__(self):
        super().__init__()
        self.name = discord.ui.TextInput(label="Full Name", placeholder="First Last", required=True)
        self.club = discord.ui.TextInput(label="KIWIN'S Club", placeholder="KIWIN'S Club of [Name]", required=True)
        self.division = discord.ui.TextInput(label="Division", placeholder="e.g. Jet Division", required=True)
        self.add_item(self.name)
        self.add_item(self.club)
        self.add_item(self.division)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.send_message(
            "✅ Info received! Now select which roles you're missing:",
            view=MissingRolesSelectView(self.name.value, self.club.value, self.division.value, interaction.user),
            ephemeral=True
        )

class MissingRolesSelect(discord.ui.Select):
    def __init__(self, name: str, club: str, division: str, member: discord.Member):
        super().__init__(placeholder="Select all missing roles...", min_values=1, max_values=len(MISSING_ROLE_OPTIONS), options=MISSING_ROLE_OPTIONS)
        self.name = name
        self.club = club
        self.division = division
        self.member = member

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        embed = discord.Embed(title="🛠️ Missing Role Request", color=discord.Color.orange())
        embed.add_field(name="User", value=self.member.mention, inline=False)
        embed.add_field(name="Name", value=self.name, inline=True)
        embed.add_field(name="Club", value=self.club, inline=True)
        embed.add_field(name="Division", value=self.division, inline=True)
        
        # shows missing roles
        selected_labels = [option.label for option in MISSING_ROLE_OPTIONS if option.value in self.values]
        embed.add_field(name="Missing Roles", value=", ".join(selected_labels), inline=False)
        embed.set_footer(text=f"User ID: {self.member.id}")

        log_channel = interaction.guild.get_channel(LOG_CHANNEL_ID)
        if not log_channel:
            await interaction.followup.send("❌ Error: Log channel not found.", ephemeral=True)
            return

        approval_view = ApprovalView(target_id=self.member.id, name=self.name, division=self.division, role_keys=self.values)
        await log_channel.send(content=f"<@&{TECH_COMMITTEE_ROLE_ID}>", embed=embed, view=approval_view)
        await interaction.edit_original_response(content="🎉 Your missing roles request was submitted!", view=None)

class MissingRolesSelectView(discord.ui.View):
    def __init__(self, name, club, division, member):
        super().__init__(timeout=300)
        self.add_item(MissingRolesSelect(name, club, division, member))

class RejectReasonModal(discord.ui.Modal, title="Reject Missing Roles"):
    reason = discord.ui.TextInput(label="Reason", style=discord.TextStyle.paragraph, required=True)
    def __init__(self, target: discord.Member, original_message: discord.Message):
        super().__init__()
        self.target = target
        self.original_message = original_message

    async def on_submit(self, interaction: discord.Interaction):
        if self.target:
            try:
                await self.target.send(f"❌ Your missing roles request was rejected.\n**Reason:** {self.reason.value}")
            except discord.Forbidden:
                print(f"Could not DM user {self.target.id} about rejection.")
        embed = self.original_message.embeds[0]
        embed.color = discord.Color.red()
        embed.title = "❌ Request Rejected"
        for i, field in enumerate(embed.fields):
            if field.name == "Missing Roles":
                embed.set_field_at(i, name="Missing Roles", value=field.value + f"\n\n**Rejected by:** {interaction.user.mention}", inline=False)
                break
        await self.original_message.edit(embed=embed, view=None)
        await interaction.response.send_message(f"Rejected request for {self.target.mention if self.target else 'an unknown user'}.", ephemeral=True)

class ApprovalView(discord.ui.View):
    def __init__(self, target_id: int, name: str, division: str, role_keys: list[str]):
        super().__init__(timeout=None)
        self.target_id = target_id
        self.name = name
        self.division = division
        self.role_keys = role_keys

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        tech_role = discord.utils.get(interaction.guild.roles, id=TECH_COMMITTEE_ROLE_ID)
        if tech_role and tech_role in interaction.user.roles:
            return True
        await interaction.response.send_message("❌ You don't have permission to do this.", ephemeral=True)
        return False

    @discord.ui.button(label="✅ Approve", style=discord.ButtonStyle.success, custom_id="approve_missing_roles")
    async def approve(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        guild = interaction.guild
        target = guild.get_member(self.target_id)
        if not target:
            await interaction.followup.send("❌ User not found in the server.", ephemeral=True)
            return

        # role finding and logic
        roles_to_add = []
        roles_assigned_names = []
        for role_key in self.role_keys:
            # if division is needed manually assign 
            if role_key == "division_manual":
                roles_assigned_names.append("Division (Manual Assignment)")
                continue

            # look for role id then use role map
            role_id = ROLE_MAP.get(role_key)
            if role_id:
                role = guild.get_role(role_id)
                if role:
                    roles_to_add.append(role)
                    roles_assigned_names.append(f"`{role.name}`") 
                else:
                    print(f"ERROR: Role ID {role_id} for key '{role_key}' could not be found in the server.")
            else:
                 print(f"ERROR: Role key '{role_key}' was not found in the ROLE_MAP.")

        try:
            if roles_to_add: # adds roles when list is NOT empty 
                await target.add_roles(*roles_to_add, reason=f"Approved by {interaction.user}")
            await target.edit(nick=self.name)
        except discord.Forbidden:
            await interaction.followup.send("❌ **Permission Error!** I can't assign these roles or change the nickname. Please check my role hierarchy.", ephemeral=True)
            return
        except Exception as e:
            print(f"[Approval Error] An unexpected error occurred: {e}")
            await interaction.followup.send(f"An unexpected error occurred. Check console logs. Error: {e}", ephemeral=True)
            return
        
        try:
            await target.send("🎉 Your missing roles request has been approved and roles have been applied!")
        except discord.Forbidden:
            pass

        await interaction.followup.send(f"✅ {target.mention} has been approved. Assigned roles: {', '.join(roles_assigned_names) or 'None'}.", ephemeral=True)
        
        original_embed = interaction.message.embeds[0]
        original_embed.color = discord.Color.green()
        original_embed.title = "✅ Request Approved"
        for i, field in enumerate(original_embed.fields):
            if field.name == "Missing Roles":
                original_embed.set_field_at(i, name="Missing Roles", value=field.value + f"\n\n**Approved by:** {interaction.user.mention}", inline=False)
                break
        
        await interaction.message.edit(embed=original_embed, view=None)

    @discord.ui.button(label="❌ Reject", style=discord.ButtonStyle.danger, custom_id="reject_missing_roles")
    async def reject(self, interaction: discord.Interaction, button: discord.ui.Button):
        target = interaction.guild.get_member(self.target_id)
        await interaction.response.send_modal(RejectReasonModal(target, interaction.message))

class MissingRolesCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.bot.add_view(ApprovalView(target_id=0, name="", division="", role_keys=[]))
        self.bot.add_view(MissingRolesRequestView())

    @app_commands.command(name="sendrolesform", description="Sends the panel for members to request missing roles.")
    @app_commands.checks.has_permissions(administrator=True)
    async def send_roles_form(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="Missing Role Request Form",
            description="If you are missing important server roles such as your division, board position, click the button below to submit a request form. \n\n**The bot WILL change your name nickname, ensure you are entering the correct information.** \n\nIf you have issues regarding your roles or any at all, please contact a member of the Technology Committee or contact Technology Chair Evan Truong.",
            color=discord.Color.purple()
        )
        embed.set_footer(text="Bot made by '25-'26 District Technology Chair, Evan Truong", icon_url=interaction.client.user.avatar.url)
        await interaction.channel.send(embed=embed, view=MissingRolesRequestView())
        await interaction.response.send_message("✅ The role request panel has been sent successfully.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(MissingRolesCog(bot))
    print("✅ 'missing_roles.py' Loaded")