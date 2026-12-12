import ast
import math
import operator
from telethon import Button
from TNTSelf import client
from TNTSelf.functions.i18n import get_language

__NAME__ = "Calculator"
__INFO__ = {"Help": "Interactive calculator with safe expression evaluation.", "Help_fa": "ماشین‌حساب تعاملی با محاسبه امن عبارت‌ها.", "Commands": {"{CMD}Calc": {"Help": "Open the interactive calculator.", "Help_fa": "بازکردن ماشین‌حساب تعاملی."}}}
client.HELP.update({__NAME__: __INFO__})
NUMS = ["𝟭", "𝟮", "𝟯", "𝟰", "𝟱", "𝟲", "𝟳", "𝟴", "𝟵", "𝟬"]
OPERS = ["➕", "➖", "✖️", "➗"]
BUTTONS = {"𝟭":"1","𝟮":"2","𝟯":"3","𝟰":"4","𝟱":"5","𝟲":"6","𝟳":"7","𝟴":"8","𝟵":"9","𝟬":"0","➕":"+","➖":"-","✖️":"*","➗":"/","π":str(math.pi)}

def _fa(event):
    return get_language("self", account_db=event.client.DB, global_db=client.DB) == "fa"

def _buttons(event=None):
    fa = _fa(event) if event is not None else False
    rows = [[Button.inline("🧹", data="ClearCalc"), Button.inline("⌫", data="DelCalc")]]
    rows += [[Button.inline(op, data=f"AddCalc:{op}") for op in OPERS]]
    rows += [[Button.inline(v, data=f"AddCalc:{v}") for v in ["π", "(", ")"]]]
    rows += [[Button.inline(v, data=f"AddCalc:{v}") for v in NUMS[i:i+3]] for i in range(0, len(NUMS), 3)]
    rows += [[Button.inline("🟰 محاسبه" if fa else "🟰 Calculate", data="CalcRes")]]
    return rows

def _evaluate(expression):
    tree = ast.parse(expression, mode="eval")
    if sum(1 for _ in ast.walk(tree)) > 80:
        raise ValueError("Expression is too complex")
    ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow, ast.UAdd: operator.pos, ast.USub: operator.neg}
    def visit(node):
        if isinstance(node, ast.Expression): return visit(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float): return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in ops:
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 8: raise ValueError("Exponent too large")
            result = ops[type(node.op)](left, right)
            if not math.isfinite(result) or abs(result) > 10**100: raise ValueError("Result out of range")
            return result
        if isinstance(node, ast.UnaryOp) and type(node.op) in ops: return ops[type(node.op)](visit(node.operand))
        raise ValueError("Unsupported expression")
    return visit(tree)

async def _show(event, value):
    event.client.user.DB.set_key("CALCULATOR", value or "Empty")
    title = ("🧮 **ماشین‌حساب TNT**" if _fa(event) else "🧮 **TNT Calculator**") if value == "Empty" else (("🧮 **ماشین‌حساب**\n\nعبارت: ") if _fa(event) else ("🧮 **Calculator**\n\nExpression: ")) + value
    await event.edit(title, buttons=_buttons(event))

@client.Command(command="Calc")
async def calculator(event):
    await event.edit(client.STRINGS["wait"])
    result = await event.client.inline_query(client.bot.me.username, "Calc")
    await result[0].click(event.chat_id)
    await event.delete()

@client.Inline(pattern="Calc")
async def inline_calculator(event):
    data = event.client.user.DB.get_key("CALCULATOR") or "Empty"
    fa = _fa(event)
    text = ("🧮 **ماشین‌حساب TNT**\n\nبا دکمه‌ها عبارت بساز." if fa else "🧮 **TNT SELF CALCULATOR**\n\nBuild an expression using the buttons.") if data == "Empty" else (("عبارت: " if fa else "Expression: ") + str(data))
    await event.answer([event.builder.article("ماشین‌حساب TNT" if fa else "TNT Self · Calculator", text=text, buttons=_buttons(event))])

@client.Callback(data=r"AddCalc:(.*)")
async def add_calculator(event):
    value = event.data_match.group(1).decode("utf-8")
    current = event.client.user.DB.get_key("CALCULATOR") or "Empty"
    if len(str(current)) > 100: return await event.answer("عبارت بیش از حد طولانی است." if _fa(event) else "Expression is too long.", alert=True)
    if current == "Empty" and value in OPERS + [")"]: return await event.answer("عبارت نامعتبر است." if _fa(event) else "Invalid expression.", alert=True)
    if current != "Empty" and current[-1] in OPERS and value in OPERS + [")"]: return await event.answer("عملگر نامعتبر است." if _fa(event) else "Invalid operator.", alert=True)
    if value == "(" and current != "Empty" and (current[-1].isdigit() or current[-1] == ")"): return await event.answer("ابتدا یک عملگر وارد کن." if _fa(event) else "Insert an operator first.", alert=True)
    if value == ")" and (current == "Empty" or current.count("(") <= current.count(")")): return await event.answer("پرانتزها جفت نیستند." if _fa(event) else "Unmatched bracket.", alert=True)
    await _show(event, ("" if current == "Empty" else str(current)) + value)

@client.Callback(data="DelCalc")
async def del_calculator(event):
    current = event.client.user.DB.get_key("CALCULATOR") or "Empty"
    if current == "Empty": return await event.answer("چیزی برای حذف وجود ندارد." if _fa(event) else "Nothing to delete.", alert=True)
    await _show(event, str(current)[:-1])

@client.Callback(data="ClearCalc")
async def clear_calculator(event):
    event.client.user.DB.set_key("CALCULATOR_RESULT", "")
    await _show(event, "Empty")

@client.Callback(data="CalcRes")
async def calculate(event):
    current = event.client.user.DB.get_key("CALCULATOR") or "Empty"
    if current == "Empty": return await event.answer("عبارت خالی است." if _fa(event) else "Expression is empty.", alert=True)
    expression = str(current)
    for symbol, replacement in BUTTONS.items(): expression = expression.replace(symbol, replacement)
    try:
        if expression.count("(") != expression.count(")"): raise ValueError("Unmatched brackets")
        result = _evaluate(expression)
        rendered = f"{result:.12g}" if isinstance(result, float) else str(result)
        event.client.user.DB.set_key("CALCULATOR_RESULT", rendered)
        event.client.user.DB.set_key("CALCULATOR", "Empty")
        await event.edit(("🧮 **نتیجه محاسبه**\n\nعبارت: " if _fa(event) else "🧮 **CALCULATION RESULT**\n\nExpression: ") + current + ("\nنتیجه: " if _fa(event) else "\nResult: ") + rendered, buttons=_buttons(event))
    except Exception:
        await event.answer("عبارت نامعتبر یا ناامن است." if _fa(event) else "Invalid or unsafe expression.", alert=True)
