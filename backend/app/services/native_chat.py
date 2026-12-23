"""Model-free NEXUS conversation engine: deterministic intents, templates and scoped data tools."""
from __future__ import annotations
import json, random, re
from pathlib import Path
from rapidfuzz import fuzz

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "conversation_sets.json"
with DATA_PATH.open(encoding="utf-8") as f:
    SETS = json.load(f)

ALIASES = {
    "nexusbank": ["bank", "banking", "nexus bank", "payments", "payment", "transactions", "accounts", "loans"],
    "technova": ["tech nova", "technova solutions", "it company", "projects", "employees", "tickets", "clients"],
    "swiftmove": ["swift move", "logistics", "shipment", "shipments", "delivery", "deliveries", "drivers", "vehicles", "routes"],
    "shopsphere": ["shop sphere", "ecommerce", "e-commerce", "orders", "products", "inventory", "returns", "sales"],
    "medicore": ["medi core", "healthcare", "health care", "patients", "appointments", "doctors", "prescriptions", "billing"]
}

def normalize(text: str) -> str:
    text = text.lower().replace("’", "'")
    text = re.sub(r"[^a-z0-9\s'_-]", " ", text)
    return re.sub(r"\s+", " ", text).strip()

def _contains(n: str, p: str) -> bool:
    """Whole-word containment. A one-word phrase only counts when the message is itself very short."""
    if not p or not re.search(rf"(?<![a-z0-9']){re.escape(p)}(?![a-z0-9'])", n):
        return False
    return len(p.split()) >= 2 or len(n.split()) <= 3

PROFANITY = re.compile(r"\b(f+u+c+k\w*|sh[i1]+t\w*|bitch\w*|asshole|bastard|dickhead|piss\w*|wtf|stfu)\b")
SYMBOL_RANT = re.compile(r"^[\s!@#$%^&*?]{4,}$")
INTRO = re.compile(r"\b(?:my name is|call me|i am called|i'm called)\s+([A-Za-z][A-Za-z'\- ]{0,30}?)\s*[.!]?\s*$", re.I)

def match_intent(text: str):
    n = normalize(text)
    best = (0, None)
    for intent, data in SETS.get("intents", {}).items():
        for phrase in data.get("examples", []):
            p = normalize(phrase)
            if not p: continue
            score = 100 if n == p else (92 if _contains(n, p) else fuzz.ratio(n, p))
            if score > best[0]: best = (score, intent)
    return best[1] if best[0] >= 83 else None

def answer_for(intent: str, display_name: str = "") -> str:
    responses = SETS.get("intents", {}).get(intent, {}).get("responses", [])
    if not responses: return "I can't handle that request yet. I can chat, help navigate NEXUS, or search data available in your workspace."
    response = random.choice(responses)
    return response.replace("{name}", display_name.strip() or "there")

def company_terms(message: str):
    n = normalize(message)
    for company, terms in ALIASES.items():
        if company in n or any(term in n for term in terms): return company
    return None

def data_type_terms(message: str):
    n = normalize(message)
    mapping = {
      "transactions": ["transaction", "transactions", "payment", "payments", "bank transfer", "transfer history"],
      "customers": ["customer", "customers", "client", "clients"],
      "accounts": ["account", "accounts"], "loans": ["loan", "loans", "credit"],
      "employees": ["employee", "employees", "staff", "team member"],
      "projects": ["project", "projects"], "tickets": ["ticket", "tickets", "support issue"],
      "shipments": ["shipment", "shipments", "delivery", "deliveries", "parcel"],
      "vehicles": ["vehicle", "vehicles", "truck", "trucks"], "drivers": ["driver", "drivers"],
      "orders": ["order", "orders", "purchase"], "products": ["product", "products", "item", "items"],
      "inventory": ["inventory", "stock", "warehouse"], "returns": ["return", "returns", "refund"],
      "patients": ["patient", "patients"], "appointments": ["appointment", "appointments", "visit"],
      "doctors": ["doctor", "doctors", "physician"], "prescriptions": ["prescription", "prescriptions", "medicine"],
      "billing": ["bill", "billing", "invoice", "invoices"]
    }
    for key, terms in mapping.items():
        if any(term in n for term in terms): return key
    return None

COMPANY_NAMES = {"nexusbank":"NexusBank", "technova":"TechNova Solutions", "swiftmove":"SwiftMove Logistics", "shopsphere":"ShopSphere", "medicore":"MediCore Healthcare"}

