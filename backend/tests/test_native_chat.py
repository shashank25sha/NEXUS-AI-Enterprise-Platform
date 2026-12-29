"""The trained small-talk intents must match the phrases people actually type, and must not swallow real requests."""
import pytest
from app.services import native_chat as nc

CASES = {
    "How are you?": "smalltalk.how_are_you", "How are you doing?": "smalltalk.how_are_you", "What's up?": "greeting.whats_up",
    "Good morning": "greeting.morning", "Good evening!": "greeting.evening", "good night": "greeting.night",
    "Tell me something": "fact", "Ok": "affirm", "I'll do that now": "affirm", "Hello": "greeting", "Thank you": "thanks", "Goodbye": "goodbye",
    "How can you help me?": "capabilities", "Happy birthday!": "user.birthday", "I have a question": "user.question", "can you help me?": "user.question",
    "Do you know a joke?": "joke", "You're funny!": "joke", "Do you love me?": "user.love", "I love you": "user.love",
    "Will you marry me?": "user.marriage", "Are you single?": "user.marriage", "Do you like people?": "user.like_people",
    "Does Santa Claus exist?": "fun.santa", "Are you part of the Matrix?": "fun.matrix",
    "You're cute": "compliment.looks", "You're handsome": "compliment.looks", "Do you have a hobby?": "fun.hobby",
    "You're smart": "compliment", "You're intelligent": "compliment", "Tell me about your personality": "fun.personality",
    "You're annoying": "mood.angry", "you suck": "mood.angry", "You're boring": "mood.angry", "you're crazy": "mood.angry",
    "I want to speak to a human": "support.human", "live agent": "support.human", "customer service": "support.human",
    "Don't you speak English?!": "mood.english", "I want the answer NOW!": "mood.urgent",
    "Are you human?": "about.robot", "Are you a robot?": "about.robot", "What is your name?": "identity",
    "How old are you?": "about.age", "What do you do with my data?": "about.privacy", "Do you save what I say?": "about.privacy",
    "Who made you?": "about.creator", "Which languages can you speak?": "about.languages", "What is your mother's name?": "about.family",
    "Where do you live?": "about.location", "How many people can you speak to at once?": "about.capacity",
    "What's the weather like today?": "about.weather", "Do you have a job for me?": "about.jobs", "Where can I apply?": "about.jobs",
    "Are you expensive?": "about.price", "Who's your boss?": "about.boss", "Who's your master?": "about.boss", "Do you get smarter?": "about.learning",
}

@pytest.mark.parametrize("text,intent", list(CASES.items()))
def test_small_talk_matches(text, intent):
    assert nc.match_intent(text) == intent

@pytest.mark.parametrize("text", [
    "how many records do we have", "show me documents", "open analytics", "what is this page", "list my documents",
    "summarise this workspace", "show recent activity", "how do I upload a document", "this is a really long hello message about shipments",
])
def test_real_requests_are_not_small_talk(text):
    assert nc.match_intent(text) is None

def test_introduction_uses_the_given_name():
    out = nc.handle("Hi, my name is Aarav", None, "org", "Priya")
    assert "Aarav" in out["answer"]

def test_swearing_and_symbols_get_a_calm_reply():
    for text in ("!#$#%", "this is shit"):
        assert "frustrating" in nc.handle(text, None, "org", "Priya")["answer"]

def test_creator_credit():
    assert "developed by Shashank" in nc.handle("who made you", None, "org", "Priya")["answer"]
