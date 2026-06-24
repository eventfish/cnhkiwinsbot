import discord
from discord import app_commands
from discord.ext import commands
import os
import io

TICKET_CATEGORY_NAME = "Tickets"
TICKET_LOG_CHANNEL_ID = 1393095554665545848

async def get_ticket_creator_id(channel: discord.TextChannel) -> int | None:
    """Parses the creator's ID from the first message in a ticket channel."""
    try:
        first_message = [msg async for msg in channel.history(limit=1, oldest_first=True)][0]
        first_line = first_message.embeds[0].description.split('\n')[0]
        creator_id_str = first_line.split('(')[1].split(')')[0]
        return int(creator_id_str)
    except (IndexError, ValueError, discord.errors.Forbidden):
        return None

class TicketModal(discord.ui.Modal, title="Open a Support Ticket"):
    reason = discord.ui.TextInput(
        label="What is the reason for this ticket?",
        style=discord.TextStyle.paragraph,
        placeholder="Please provide as much detail as possible.",
        required=True
    )

    def __init__(self, bot: commands.Bot, contact_role_id: str):
        super().__init__()
        self.bot = bot
        self.contact_role_id = contact_role_id 

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            user = interaction.user
            guild = interaction.guild

            category = discord.utils.get(guild.categories, name=TICKET_CATEGORY_NAME)
            if not category:
                category = await guild.create_category(name=TICKET_CATEGORY_NAME)

            overwrites = {
                guild.default_role: discord.PermissionOverwrite(view_channel=False),
                user: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
                guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
            }
            
            for role in guild.roles:
                if role.permissions.administrator:
                    overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)

            channel_name = f"ticket-{user.name}"
            ticket_channel = await guild.create_text_channel(
                name=channel_name,
                overwrites=overwrites,
                category=category,
                topic=f"Ticket for {user.name} | Opened by: {user.id}"
            )

            embed = discord.Embed(
                title="🎫 Ticket Opened",
                description=(
                    f"Created by: <@{user.id}> ({user.id})\n\n"
                    f"**Reason:**\n{self.reason.value}"
                ),
                color=discord.Color.blue()
            )
            embed.set_footer(text=f"Opened by {user.name}")
            embed.timestamp = discord.utils.utcnow()

            view = TicketOptions()
            
            # pings correct role from dropdown menu
            role_mention = f"<@&{self.contact_role_id}>"

            await ticket_channel.send(
                content=f"{user.mention} {role_mention}",
                embed=embed,
                view=view
            )
            await interaction.followup.send(f"✅ Your ticket has been created: {ticket_channel.mention}", ephemeral=True)

        except discord.errors.Forbidden:
            await interaction.followup.send("❌ I don't have the required permissions. Please check my 'Manage Channels' and 'Manage Roles' permissions.", ephemeral=True)
        except Exception as e:
            print(f"Error in TicketModal on_submit: {e}")
            await interaction.followup.send("❌ An unexpected error occurred.", ephemeral=True)

#dropdown
class ContactSelect(discord.ui.Select):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        options = [
            discord.SelectOption(
                label="LTGs",
                description="Contact/Mention ALL Lieutenant Governors.",
                value="1394046455827660800"
            ),
            discord.SelectOption(
                label="District Executive Board",
                description="Contact/Mention ALL members of the District Executive board.",
                value="1394832662778216548"
            ),
            discord.SelectOption(
                label="District Appointed Board",
                description="Contact/Mention ALL members of the District Appointed board.",
                value="1394832696198303896"
            )
        ]
        super().__init__(placeholder="Please choose who is most likely to help you...", options=options)

    async def callback(self, interaction: discord.Interaction):
        selected_role_id = self.values[0]
        await interaction.response.send_modal(TicketModal(bot=self.bot, contact_role_id=selected_role_id))

# dropdown menu
class ContactSelectView(discord.ui.View):
    def __init__(self, bot: commands.Bot):
        super().__init__(timeout=180) # 3min time limit
        self.add_item(ContactSelect(bot=bot))

