"""Builds the 'Sync Todoist' shortcut. Logic follows docs/todoist-today-sync.md."""
import sys
from wf import *

API = "https://api.todoist.com/api/v1/"
TAG_RE = r"\[td:([A-Za-z0-9_-]+)\]"
LIST = "Todoist"

a = []
b = Block(a)


def sv(name, action, output_name):
    a.append(action)
    a.append(setvar(name, out(action, output_name)))


def set_text(name, value):
    sv(name, text(value), "Text")


def fail_and_stop(response_var):
    t = text(var(response_var))
    a.append(t)
    g = b.If(out(t, "Text"), NOT_CONTAINS, "results")
    a.append(notify("Todoist sync failed (token or connection)."))
    a.append(stop())
    b.Else(g)
    b.EndIf(g)


def read_rid(notes_var):
    set_text("RID", "")
    m = match(TAG_RE, notes_var)
    a.append(m)
    sv("RID", group(out(m, "Matches")), "Text")


# --- Setup (the token is asked for when the shortcut is added) ---
sv("Token", text(""), "Text")
TOKEN_ACTION_INDEX = 0
sv("Auth", text("Bearer ", var("Token")), "Text")
AUTH = tok(var("Auth"))

# --- A: today + overdue ---
sv("Today", url(API + "tasks/filter?query=today%20%7C%20overdue&limit=200", auth=AUTH), "Contents of URL")
fail_and_stop("Today")
sv("TDTasks", getkey(var("Today"), "results"), "Dictionary Value")
g = b.Repeat(var("TDTasks"))
k = getkey(var("Repeat Item"), "id"); a.append(k); a.append(addvar("TodayIDs", out(k, "Dictionary Value")))
b.EndRepeat(g)
sv("TodayIDText", combine(var("TodayIDs")), "Combined Text")

# --- Gather synced reminders ---
sv("Open", find_reminders(("Notes", CONTAINS, {"String": "[td:"}), ("Is Completed", IS, {"Bool": False})), "Reminders")
sv("Ticked", find_reminders(("Notes", CONTAINS, {"String": "[td:"}), ("Notes", NOT_CONTAINS, {"String": "[done]"}),
                            ("Is Completed", IS, {"Bool": True})), "Reminders")
sv("LinkedText", text(var("Open", prop="Notes"), "\n", var("Ticked", prop="Notes")), "Text")
m = match(TAG_RE, var("LinkedText")); a.append(m)
g = b.Repeat(out(m, "Matches"))
gr = group(var("Repeat Item")); a.append(gr); a.append(addvar("LinkedIDs", out(gr, "Text")))
b.EndRepeat(g)

# --- Check those tasks in Todoist ---
gi = b.If(var("LinkedIDs"), HAS_VALUE)
sv("IDsCSV", combine(var("LinkedIDs"), "Custom", ","), "Combined Text")
sv("Status", url(tok(API + "tasks?ids=", var("IDsCSV"), "&limit=200"), auth=AUTH), "Contents of URL")
fail_and_stop("Status")
r = getkey(var("Status"), "results"); a.append(r)
g = b.Repeat(out(r, "Dictionary Value"))
k = getkey(var("Repeat Item"), "id"); a.append(k); a.append(addvar("ActiveIDs", out(k, "Dictionary Value")))
b.EndRepeat(g)
b.Else(gi)
b.EndIf(gi)
sv("ActiveText", combine(var("ActiveIDs")), "Combined Text")

u = url(API + "tasks/filter?query=recurring&limit=200", auth=AUTH); a.append(u)
r = getkey(out(u, "Contents of URL"), "results"); a.append(r)
g = b.Repeat(out(r, "Dictionary Value"))
k = getkey(var("Repeat Item"), "id"); a.append(k); a.append(addvar("RecurringIDs", out(k, "Dictionary Value")))
b.EndRepeat(g)
sv("RecurringText", combine(var("RecurringIDs")), "Combined Text")

