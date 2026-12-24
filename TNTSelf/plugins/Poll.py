"""Create Telegram polls and quizzes with one command."""
from pyrogram import enums, types

from TNTSelf import client

__NAME__ = "Poll"
__INFO__ = {
    "Help": "To Create Polls And Quizzes!",
    "Commands": {
        "{CMD}Poll <Question> | <Option> | <Option>": {"Help": "To Create Anonymous Poll", "Input": {"<Option>": "Answer ( 2-10 ), Split By | Or New Line"}},
        "{CMD}PublicPoll <Question> | <Option> | <Option>": {"Help": "To Create Poll With Visible Voters"},
        "{CMD}MultiPoll <Question> | <Option> | <Option>": {"Help": "To Create Poll With Multiple Answers"},
        "{CMD}Quiz <Number> <Question> | <Option> | <Option>": {"Help": "To Create Quiz", "Input": {"<Number>": "Number Of The Correct Option"}},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "format": "**{STR} Send A Question And** ( `2-10` ) **Options, Split By** `|` **Or New Line!**",
    "number": "**{STR} The Correct Option Number Must Be Between** ( `1-{}` )",
    "error": "**{STR} The Poll Is Not Sended!**\n**{STR} Error:** ( `{}` )",
}


def split(text):
    """(question, options) of "question | option | option" or one item per line."""
    parts = text.split("|") if "|" in text else text.split("\n")
    parts = [part.strip() for part in parts if part.strip()]
    if not 3 <= len(parts) <= 11 or len(parts[0]) > 300 or any(len(part) > 100 for part in parts[1:]):
        return None
    return parts[0], parts[1:]


async def send(event, text, **options):
    parsed = split(text)
    if not parsed:
        return await event.edit(client.getstrings(STRINGS)["format"])
    correct = options.get("correct_option_ids")
    if correct and not 0 <= correct[0] < len(parsed[1]):
        return await event.edit(client.getstrings(STRINGS)["number"].format(len(parsed[1])))
    try:
        await event.client.send_poll(event.chat_id, parsed[0], parsed[1],
                                     reply_parameters=reply_to(event), **options)
    except Exception as error:
        return await event.edit(client.getstrings(STRINGS)["error"].format(str(error)[:150]))
    await event.delete()


def reply_to(event):
    if not event.reply_to_message_id:
        return None
    return types.ReplyParameters(message_id=event.reply_to_message_id)


@client.Command(command=r"(Public|Multi)?Poll\s+([\s\S]+)", allowedits=False)
async def poll(event):
    kind = (event.pattern_match.group(1) or "").lower()
    options = {"is_anonymous": kind != "public"}
    if kind == "multi":
        options["allows_multiple_answers"] = True
    await send(event, event.pattern_match.group(2), **options)


@client.Command(command=r"Quiz\s+(\d+)\s+([\s\S]+)", allowedits=False)
async def quiz(event):
    await send(event, event.pattern_match.group(2), type=enums.PollType.QUIZ,
               correct_option_ids=[int(event.pattern_match.group(1)) - 1])
