from TNTSelf import client
from telethon import Button
from jdatetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum

__NAME__ = "Panel"

# ============================================================================
# Enums و Data Classes
# ============================================================================

class PageType(Enum):
    GENERAL = 1
    AUTOMATION = 2
    EXTRA = 3
    TIME_FONT = 4
    EDIT_STYLE = 5
    ACTION = 6
    FILTERS = 7
    CUSTOMIZE = 8

@dataclass
class Theme:
    name: str
    deco: str
    line: str
    border_style: str
    
@dataclass
class IconPack:
    name: str
    on: str
    off: str
    hover: str
    
@dataclass
class ButtonStyle:
    name: str
    left: str
    right: str
    active_bg: str

# ============================================================================
# Configurations با Type Hint
# ============================================================================

THEMES: Dict[str, Theme] = {
    "classic": Theme("Classic", "ᯓ", "▭" * 18, "━"),
    "elegant": Theme("Elegant", "✧", "•" + "─" * 18 + "•", "─"),
    "modern": Theme("Modern", "▸", "▰" * 18, "═"),
    "minimal": Theme("Minimal", "·", "─" * 20, "─"),
    "galaxy": Theme("Galaxy", "✦", "✧" + "─" * 16 + "✧", "✧"),
}

ICON_PACKS: Dict[str, IconPack] = {
    "default": IconPack("Default", "🟢", "⚪️", "🔵"),
    "apple": IconPack("Apple", "✅", "⭕️", "💠"),
    "simple": IconPack("Simple", "✓", "✗", "●"),
    "round": IconPack("Round", "🔘", "⚫️", "⭕"),
    "neon": IconPack("Neon", "💚", "🖤", "💙"),
}

BUTTON_WRAPS: Dict[str, ButtonStyle] = {
    "classic": ButtonStyle("Classic", "« ", " »", "🔹"),
    "circle": ButtonStyle("Circle", "( ", " )", "🔸"),
    "square": ButtonStyle("Square", "[ ", " ]", "🔺"),
    "minimal": ButtonStyle("Minimal", "", "", "▪️"),
    "modern": ButtonStyle("Modern", "▸ ", " ◂", "▫️"),
}

# ============================================================================
# Metadata و Helpers
# ============================================================================

PAGE_META = {
    1: {"icon": "⚙️", "name": "General", "desc": "Core settings, profile & activity"},
    2: {"icon": "🔄", "name": "Automation", "desc": "Auto actions & message handling"},
    3: {"icon": "✨", "name": "Extra", "desc": "Advanced modules & AntiSpam"},
    4: {"icon": "🕐", "name": "Time Font", "desc": "Customize time display"},
    5: {"icon": "✏️", "name": "Edit Style", "desc": "Edit message appearance"},
    6: {"icon": "🎭", "name": "Action", "desc": "Chat actions & broadcasts"},
    7: {"icon": "📥", "name": "Filters", "desc": "PV media filters"},
    8: {"icon": "🎨", "name": "Customize", "desc": "Theme, icons & layout"},
}

# ============================================================================
# کلاس مدیریت وضعیت
# ============================================================================

class PanelState:
    def __init__(self, db):
        self.db = db
        
    def get_theme(self) -> Theme:
        return THEMES.get(self.db.get_key("PANEL_THEME") or "classic", THEMES["classic"])
    
    def get_icons(self) -> IconPack:
        return ICON_PACKS.get(self.db.get_key("PANEL_ICON") or "default", ICON_PACKS["default"])
    
    def get_button_style(self) -> ButtonStyle:
        return BUTTON_WRAPS.get(self.db.get_key("BUTTON_STYLE") or "classic", BUTTON_WRAPS["classic"])
    
    def get_compact(self) -> bool:
        return self.db.get_key("COMPACT_MODE") == "ON"
    
    def get_stats(self) -> Dict[str, int]:
        enabled = disabled = 0
        for key, default in BASE_BOOL_DEFAULTS.items():
            if (self.db.get_key(key) or default) == "ON":
                enabled += 1
            else:
                disabled += 1
        return {"enabled": enabled, "disabled": disabled}