class TicketOptions(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Close Ticket", style=discord.ButtonStyle.danger, custom_id="persistent_ticket_close")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        creator_id = await get_ticket_creator_id(interaction.channel)
        
        if creator_id is None:
            await interaction.response.send_message("Could not verify ticket creator. Only an administrator can close this.", ephemeral=True)
            if not interaction.user.guild_permissions.administrator:
                return
        elif interaction.user.id != creator_id and not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("You are not the creator of this ticket and do not have permission to close it.", ephemeral=True)
            return

        await interaction.response.send_message("Are you sure you want to close this ticket?", view=ConfirmClose(), ephemeral=True)

    @discord.ui.button(label="Add User", style=discord.ButtonStyle.secondary, custom_id="persistent_ticket_adduser")
    async def add_user(self, interaction: discord.Interaction, button: discord.ui.Button):
        creator_id = await get_ticket_creator_id(interaction.channel)
        if creator_id is not None and interaction.user.id != creator_id and not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("You do not have permission to add users to this ticket.", ephemeral=True)
            return
        
        await interaction.response.send_modal(AddUserModal(channel=interaction.channel))

class AddUserModal(discord.ui.Modal, title="Add User to Ticket"):
    user_id = discord.ui.TextInput(label="User ID to add", placeholder="Enter the User's ID e.g., 123456789012345678")

    def __init__(self, channel: discord.TextChannel):
        super().__init__()
        self.channel = channel

    async def on_submit(self, interaction: discord.Interaction):
        try:
            user_to_add = await interaction.guild.fetch_member(int(self.user_id.value))
            await self.channel.set_permissions(user_to_add, view_channel=True, send_messages=True, read_message_history=True)
            await self.channel.send(f"✅ {user_to_add.mention} has been added to the ticket by {interaction.user.mention}.")
            await interaction.response.send_message("User added successfully!", ephemeral=True)
        except (ValueError, discord.NotFound):
            await interaction.response.send_message("❌ Invalid User ID. Please make sure you have the correct ID.", ephemeral=True)
        except Exception as e:
            print(f"Error in AddUserModal on_submit: {e}")
            await interaction.response.send_message("❌ An error occurred while adding the user.", ephemeral=True)

class ConfirmClose(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=60)

    @discord.ui.button(label="Yes, Close It", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer() 
        channel = interaction.channel
        
        try:
            messages = [msg async for msg in channel.history(limit=None, oldest_first=True)]
            transcript_content = "\n".join(
                f"[{msg.created_at.strftime('%Y-%m-%d %H:%M:%S UTC')}] {msg.author.name}#{msg.author.discriminator}: {msg.content}"
                for msg in messages
            )
            transcript_file = discord.File(
                io.BytesIO(transcript_content.encode('utf-8')),
                filename=f"transcript-{channel.name}.txt"
            )

            log_channel = interaction.guild.get_channel(TICKET_LOG_CHANNEL_ID)
            if log_channel:
                creator_id = await get_ticket_creator_id(channel)
                creator_mention = f"<@{creator_id}>" if creator_id else "Unknown"

                embed = discord.Embed(
                    title="📕 Ticket Closed",
                    description=f"Ticket `{channel.name}` was closed.",
                    color=discord.Color.red()
                )
                embed.add_field(name="Closed By", value=interaction.user.mention, inline=True)
                embed.add_field(name="Opened By", value=creator_mention, inline=True)
                embed.set_footer(text=f"Channel ID: {channel.id}")
                embed.timestamp = discord.utils.utcnow()
                
                await log_channel.send(embed=embed, file=transcript_file)

            await channel.delete(reason=f"Ticket closed by {interaction.user.name}")

        except discord.errors.Forbidden:
             await interaction.followup.send("❌ I lack permissions to delete this channel or send logs.", ephemeral=True)
        except Exception as e:
            print(f"[Ticket Close Error] {e}")
            try:
                await interaction.followup.send("❌ An error occurred while closing the ticket.", ephemeral=True)
            except discord.errors.InteractionResponded:
                pass 

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(content="Ticket closure cancelled.", view=None)

#starts ticket process
class TicketButton(discord.ui.View):
    def __init__(self, bot: commands.Bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="Open a Ticket", style=discord.ButtonStyle.success, custom_id="persistent_open_ticket_button", emoji="🎫")
    async def create_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(
            "Please select the department you wish to contact.",
            view=ContactSelectView(bot=self.bot),
            ephemeral=True
        )

#main cog
class TicketSystem(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="ticketpanel", description="Sends the persistent ticket creation panel.")
    @app_commands.checks.has_permissions(administrator=True)
    async def ticketpanel(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="Support & Questions",
            description="Click the button below to open a ticket for questions or support.\n\nDistrict Board answer the best to the best of their ability as soon as possible.",
            color=discord.Color.dark_green()
        )
        embed.set_footer(text="Bot made by '25-'26 District Technology Chair, Evan Truong", icon_url=interaction.client.user.avatar.url)

        view = TicketButton(self.bot)
        await interaction.response.send_message(embed=embed, view=view)
    
    @ticketpanel.error
    async def ticketpanel_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, app_commands.MissingPermissions):
            await interaction.response.send_message("You must be an administrator to use this command.", ephemeral=True)
        else:
            raise error

#setup
async def setup(bot: commands.Bot):
    await bot.add_cog(TicketSystem(bot))
    bot.add_view(TicketButton(bot))
    bot.add_view(TicketOptions())
    print("✅ 'ticket_system.py' Loaded")
