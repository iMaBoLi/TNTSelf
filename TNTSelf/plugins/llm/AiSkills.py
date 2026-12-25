"""Build new AI features: a skill is a saved instruction run on any text or file."""
from TNTSelf import client
from TNTSelf.functions import llm
from TNTSelf.functions.aihub import show

__NAME__ = "AI Skills"
client.HELP.update({__NAME__: {
    "Help": "To Build Your Own AI Features And Run Them With Your API Keys.",
    "Commands": {
        "{CMD}Skill <Name> <Text>": {"Help": "To Run A Skill On A Text Or The Replied Message."},
        "{CMD}SkillAdd <Name> <Instruction>": {"Help": "To Create A New Skill."},
        "{CMD}SkillDel <Name>": {"Help": "To Delete Your Skill."},
        "{CMD}SkillList": {"Help": "To List All Skills."},
    },
}})


@client.Command(command=r"Skill\s+(\w+)(?:\s+([\s\S]+))?")
async def skill(event):
    await llm.run_skill(event, None, event.pattern_match.group(1), (event.pattern_match.group(2) or "").strip())


@client.Command(command=r"SkillAdd\s+(\w+)\s+([\s\S]+)")
async def skill_add(event):
    db, name = event.client.DB, event.pattern_match.group(1).lower()
    rows = db.get_key("AI_SKILLS") or {}
    db.set_key("AI_SKILLS", {**rows, name: event.pattern_match.group(2).strip()[:4000]})
    await show(event, f"The Skill Has Been Saved.\n\n֍ Run It: {client.CMD}Skill {name} <Text>")


@client.Command(command=r"SkillDel\s+(\w+)")
async def skill_delete(event):
    db, name = event.client.DB, event.pattern_match.group(1).lower()
    rows = db.get_key("AI_SKILLS") or {}
    if name not in rows:
        return await show(event, f"The Skill Was Not Found.\n\n֍ All Skills: {client.CMD}SkillList")
    rows = {key: value for key, value in rows.items() if key != name}
    db.set_key("AI_SKILLS", rows)
    await show(event, f"The Skill Has Been Removed.\n\n֍ Name: {name}")


@client.Command(command="SkillList")
async def skill_list(event):
    rows = [f"• {name}: {' '.join(text.split())[:80]}" for name, text in llm.skills(event.client.DB).items()]
    await show(event, "AI Skills\n\n" + "\n".join(rows) + f"\n\n֍ Run: {client.CMD}Skill <Name> <Text>")