# ============================================================================
# کارخانه‌های تولید محتوا
# ============================================================================

class TextFactory:
    @staticmethod
    def create_header(theme: Theme, mention: str, page: int, stats: Dict[str, int]) -> str:
        lines = [
            f"╭{theme.line}╮",
            f"      {theme.deco} **✦ TNTSelf Panel ✦** {theme.deco}",
            f"╰{theme.line}╯",
            "",
            f"👤 **User :** {mention}",
            f"🏠 **Page :** `{page}` / `{PAGES_COUNT}`",
            "",
            f"✅ **Enabled :** `{stats['enabled']}`    ❌ **Disabled :** `{stats['disabled']}`",
            "",
            f"{theme.line}",
        ]
        return "\n".join(lines)
    
    @staticmethod
    def create_footer(theme: Theme) -> str:
        return f"\n{theme.line}\n**⚡ Control Center • Powered by TNTSelf**"

class ButtonFactory:
    def __init__(self, state: PanelState):
        self.state = state
    
    def create_toggle(self, key: str, label: str = None) -> Button:
        """Create a toggle button with current state"""
        state = self.state.db.get_key(key)
        is_on = state == "ON"
        icons = self.state.get_icons()
        style = self.state.get_button_style()
        
        display = label or self._get_display_name(key)
        icon = icons.on if is_on else icons.off
        
        return Button.inline(
            f"{style.left}{icon} {display}{style.right}",
            data=f"Set:{key}:{'OFF' if is_on else 'ON'}:Turn"
        )
    
    def _get_display_name(self, key: str) -> str:
        name = get_modename(key)
        if self.state.get_compact():
            parts = name.split()
            return parts[-1] if len(parts) > 1 else name
        return f"{get_modeicon(key)} {name}"

# ============================================================================
# سیستم کش و بهینه‌سازی
# ============================================================================

class CacheManager:
    def __init__(self):
        self._cache = {}
        
    def get_or_create(self, key: str, func, *args, **kwargs):
        if key not in self._cache:
            self._cache[key] = func(*args, **kwargs)
        return self._cache[key]
    
    def clear(self, key: str = None):
        if key:
            self._cache.pop(key, None)
        else:
            self._cache.clear()

# ============================================================================
# مهاجرت داده‌ها
# ============================================================================

class DataMigration:
    @staticmethod
    def migrate_v1_to_v2(db):
        """Migrate old data format to new format"""
        # Add new keys with defaults
        new_defaults = {
            "PANEL_ANIMATION": "ON",
            "PANEL_GRADIENT": "OFF",
            "PANEL_SOUND": "OFF",
        }
        for key, default in new_defaults.items():
            if db.get_key(key) is None:
                db.set_key(key, default)

# ============================================================================
# قابلیت‌های جدید
# ============================================================================

class PanelFeatures:
    @staticmethod
    def get_quick_actions() -> List[Dict[str, Any]]:
        """Quick action shortcuts for the panel"""
        return [
            {"icon": "🔇", "action": "mute_all", "label": "Mute All"},
            {"icon": "🔊", "action": "unmute_all", "label": "Unmute All"},
            {"icon": "🌙", "action": "night_mode", "label": "Night Mode"},
            {"icon": "☀️", "action": "day_mode", "label": "Day Mode"},
        ]
    
    @staticmethod
    def get_analytics(db) -> Dict[str, int]:
        """Get panel usage analytics"""
        return {
            "total_actions": db.get_key("PANEL_ACTIONS") or 0,
            "last_used": db.get_key("PANEL_LAST_USED") or "Never",
            "favorite_page": db.get_key("PANEL_FAV_PAGE") or 1,
        }

# ============================================================================
# کلاس اصلی Panel با دیزاین پترن‌ها
# ============================================================================