def handle(message: str, db, organization_id: str, display_name: str = "", history: list | None = None):
    n = normalize(message)
    intro = INTRO.search(message.strip())
    if intro:
        given = intro.group(1).strip().title()
        return {"answer": f"Nice to meet you, {given}. How can I help today?", "mode": "conversation", "actions": []}
    if SYMBOL_RANT.match(message) or PROFANITY.search(n):
        return {"answer": answer_for("mood.profanity", display_name), "mode": "conversation", "actions": [{"label": "Open Access & security", "command": {"section": "Access & security"}}]}
    intent = match_intent(message)
    if intent:
        actions = {"support.human": [{"label": "Open Access & security", "command": {"section": "Access & security"}}], "capabilities": [{"label": "Open Analytics", "command": {"section": "Analytics"}}, {"label": "Open Documents", "command": {"section": "Documents"}}], "about.privacy": [{"label": "Open Audit Logs", "command": {"section": "Audit Logs"}}]}.get(intent, [])
        return {"answer": answer_for(intent, display_name), "mode":"conversation", "actions": actions}
    if any(x in n for x in ["change appearance", "appearance settings", "change theme", "change color", "change layout", "customize dashboard"]):
        return {"answer":"Sure — here's the appearance guide. Choose a setting below, or open Appearance in Settings to make the change.\n\nAppearance → Theme (Dark / Light) → Accent colour → Layout density → Dashboard widgets → Animations\n\nI can currently switch the theme or guide you to the settings page; more controls can be added as they become implemented.", "mode":"navigation", "actions":[{"label":"Open Settings → Appearance", "command":{"section":"Settings","settingsTab":"Appearance"}}]}
    if any(x in n for x in ["open settings", "settings page", "go to settings", "configure settings"]):
        return {"answer":"Opening Settings for your workspace.", "mode":"navigation", "actions":[{"label":"Open Settings", "command":{"section":"Settings"}}]}
    if any(x in n for x in ["what can you do", "help me", "your features", "capabilities", "how can you help"]):
        return {"answer":"I can chat using my built-in conversation sets, guide you around NEXUS, and search records and documents in your currently selected workspace. I can help with company data, basic counts, filtering by status, and explain where supported features live. I don't use an external AI model, and I'll tell you when a request isn't supported.", "mode":"help", "actions":[{"label":"Open Data Intelligence", "command":{"section":"Data intelligence"}},{"label":"Open Documents", "command":{"section":"Documents"}},{"label":"Open Settings", "command":{"section":"Settings"}}]}
    company = company_terms(message)
    record_type = data_type_terms(message)
    if any(x in n for x in ["show data", "show records", "find records", "search data", "list records", "give me", "show me", "how many", "count", "export", "report"]):
        q = db.query(__import__("app.models", fromlist=["IndustryRecord"]).IndustryRecord).filter_by(organization_id=organization_id)
        if record_type:
            q = q.filter(__import__("app.models", fromlist=["IndustryRecord"]).IndustryRecord.record_type.ilike(f"%{record_type.rstrip('s')}%"))
        if "pending" in n: q = q.filter(__import__("app.models", fromlist=["IndustryRecord"]).IndustryRecord.status.ilike("%pending%"))
        if "delayed" in n or "late" in n: q = q.filter(__import__("app.models", fromlist=["IndustryRecord"]).IndustryRecord.status.ilike("%delay%"))
        total = q.count()
        rows = q.order_by(__import__("app.models", fromlist=["IndustryRecord"]).IndustryRecord.created_at.desc()).limit(12).all()
        if not rows:
            return {"answer":"I couldn't find matching records in the currently selected workspace. Try a broader category or switch to the relevant company workspace.", "mode":"data", "actions":[{"label":"Open Data Intelligence", "command":{"section":"Data intelligence"}}]}
        labels = [f"• {r.display_name} — {r.record_type} · {r.status} · ID {r.external_key}" for r in rows]
        prefix = f"I found {total} matching record(s)" + (f" for {record_type}" if record_type else "") + " in your active workspace. Here are up to 12 recent matches:\n"
        return {"answer":prefix+"\n".join(labels)+"\n\nFor full filtering or exporting, open Data Intelligence. I haven't created a file in this chat.", "mode":"data", "actions":[{"label":"Open Data Intelligence", "command":{"section":"Data intelligence"}}], "record_count":total}
    if "document" in n or "knowledge base" in n:
        from app.models import Document
        docs = db.query(Document).filter(Document.organization_id==organization_id, Document.is_deleted.is_(False)).order_by(Document.updated_at.desc()).limit(10).all()
        if not docs: answer="There are no documents in the active workspace yet. Upload a file in Documents, then process and index it to make it searchable."
        else: answer="Documents in this workspace:\n"+"\n".join(f"• {d.filename} — {d.status}" for d in docs)+"\n\nOpen Knowledge base to search indexed text."
        return {"answer":answer,"mode":"data","actions":[{"label":"Open Documents","command":{"section":"Documents"}},{"label":"Open Knowledge base","command":{"section":"Knowledge base"}}]}
    if company:
        return {"answer":f"I can help search {COMPANY_NAMES[company]} records. Tell me a category such as {', '.join(ALIASES[company][:5])}, or ask for a count, pending items, or matching records. Make sure that company is selected as your active workspace so I query its authorized data.", "mode":"data", "actions":[{"label":"Open Data Intelligence", "command":{"section":"Data intelligence"}}]}
    return {"answer":answer_for("fallback", display_name), "mode":"fallback", "actions":[{"label":"Explore NEXUS features", "command":{"section":"Overview"}},{"label":"Open Data Intelligence", "command":{"section":"Data intelligence"}}]}
