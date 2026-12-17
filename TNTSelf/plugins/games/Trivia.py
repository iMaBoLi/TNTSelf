from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Store, mention, Lobby
import random
import secrets

__NAME__ = "Trivia Quiz"
__INFO__ = {
    "Help": "To Create Trivia Quiz Game And Play With Friends!",
    "Commands": {
        "{CMD}GMTrivia": {
            "Help": "To Play Trivia Quiz",
            "Note": "Before starting the host sets the category and target score. A question with four answers appears; a right answer scores a point, a wrong answer locks you out of that question. First to the target wins."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**🎮 The New Trivia Quiz Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "locked": "🔒 You Already Answered Wrong This Round!",
    "round": "**🧠 Trivia Quiz - Round {}** `{}`\n\n{}\n\n**❓ {}**\n\n{}\n\n**{STR} First To {} Wins!**",
    "win": "**🧠 Trivia Quiz Is Ended!**\n\n{}\n\n**🎉 Winner:** {}",
}

STORE = Store("TRIVIA_GAMES", 3600)
QUESTIONS = {
    "General": [
        ("How many days are in a leap year?", ["365", "366", "364", "367"], 1),
        ("What is the largest ocean on Earth?", ["Atlantic", "Indian", "Pacific", "Arctic"], 2),
        ("Which color do you get by mixing blue and yellow?", ["Green", "Purple", "Orange", "Brown"], 0),
        ("How many continents are there?", ["5", "6", "7", "8"], 2),
        ("Which month has 28 or 29 days?", ["January", "February", "March", "April"], 1),
        ("What is the capital of Japan?", ["Osaka", "Kyoto", "Tokyo", "Seoul"], 2),
    ],
    "Science": [
        ("What planet is known as the Red Planet?", ["Venus", "Mars", "Jupiter", "Mercury"], 1),
        ("What gas do plants absorb from the air?", ["Oxygen", "Nitrogen", "Carbon Dioxide", "Helium"], 2),
        ("What is the chemical symbol for water?", ["H2O", "CO2", "O2", "NaCl"], 0),
        ("How many bones are in an adult human body?", ["206", "201", "210", "198"], 0),
        ("What force keeps us on the ground?", ["Magnetism", "Gravity", "Friction", "Electricity"], 1),
        ("What is the powerhouse of the cell?", ["Nucleus", "Ribosome", "Mitochondria", "Vacuole"], 2),
    ],
    "History": [
        ("Who was the first person to walk on the Moon?", ["Yuri Gagarin", "Neil Armstrong", "Buzz Aldrin", "Michael Collins"], 1),
        ("In which year did World War II end?", ["1943", "1944", "1945", "1946"], 2),
        ("Who built the Great Pyramid of Giza?", ["Romans", "Greeks", "Ancient Egyptians", "Persians"], 2),
        ("Which empire was ruled by Julius Caesar?", ["Roman", "Ottoman", "Mongol", "Greek"], 0),
        ("What wall fell in 1989?", ["Great Wall", "Berlin Wall", "Hadrian's Wall", "Wall of China"], 1),
        ("Who was the first President of the United States?", ["Abraham Lincoln", "Thomas Jefferson", "George Washington", "John Adams"], 2),
    ],
    "Sports": [
        ("How many players are on a soccer team on the field?", ["9", "10", "11", "12"], 2),
        ("In which sport do you use a shuttlecock?", ["Tennis", "Badminton", "Squash", "Baseball"], 1),
        ("How often are the Olympic Games held?", ["Every 2 years", "Every 3 years", "Every 4 years", "Every 5 years"], 2),
        ("How many points is a touchdown worth in American football?", ["3", "6", "7", "2"], 1),
        ("Which country won the 2022 FIFA World Cup?", ["France", "Brazil", "Argentina", "Germany"], 2),
        ("In chess, which piece can only move diagonally?", ["Rook", "Knight", "Bishop", "King"], 2),
    ],
    "Movies": [
        ("Who directed the movie Titanic?", ["Steven Spielberg", "James Cameron", "Christopher Nolan", "Ridley Scott"], 1),
        ("What is the name of the wizard school in Harry Potter?", ["Hogwarts", "Narnia", "Middle Earth", "Neverland"], 0),
        ("Which movie features the character Jack Sparrow?", ["Pirates of the Caribbean", "Treasure Island", "The Mummy", "Gladiator"], 0),
        ("What is the highest-grossing film of all time?", ["Titanic", "Avatar", "Avengers: Endgame", "Star Wars"], 1),
        ("Who voiced Woody in Toy Story?", ["Tom Hanks", "Tim Allen", "Robin Williams", "Jim Carrey"], 0),
        ("In which movie does 'May the Force be with you' appear?", ["Star Trek", "Star Wars", "Dune", "Interstellar"], 1),
    ],
}
QUESTIONS["Mixed"] = [q for items in QUESTIONS.values() for q in items]


def score(game):
    p1, p2 = str(game["player1"]), str(game["player2"])
    return f"{mention(p1)} : **{game['score'][p1]}**\n{mention(p2)} : **{game['score'][p2]}**"


def new_round(game):
    text, options, answer = random.choice(QUESTIONS[game["settings"]["category"]])
    game.update({"q": text, "options": options, "answer": answer, "locked": []})
    game["round"] = game.get("round", 0) + 1


def render(game):
    return client.getstrings(STRINGS)["round"].format(
        game["round"], game["settings"]["category"], score(game), game["q"],
        f"**{client.STR} Tap The Right Answer!**", game["settings"]["target"])


def keyboard(game_id, game):
    letters = ["A", "B", "C", "D"]
    buttons = [Button.inline(f"{letters[i]}) {option}", f"TriviaAns:{game_id}:{i}")
               for i, option in enumerate(game["options"])]
    return [buttons[:2], buttons[2:]]


@client.Command(command="GMTrivia")
async def triviagame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "TriviaGAME")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="TriviaGAME")
async def inlinetrivia(event):
    game_id = secrets.token_hex(nbytes=5)
    games = STORE.load()
    games[game_id] = LOBBY.new(event, {"score": {}})
    STORE.save(games)
    await event.answer([LOBBY.article(event, game_id, games[game_id], "TNTSelf - Trivia Quiz 🧠")])