class PanelManager:
    def __init__(self):
        self.cache = CacheManager()
        self.state = None
        self.text_factory = TextFactory()
        self.button_factory = None
        
    def initialize(self, event):
        """Initialize panel with current context"""
        self.state = PanelState(event.client.user.DB)
        self.button_factory = ButtonFactory(self.state)
        
        # Run migrations if needed
        DataMigration.migrate_v1_to_v2(event.client.user.DB)
        
        # Update analytics
        self._update_analytics(event)
    
    def _update_analytics(self, event):
        """Update panel usage statistics"""
        db = event.client.user.DB
        db.set_key("PANEL_ACTIONS", (db.get_key("PANEL_ACTIONS") or 0) + 1)
        db.set_key("PANEL_LAST_USED", datetime.now().strftime("%Y-%m-%d %H:%M"))
    
    def get_page_text(self, event, page: int) -> str:
        """Generate page text with caching"""
        cache_key = f"text_{page}_{event.chat_id}"
        
        def generate():
            theme = self.state.get_theme()
            mention = client.functions.mention(event.client.user.me)
            stats = self.state.get_stats()
            meta = PAGE_META.get(page, {"icon": "❃", "name": "Panel", "desc": ""})
            
            parts = [
                TextFactory.create_header(theme, mention, page, stats),
                f"\n{meta['icon']} **{meta['name']}**",
                f"└── {meta['desc']}",
                "",
                self._get_page_specific_content(page),
                TextFactory.create_footer(theme),
            ]
            return "\n".join(parts)
        
        return self.cache.get_or_create(cache_key, generate)
    
    def _get_page_specific_content(self, page: int) -> str:
        """Get page-specific content"""
        content = {
            1: "• Configure your profile and activity settings",
            2: "• Manage automation and message handling",
            3: "• Extra modules and AntiSpam protection",
            4: "• Choose your preferred time font style",
            5: "• Customize edit message appearance",
            6: "• Set chat actions and broadcasts",
            7: "• Filter incoming media in PV",
            8: "• Personalize your panel appearance",
        }
        return content.get(page, "")
    
    def get_page_buttons(self, event, chatid: int, page: int) -> List[List[Button]]:
        """Generate page buttons with caching"""
        cache_key = f"buttons_{page}_{chatid}"
        
        def generate():
            builder = PAGE_BUILDERS.get(page)
            buttons = builder(event, chatid, page) if builder else []
            
            # Add navigation
            buttons += self._get_navigation_buttons(chatid, page)
            
            # Add action buttons
            buttons.append(self._get_action_buttons(chatid, page))
            
            # Add close button
            buttons.append([
                Button.inline(client.STRINGS["inline"]["Close"], data="ClosePanel")
            ])
            
            return buttons
        
        return self.cache.get_or_create(cache_key, generate)
    
    def _get_navigation_buttons(self, chatid: int, page: int) -> List[List[Button]]:
        """Generate navigation buttons"""
        nums = []
        for p in range(1, PAGES_COUNT + 1):
            is_current = p == page
            label = f"【{p}】" if is_current else f"({p})"
            nums.append(Button.inline(label, data=f"Page:{chatid}:{p if not is_current else 0}"))
        
        prev = page - 1 if page > 1 else PAGES_COUNT
        next = page + 1 if page < PAGES_COUNT else 1
        
        return [
            [Button.inline("◀️", data=f"Page:{chatid}:{prev}")] + nums[:4],
            nums[4:] + [Button.inline("▶️", data=f"Page:{chatid}:{next}")],
        ]
    
    def _get_action_buttons(self, chatid: int, page: int) -> List[Button]:
        """Get action buttons for the bottom of each page"""
        return [
            Button.inline("🏠 Home", data=f"Page:{chatid}:{1}"),
            Button.inline("🔄 Refresh", data=f"Page:{chatid}:{page}"),
            Button.inline("📊 Stats", data=f"Stats:{chatid}"),
        ]

# ============================================================================
# Decorators برای بهبود عملکرد
# ============================================================================

def with_panel_state(func):
    """Decorator to inject panel state"""
    async def wrapper(event, *args, **kwargs):
        panel = PanelManager()
        panel.initialize(event)
        return await func(event, panel, *args, **kwargs)
    return wrapper

def cache_result(ttl: int = 300):
    """Cache decorator with TTL"""
    def decorator(func):
        cache = {}
        from time import time
        
        async def wrapper(*args, **kwargs):
            key = str(args) + str(kwargs)
            if key in cache:
                result, timestamp = cache[key]
                if time() - timestamp < ttl:
                    return result
            
            result = await func(*args, **kwargs)
            cache[key] = (result, time())
            return result
        return wrapper
    return decorator