# --- B: new in Todoist -> Apple ---
g = b.Repeat(var("TDTasks"))
sv("TID", getkey(var("Repeat Item"), "id"), "Dictionary Value")
gi = b.If(var("LinkedText"), NOT_CONTAINS, tok("[td:", var("TID"), "]"))
c = getkey(var("Repeat Item"), "content"); a.append(c)
a.append(add_reminder(tok(out(c, "Dictionary Value")), tok("[td:", var("TID"), "]"), LIST))
b.Else(gi)
b.EndIf(gi)
b.EndRepeat(g)

# --- C: done in Todoist -> tick off in Apple ---
g = b.Repeat(var("Open"))
read_rid(var("Repeat Item", prop="Notes"))
gi = b.If(var("RID"), HAS_VALUE)
set_text("Tick", "no")
g1 = b.If(var("ActiveText"), NOT_CONTAINS, tok(var("RID")))
set_text("Tick", "yes")
b.Else(g1); b.EndIf(g1)
g2 = b.If(var("RecurringText"), CONTAINS, tok(var("RID")))
g3 = b.If(var("TodayIDText"), NOT_CONTAINS, tok(var("RID")))
set_text("Tick", "yes")
b.Else(g3); b.EndIf(g3)
b.Else(g2); b.EndIf(g2)
g4 = b.If(var("Tick"), IS, "yes")
a.append(set_completed(var("Repeat Item")))
a.append(set_notes(var("Repeat Item"), tok(var("Repeat Item", prop="Notes"), " [done]")))
b.Else(g4); b.EndIf(g4)
b.Else(gi); b.EndIf(gi)
b.EndRepeat(g)

# --- D: done in Apple -> complete in Todoist ---
g = b.Repeat(var("Ticked"))
read_rid(var("Repeat Item", prop="Notes"))
gi = b.If(var("RID"), HAS_VALUE)
g1 = b.If(var("ActiveText"), CONTAINS, tok(var("RID")))
u = url(tok(API + "tasks/", var("RID"), "/close"), method="POST", auth=AUTH); a.append(u)
t = text(out(u, "Contents of URL")); a.append(t)
g2 = b.If(out(t, "Text"), NOT_CONTAINS, "error")
a.append(set_notes(var("Repeat Item"), tok(var("Repeat Item", prop="Notes"), " [done]")))
b.Else(g2); b.EndIf(g2)  # inner Otherwise stays empty: retry next run
b.Else(g1)
a.append(set_notes(var("Repeat Item"), tok(var("Repeat Item", prop="Notes"), " [done]")))
b.EndIf(g1)
b.Else(gi); b.EndIf(gi)
b.EndRepeat(g)

# --- E: new in Apple -> Todoist Inbox, due today ---
f = find_reminders(("Is Completed", IS, {"Bool": False})); a.append(f)
g = b.Repeat(out(f, "Reminders"))
g1 = b.If(var("Repeat Item", prop="List"), IS, LIST)
g2 = b.If(var("Repeat Item", prop="Notes"), NOT_CONTAINS, "[td:")
set_text("NewID", "")
u = url(API + "tasks", method="POST", auth=AUTH,
        json=[("content", tok(var("Repeat Item", prop="Title"))), ("due_string", "today")]); a.append(u)
sv("NewID", getkey(out(u, "Contents of URL"), "id"), "Dictionary Value")
g3 = b.If(var("NewID"), HAS_VALUE)
a.append(set_notes(var("Repeat Item"), tok(var("Repeat Item", prop="Notes"), " [td:", var("NewID"), "]")))
b.Else(g3); b.EndIf(g3)
b.Else(g2); b.EndIf(g2)
b.Else(g1); b.EndIf(g1)
b.EndRepeat(g)

questions = [{"ActionIndex": TOKEN_ACTION_INDEX, "Category": "Parameter", "DefaultValue": "",
              "ParameterKey": "WFTextActionText", "Text": "Paste your Todoist API token (Todoist → Settings → Integrations → Developer)"}]
sys.stdout.buffer.write(workflow(a, questions))
