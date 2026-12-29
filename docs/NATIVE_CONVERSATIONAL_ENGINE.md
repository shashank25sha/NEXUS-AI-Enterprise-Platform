# NEXUS Native Conversational Engine (model-free)

The assistant is designed to work without OpenAI, Anthropic, Gemini, Ollama, or any hosted/local LLM. It uses a local JSON conversation set, text normalization, fuzzy phrase matching, response templates, and explicit organization-scoped backend tools.

## Supported behavior
- Greetings, what's-up small talk, how-are-you, jokes, fun facts, thanks, compliments, identity, capabilities, mood acknowledgements, yes/no, and goodbye.
- Appearance/settings navigation and guided appearance steps.
- Workspace document listing and navigation to Documents / Knowledge Base.
- Basic company record category search and status filtering in the active organization, with an exact total count and up to 12 recent records shown.
- NEXUS module navigation via explicit action buttons.
- Honest fallback for unsupported requests; it does not claim a model can reason freely or fabricate successful actions.

## Extending the conversation set
Edit `backend/app/data/conversation_sets.json`. Add intent IDs, phrase examples, and response templates. Use `{name}` to personalize a response. Keep examples distinct to avoid overlapping intent matches.

## Engine code
`backend/app/services/native_chat.py` performs normalization, intent matching, company/category phrase detection, and scoped tool calls. `backend/app/api/assistant.py` keeps authentication/permission checks and audit logging around the engine.

## Limitations
This is a deterministic, model-free assistant—not a general-purpose LLM. It cannot understand arbitrary topics, synthesize novel explanations, interpret images, or freely generate sentences beyond its response templates. Data query categories and operations must be explicitly implemented. All database queries are scoped to the currently authorized organization. Export requests are routed to Data Intelligence; the assistant does not claim to create a file itself.

## Trained small talk
The conversation set covers the common chatbot phrases: greetings by time of day, how-are-you, what's-up, acknowledgements, thanks and goodbye, "how can you help", "I have a question", birthdays, jokes, love and marriage questions, compliments and insults, requests for a human or live agent, frustration ("answer me now", "don't you speak English"), and the usual identity checks (are you a robot, name, age, creator, languages, family, location, weather, jobs, price, boss, whether it learns, what it does with data). Answers are written to be honest: Nex says it is software, says what it cannot do, and points to a real place in NEXUS (for example Access & security for reaching an administrator) instead of inventing a support channel.

Special cases in `native_chat.py`: "my name is ..." gets a personal reply, swearing and symbol-only messages get a calm reply, and a one-word phrase only matches when the whole message is that short, so "hi" cannot match inside "this".
The date and time are answered in the browser from the user's own clock, and navigation, step-by-step guides and live workspace answers are handled in `frontend/src/components/copilot.ts` before a message reaches the backend.

## Adding or changing answers
1. Open `backend/app/data/conversation_sets.json`. Under `intents`, add an entry with `examples` (phrases people type) and `responses` (one is picked at random).
2. Use `{name}` where the reply should address the user.
3. Keep examples distinct between intents. A phrase that appears in two intents matches whichever comes first.
4. Add the phrase to `backend/tests/test_native_chat.py` and run `python -m pytest tests/test_native_chat.py`.