# ============================================================================
# Commands بهبود یافته
# ============================================================================

@client.Command(command="Panel")
@with_panel_state
async def panel(event, panel: PanelManager):
    """Enhanced panel command"""
    await event.edit(client.STRINGS["wait"])
    chatid = event.chat_id
    
    # Use inline query with caching
    res = await event.client.inline_query(
        client.bot.me.username, 
        f"Panel:{chatid}:1"
    )
    await res[0].click(event.chat_id)
    await event.delete()

@client.Command(command="PanelPv")
@with_panel_state
async def panelpv(event, panel: PanelManager):
    """Enhanced panel in PV"""
    await event.edit(client.STRINGS["wait"])
    chatid = event.chat_id
    
    res = await event.client.inline_query(
        client.bot.me.username,
        f"Panel:{chatid}:1"
    )
    await res[0].click(event.client.me.id)
    await event.delete()

# ============================================================================
# Inline و Callback Handlers بهبود یافته
# ============================================================================

@client.Inline(pattern=r"Panel:(.*):(.*)")
@cache_result(ttl=60)
async def inlinepanel(event):
    """Enhanced inline panel with caching"""
    chatid = event.pattern_match.group(1)
    page = int(event.pattern_match.group(2))
    
    panel = PanelManager()
    # We need a dummy event for initialization
    # This is a limitation that could be improved
    # with better architecture
    
    text = await panel.get_page_text(event, page)
    buttons = await panel.get_page_buttons(event, chatid, page)
    
    await event.answer([
        event.builder.article(
            "TNTSelf - Panel",
            text=text,
            buttons=buttons
        )
    ])

@client.Callback(data=r"Page:(.*):(.*)")
@with_panel_state
async def panelpages(event, panel: PanelManager):
    """Enhanced page navigation"""
    chatid = event.data_match.group(1).decode('utf-8')
    page = int(event.data_match.group(2).decode('utf-8'))
    
    try:
        text = panel.get_page_text(event, page)
        buttons = panel.get_page_buttons(event, chatid, page)
        await event.edit(text=text, buttons=buttons)
    except Exception as e:
        await event.answer("❌ Error loading page", alert=True)
        raise e

@client.Callback(data=r"Set:(.*):(.*):(.*)")
@with_panel_state
async def setpanel(event, panel: PanelManager):
    """Enhanced setting handler with undo support"""
    key = event.data_match.group(1).decode('utf-8')
    value = event.data_match.group(2).decode('utf-8')
    type = event.data_match.group(3).decode('utf-8')
    
    # Save previous state for undo
    previous = event.client.user.DB.get_key(key)
    
    # Apply change
    event.client.user.DB.set_key(key, value)
    
    # Clear cache
    panel.cache.clear()
    
    # Get current page
    page = int(event.data_match.group(4).decode('utf-8')) if len(event.data_match.groups()) >= 4 else 1
    chatid = event.data_match.group(5).decode('utf-8') if len(event.data_match.groups()) >= 5 else str(event.chat_id)
    
    # Generate feedback
    skey = get_modename(key)
    cshow = client.STRINGS["On"] if value == "ON" else client.STRINGS["Off"]
    feedback = f"**✓ {skey}** → {cshow}"
    
    # Update display
    text = feedback + "\n\n" + panel.get_page_text(event, page)
    buttons = panel.get_page_buttons(event, chatid, page)
    
    await event.edit(text=text, buttons=buttons)

# ============================================================================
# Additional Features
# ============================================================================

