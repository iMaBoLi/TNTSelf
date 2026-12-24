import ast
import math
import operator
import re

from TNTSelf.compat import Button
from TNTSelf import client

__NAME__ = "Calculator"
__INFO__ = {
    "Help": "Interactive Calculator (Decimals, %, Powers, Roots, Trig, Memory, History) With Safe Evaluation.",
    "Commands": {
        "{CMD}Calc": {"Help": "Open The Interactive Calculator."},
        "{CMD}Calc <Expression>": {"Help": "Calculate Right In Chat, e.g. Calc Sqrt(16)+2^3*15%  (Functions: Sqrt Sin Cos Tan Log Ln Abs Round Floor Ceil; Constants: Pi E)"},
        "{CMD}CalcHist": {"Help": "Show The Last Calculations."},
        "{CMD}CalcClear": {"Help": "Clear Calculator History And Memory."},
    },
}
client.HELP.update({__NAME__: __INFO__})

NUMS = ["𝟳", "𝟴", "𝟵", "𝟰", "𝟱", "𝟲", "𝟭", "𝟮", "𝟯", "𝟬"]
OPERS = ["➕", "➖", "✖️", "➗"]
BUTTONS = {"𝟭": "1", "𝟮": "2", "𝟯": "3", "𝟰": "4", "𝟱": "5", "𝟲": "6", "𝟳": "7", "𝟴": "8", "𝟵": "9", "𝟬": "0",
           "➕": "+", "➖": "-", "✖️": "*", "➗": "/", "π": "pi", "√": "sqrt", "^": "**", "×": "*", "÷": "/", "−": "-"}
FUNCS = {"sqrt": math.sqrt, "sin": lambda x: math.sin(math.radians(x)), "cos": lambda x: math.cos(math.radians(x)),
         "tan": lambda x: math.tan(math.radians(x)), "log": math.log10, "ln": math.log, "abs": abs, "round": round,
         "floor": math.floor, "ceil": math.ceil}
CONSTS = {"pi": math.pi, "e": math.e}
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
       ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow, ast.UAdd: operator.pos, ast.USub: operator.neg}


def _buttons(event=None):
    rows = [[Button.inline("🧹 C", data="ClearCalc"), Button.inline("⌫", data="DelCalc"), Button.inline("%", data="AddCalc:%"), Button.inline("➗", data="AddCalc:➗")]]
    rows += [[Button.inline(v, data=f"AddCalc:{v}") for v in ["√(", "^", "(", ")"]]]
    rows += [[Button.inline(v, data=f"AddCalc:{v}") for v in ["sin(", "cos(", "tan(", "log("]]]
    rows += [[Button.inline(v, data=f"AddCalc:{v}") for v in ["π", "e", "ln(", "✖️"]]]
    rows += [[Button.inline(v, data=f"AddCalc:{v}") for v in NUMS[0:3] + ["➖"]]]
    rows += [[Button.inline(v, data=f"AddCalc:{v}") for v in NUMS[3:6] + ["➕"]]]
    rows += [[Button.inline(v, data=f"AddCalc:{v}") for v in NUMS[6:9] + ["."]]]
    rows += [[Button.inline("𝟬", data="AddCalc:𝟬"), Button.inline("Ans", data="AddCalc:Ans"), Button.inline("🟰 Calculate", data="CalcRes")]]
    rows += [[Button.inline("M+", data="CalcMem:add"), Button.inline("MR", data="CalcMem:get"), Button.inline("MC", data="CalcMem:clear"),
              Button.inline("📜", data="CalcHist")]]
    return rows


def normalize(expression):
    for symbol, replacement in BUTTONS.items():
        expression = expression.replace(symbol, replacement)
    expression = re.sub(r"(\d+(?:\.\d+)?|\))%", lambda m: f"({m.group(1)}/100)", expression)
    expression = re.sub(r"sqrt(?=[\d(])", "sqrt", expression)
    return expression.replace(",", ".").strip()


def _evaluate(expression, ans=0):
    tree = ast.parse(expression, mode="eval")
    if sum(1 for _ in ast.walk(tree)) > 120:
        raise ValueError("Expression Is Too Complex")

    def visit(node):
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in CONSTS:
                return CONSTS[node.id]
            if node.id.lower() == "ans":
                return ans
            raise ValueError("Unknown Name")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCS and len(node.args) == 1 and not node.keywords:
            return FUNCS[node.func.id](visit(node.args[0]))
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Pow) and (abs(right) > 64 or abs(left) > 10**6):
                raise ValueError("Exponent Too Large")
            result = OPS[type(node.op)](left, right)
            if not math.isfinite(result) or abs(result) > 10**100:
                raise ValueError("Result Out Of Range")
            return result
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
            return OPS[type(node.op)](visit(node.operand))
        raise ValueError("Unsupported Expression")
    result = visit(tree)
    if not isinstance(result, (int, float)) or not math.isfinite(result):
        raise ValueError("Bad Result")
    return result


def render(result):
    if isinstance(result, float):
        if result == int(result) and abs(result) < 1e15:
            return str(int(result))
        return f"{result:.12g}"
    return str(result)


def _history(db):
    h = db.get_key("CALC_HISTORY")
    return h if isinstance(h, list) else []


def _push(db, expression, rendered):
    db.set_key("CALC_HISTORY", (_history(db) + [f"{expression} = {rendered}"])[-15:])
    db.set_key("CALCULATOR_RESULT", rendered)


def _ans(db):
    try:
        return float(db.get_key("CALCULATOR_RESULT") or 0)
    except (TypeError, ValueError):
        return 0