async def starttrivia(event, games, game_id, game):
    game["score"] = {str(game["player1"]): 0, str(game["player2"]): 0}
    game["round"] = 0
    new_round(game)
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id, game))


LOBBY = Lobby("Trivia", "Trivia Quiz", "🧠", [
    ("category", "Category", ["Mixed", "General", "Science", "History", "Sports", "Movies"]),
    ("target", "Target Score", [5, 3, 7, 10, 15]),
], STORE.load, STORE.save, starttrivia)


@client.Callback(data=r"TriviaAns\:(.*)\:(\d+)", onlysubs=False)
async def answertrivia(event):
    game_id = event.data_match.group(1).decode("utf-8")
    choice = int(event.data_match.group(2))
    games = STORE.load()
    game = games.get(game_id)
    strings = client.getstrings(STRINGS)
    if not game:
        return await event.edit(strings["notgame"])
    pid = str(event.sender_id)
    if pid not in game["score"]:
        return await event.answer(strings["notplayer"], alert=True)
    if pid in game["locked"]:
        return await event.answer(strings["locked"], alert=True)
    if choice != game["answer"]:
        game["locked"].append(pid)
        if len(game["locked"]) >= 2:
            correct = game["options"][game["answer"]]
            new_round(game)
            STORE.save(games)
            await event.answer(f"❌ Both Wrong! Answer: {correct}", alert=True)
            return await event.edit(text=render(game), buttons=keyboard(game_id, game))
        STORE.save(games)
        return await event.answer("❌ Wrong!", alert=True)
    game["score"][pid] += 1
    if game["score"][pid] >= int(game["settings"]["target"]):
        games.pop(game_id, None)
        STORE.save(games)
        return await event.edit(text=strings["win"].format(score(game), mention(pid)))
    new_round(game)
    STORE.save(games)
    await event.answer("✅ Correct!", alert=True)
    await event.edit(text=render(game), buttons=keyboard(game_id, game))