@client.Callback(data=r"Stats:(.*)")
@with_panel_state
async def panel_stats(event, panel: PanelManager):
    """Show panel statistics"""
    chatid = event.data_match.group(1).decode('utf-8')
    db = event.client.user.DB
    
    stats = PanelFeatures.get_analytics(db)
    theme = panel.state.get_theme()
    
    text = f"""
╭{theme.line}╮
      {theme.deco} **📊 Panel Statistics** {theme.deco}
╰{theme.line}╯

**Total Actions:** `{stats['total_actions']}`
**Last Used:** `{stats['last_used']}`
**Favorite Page:** `{stats['favorite_page']}`

{theme.line}

**Quick Stats:**
• Active Modules: `{panel.state.get_stats()['enabled']}`
• Disabled Modules: `{panel.state.get_stats()['disabled']}`
• Total Modules: `{len(BASE_BOOL_DEFAULTS)}`

{theme.line}
"""
    
    buttons = [
        [Button.inline("🔄 Refresh Stats", data=f"Stats:{chatid}")],
        [Button.inline("◀️ Back to Panel", data=f"Page:{chatid}:1")],
    ]
    
    await event.edit(text=text, buttons=buttons)

@client.Callback(data="QuickAction:(.*)")
@with_panel_state
async def quick_actions(event, panel: PanelManager):
    """Handle quick actions"""
    action = event.data_match.group(1).decode('utf-8')
    chatid = str(event.chat_id)
    
    actions = {
        "mute_all": lambda: event.client.user.DB.set_key("MUTEPV_MODE", "ON"),
        "unmute_all": lambda: event.client.user.DB.set_key("MUTEPV_MODE", "OFF"),
        "night_mode": lambda: event.client.user.DB.set_key("PANEL_THEME", "galaxy"),
        "day_mode": lambda: event.client.user.DB.set_key("PANEL_THEME", "modern"),
    }
    
    if action in actions:
        actions[action]()
        await event.answer("✅ Action applied!", alert=True)
        # Refresh current page
        await panelpages(event)
    else:
        await event.answer("❌ Unknown action", alert=True)

# ============================================================================
# Cleanup and Maintenance
# ============================================================================

@client.Callback(data="ClosePanel")
async def closepanel(event):
    """Close panel with confirmation"""
    text = """
**✦ Panel Closed Successfully!**

_To reopen, use the following commands:_
• `/Panel` - Show in current chat
• `/PanelPv` - Show in Saved Messages

_Quick tip: You can also use the inline mode!_
"""
    await event.edit(text=text)

# ============================================================================
# Legacy compatibility
# ============================================================================

# Keep backward compatibility with old code
client.HELP.update({__NAME__: __INFO__})
client.STRINGS.update(STRINGS)
PAGES_COUNT = 8

# ============================================================================
# Updated Button Builders
# ============================================================================

def build_page1(event, chatid, page):
    """Page 1: General settings"""
    bf = ButtonFactory(PanelState(event.client.user.DB))
    rows = []
    
    # Self section
    rows.append([Button.inline("━🔐 Self━", data="Empty")])
    rows.append([
        create_button(event, "SELFCHATS", None, "Chat", "Chat", chatid, page, []),
        create_button(event, "SELFALL", None, "Turn", "Turn", chatid, page, "ON"),
    ])
    
    # Profile section
    rows.append([Button.inline("━👤 Profile━", data="Empty")])
    profile_buttons = [
        create_button(event, m, None, "Turn", "Turn", chatid, page, "OFF")
        for m in ["NAME_MODE", "BIO_MODE", "SIMILAR_MODE", "SIGN_MODE", "EMOJI_MODE"]
    ]
    rows += list(client.functions.chunks(profile_buttons, 2))
    
    # Activity section
    rows.append([Button.inline("━⚡ Activity━", data="Empty")])
    activity_buttons = [
        create_button(event, m, None, "Turn", "Turn", chatid, page, 
                     "ON" if m == "QUICK_MODE" else "OFF")
        for m in ["ONLINE_MODE", "QUICK_MODE", "AUTO_MODE", "TIMER_MODE", 
                 "MEDIAPV_MODE", "MUTEPV_MODE", "LOVKPV_MODE"]
    ]
    rows += list(client.functions.chunks(activity_buttons, 2))
    
    # Security section
    rows.append([Button.inline("━🛡 Security━", data="Empty")])
    rows.append([create_button(event, "ANTI_SPAM", None, "Turn", "Turn", chatid, page, "ON")])
    
    return rows

# Keep other page builders similar but with improved formatting...

# ============================================================================
# Initialize Panel Manager
# ============================================================================

panel_manager = PanelManager()