async def _show(event, value):
    event.user.DB.set_key("CALCULATOR", value or "Empty")
    title = "🧮 **TNT Calculator**" if not value or value == "Empty" else "🧮 **Calculator**\n\nExpression: `" + value + "`"
    await event.edit(title, buttons=_buttons(event))


@client.Command(command=r"Calc(?: (.+))?")
async def calculator(event):
    expr = event.pattern_match.group(1)
    if expr:
        db = event.client.DB
        try:
            result = render(_evaluate(normalize(expr), _ans(db)))
        except ZeroDivisionError:
            return await event.edit("**❌ Division By Zero.**")
        except Exception:
            return await event.edit("**❌ Invalid Or Unsafe Expression.**")
        _push(db, expr, result)
        return await event.edit(f"🧮 `{expr}`\n\n**= {result}**")
    await event.edit(client.STRINGS["wait"])
    result = await event.client.inline_query(client.bot.me.username, "Calc")
    await result[0].click(event.chat_id)
    await event.delete()


@client.Command(command="CalcHist")
async def calchist(event):
    h = _history(event.client.DB)
    await event.edit("**📜 History:**\n\n" + "\n".join(f"{i}. `{x}`" for i, x in enumerate(h, 1)) if h else "**📭 No History.**")


@client.Command(command="CalcClear")
async def calcclear(event):
    for key in ("CALC_HISTORY", "CALC_MEMORY", "CALCULATOR_RESULT"):
        event.client.DB.del_key(key)
    await event.edit("**🧹 Calculator History & Memory Cleared.**")


@client.Inline(pattern="Calc")
async def inline_calculator(event):
    data = event.user.DB.get_key("CALCULATOR") or "Empty"
    text = "🧮 **TNT SELF CALCULATOR**\n\nBuild An Expression Using The Buttons." if data == "Empty" else "Expression: " + str(data)
    await event.answer([event.builder.article("TNT Self · Calculator", text=text, buttons=_buttons(event))])


@client.Callback(data=r"AddCalc:(.*)")
async def add_calculator(event):
    value = event.data_match.group(1).decode("utf-8")
    current = event.user.DB.get_key("CALCULATOR") or "Empty"
    cur = "" if current == "Empty" else str(current)
    if len(cur) > 100:
        return await event.answer("Expression Is Too Long.", alert=True)
    if value in OPERS + [")", "^", "%"] and not cur:
        return await event.answer("Invalid Expression.", alert=True)
    if cur and cur[-1] in OPERS + ["^"] and value in OPERS + [")", "^", "%"]:
        return await event.answer("Invalid Operator.", alert=True)
    if value == ")" and cur.count("(") <= cur.count(")"):
        return await event.answer("Unmatched Bracket.", alert=True)
    if value == "." and re.search(r"\d*\.\d*$", cur):
        return await event.answer("Number Already Has A Decimal Point.", alert=True)
    if value == "." and (not cur or not cur[-1] in "".join(NUMS)):
        value = "𝟬."
    await _show(event, cur + value)


@client.Callback(data="DelCalc")
async def del_calculator(event):
    current = event.user.DB.get_key("CALCULATOR") or "Empty"
    if current == "Empty":
        return await event.answer("Nothing To Delete.", alert=True)
    cur = str(current)
    m = re.search(r"(sin\(|cos\(|tan\(|log\(|ln\(|√\(|Ans)$", cur)
    await _show(event, cur[:-len(m.group(1))] if m else cur[:-1])


@client.Callback(data="ClearCalc")
async def clear_calculator(event):
    event.user.DB.set_key("CALCULATOR_RESULT", "")
    await _show(event, "Empty")


@client.Callback(data="CalcRes")
async def calculate(event):
    db = event.user.DB
    current = db.get_key("CALCULATOR") or "Empty"
    if current == "Empty":
        return await event.answer("Expression Is Empty.", alert=True)
    expression = normalize(str(current))
    expression += ")" * max(0, expression.count("(") - expression.count(")"))  # auto-close brackets
    try:
        result = render(_evaluate(expression, _ans(db)))
    except ZeroDivisionError:
        return await event.answer("Division By Zero.", alert=True)
    except Exception:
        return await event.answer("Invalid Or Unsafe Expression.", alert=True)
    _push(db, str(current), result)
    db.set_key("CALCULATOR", "Empty")
    await event.edit("🧮 **CALCULATION RESULT**\n\nExpression: `" + str(current) + "`\nResult: `" + result + "`", buttons=_buttons(event))


@client.Callback(data=r"CalcMem:(add|get|clear)")
async def calc_memory(event):
    db = event.user.DB
    action = event.data_match.group(1).decode()
    if action == "clear":
        db.del_key("CALC_MEMORY")
        return await event.answer("Memory Cleared.")
    if action == "add":
        res = db.get_key("CALCULATOR_RESULT")
        if not res:
            return await event.answer("Calculate Something First.", alert=True)
        db.set_key("CALC_MEMORY", str(res))
        return await event.answer(f"Stored {res} In Memory.")
    mem = db.get_key("CALC_MEMORY")
    if not mem:
        return await event.answer("Memory Is Empty.", alert=True)
    cur = db.get_key("CALCULATOR") or "Empty"
    await _show(event, ("" if cur == "Empty" else str(cur)) + "".join({v: k for k, v in BUTTONS.items() if v.isdigit()}.get(c, c) for c in str(mem)))


@client.Callback(data="CalcHist")
async def calc_hist(event):
    h = _history(event.user.DB)
    await event.answer("\n".join(h[-6:]) if h else "No History.", alert=True)
