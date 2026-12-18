"""Builds the 'Sync Todoist' shortcut. Logic follows docs/todoist-today-sync.md.

Rules learned from device probes:
- An If whose input is empty fails the whole run, so every value an If checks is
  wrapped in '|' markers and is never empty ('||' means "no value").
- ID lists are accumulated as text ('|' then one ID per line).
- Every failure path stops the run before anything is ticked or closed.
"""
import sys
from wf import *

API = "https://api.todoist.com/api/v1/"
TAG_RE = r"\[td:([A-Za-z0-9_-]+)\]"
LIST = "Todoist"
FAIL = "Todoist sync stopped: Todoist could not be reached or the token is wrong."
TOO_MANY = "Todoist sync stopped: more than 200 tasks to check."

a = []
b = Block(a)


def sv(name, action, output_name):
    a.append(action)
    a.append(setvar(name, out(action, output_name)))
    return action


def boxed(name, *parts):
    """Variable `name` = '|' + parts + '|' (never empty)."""
    sv(name, text("|", *parts, "|"), "Text")


def stop_with(message):
    a.append(notify(message))
    a.append(stop())


def fetch(name, url_value, check_cursor=True):
    """GET url, store response in `name`; stop on failure or truncated results."""
    sv(name, url(url_value, auth=AUTH), "Contents of URL")
    boxed(name + "Box", var(name))
    g = b.If(var(name + "Box"), NOT_CONTAINS, "results")
    stop_with(FAIL)
    b.Else(g); b.EndIf(g)
    if check_cursor:
        k = getkey(var(name), "next_cursor"); a.append(k)
        boxed(name + "Cursor", out(k, "Dictionary Value"))
        g = b.If(var(name + "Cursor"), NOT_CONTAINS, "||")
        stop_with(TOO_MANY)
        b.Else(g); b.EndIf(g)


def collect_ids(response, text_name):
    """text_name = '|' + one id per line, from response.results."""
    sv(text_name, text("|\n"), "Text")
    r = getkey(var(response), "results"); a.append(r)
    g = b.Repeat(out(r, "Dictionary Value"))
    k = getkey(var("Repeat Item"), "id"); a.append(k)
    sv(text_name, text(var(text_name), out(k, "Dictionary Value"), "\n"), "Text")
    b.EndRepeat(g)


def read_rid():
    """RID from the current reminder's tag; RIDBox is '|RID|' ('||' if none)."""
    m = match(TAG_RE, var("Repeat Item", prop="Notes")); a.append(m)
    sv("RID", group(out(m, "Matches")), "Text")
    boxed("RIDBox", var("RID"))


def in_todoist_list():
    boxed("ListBox", var("Repeat Item", prop="List"))
    return b.If(var("ListBox"), CONTAINS, "|" + LIST + "|")


def add_done():
    a.append(set_notes(var("Repeat Item"), tok(var("Repeat Item", prop="Notes"), " [done]")))


# --- Setup: token (asked for when the shortcut is added) ---
sv("Token", text(""), "Text")
TOKEN_ACTION_INDEX = 0
sv("Auth", text("Bearer ", var("Token")), "Text")
AUTH = tok(var("Auth"))

# --- A: today + overdue, and all recurring tasks ---
fetch("Today", API + "tasks/filter?query=today%20%7C%20overdue&limit=200")
sv("TDTasks", getkey(var("Today"), "results"), "Dictionary Value")
collect_ids("Today", "TodayIDText")
fetch("Recurring", API + "tasks/filter?query=recurring&limit=200")
collect_ids("Recurring", "RecurringText")

# --- Gather synced reminders ---
sv("Open", find_reminders(("Notes", CONTAINS, {"String": "[td:"}), ("Is Completed", IS, {"Bool": False})), "Reminders")
sv("Ticked", find_reminders(("Notes", CONTAINS, {"String": "[td:"}), ("Notes", NOT_CONTAINS, {"String": "[done]"}),
                            ("Is Completed", IS, {"Bool": True})), "Reminders")
sv("LinkedText", text("|", var("Open", prop="Notes"), "\n", var("Ticked", prop="Notes"), "|"), "Text")

# --- Which linked tasks are still open in Todoist ---
sv("ActiveText", text("|\n"), "Text")
gl = b.If(var("LinkedText"), CONTAINS, "[td:")
m = match(TAG_RE, var("LinkedText")); a.append(m)
g = b.Repeat(out(m, "Matches"))
gr = group(var("Repeat Item")); a.append(gr)
a.append(addvar("LinkedIDs", out(gr, "Text")))
b.EndRepeat(g)
boxed("IDsBox", var("LinkedIDs"))
gx = b.If(var("IDsBox"), NOT_CONTAINS, "||")
sv("IDsCSV", combine(var("LinkedIDs"), "Custom", ","), "Combined Text")
fetch("Status", tok(API + "tasks?ids=", var("IDsCSV"), "&limit=200"))
collect_ids("Status", "ActiveText")
b.Else(gx); b.EndIf(gx)
b.Else(gl); b.EndIf(gl)

# --- B: new in Todoist -> Apple ---
g = b.Repeat(var("TDTasks"))
sv("TID", getkey(var("Repeat Item"), "id"), "Dictionary Value")
gi = b.If(var("LinkedText"), NOT_CONTAINS, tok("[td:", var("TID"), "]"))
c = getkey(var("Repeat Item"), "content"); a.append(c)
a.append(add_reminder(tok(out(c, "Dictionary Value")), tok("[td:", var("TID"), "]"), LIST))
b.Else(gi); b.EndIf(gi)
b.EndRepeat(g)

# --- B2: Apple sometimes files a new reminder in the default list; move synced ones back ---
f = find_reminders(("Notes", CONTAINS, {"String": "[td:"}), ("Is Completed", IS, {"Bool": False})); a.append(f)
g = b.Repeat(out(f, "Reminders"))
boxed("ListBox", var("Repeat Item", prop="List"))
gi = b.If(var("ListBox"), NOT_CONTAINS, "|" + LIST + "|")
a.append(set_list(var("Repeat Item"), LIST))
b.Else(gi); b.EndIf(gi)
b.EndRepeat(g)

# --- C: done in Todoist -> tick off in Apple ---
g = b.Repeat(var("Open"))
gL = in_todoist_list()
read_rid()
gi = b.If(var("RIDBox"), NOT_CONTAINS, "||")
sv("Tick", text("no"), "Text")
g1 = b.If(var("ActiveText"), NOT_CONTAINS, tok("\n", var("RID"), "\n"))          # completed or deleted in Todoist
sv("Tick", text("yes"), "Text")
b.Else(g1); b.EndIf(g1)
g2 = b.If(var("RecurringText"), CONTAINS, tok("\n", var("RID"), "\n"))           # repeating task that has moved on
g3 = b.If(var("TodayIDText"), NOT_CONTAINS, tok("\n", var("RID"), "\n"))
sv("Tick", text("yes"), "Text")
b.Else(g3); b.EndIf(g3)
b.Else(g2); b.EndIf(g2)
g4 = b.If(var("Tick"), CONTAINS, "yes")
add_done()
a.append(set_completed(var("Repeat Item")))
b.Else(g4); b.EndIf(g4)
b.Else(gi); b.EndIf(gi)
b.Else(gL); b.EndIf(gL)
b.EndRepeat(g)

# --- D: done in Apple -> complete in Todoist ---
g = b.Repeat(var("Ticked"))
gL = in_todoist_list()
read_rid()
gi = b.If(var("RIDBox"), NOT_CONTAINS, "||")
g1 = b.If(var("ActiveText"), CONTAINS, tok("\n", var("RID"), "\n"))              # still open in Todoist
sv("Skip", text("no"), "Text")
g2 = b.If(var("RecurringText"), CONTAINS, tok("\n", var("RID"), "\n"))           # repeating task already moved on:
g3 = b.If(var("TodayIDText"), NOT_CONTAINS, tok("\n", var("RID"), "\n"))         # don't close the next occurrence
sv("Skip", text("yes"), "Text")
b.Else(g3); b.EndIf(g3)
b.Else(g2); b.EndIf(g2)
g4 = b.If(var("Skip"), CONTAINS, "yes")
add_done()
b.Else(g4)
u = url(tok(API + "tasks/", var("RID"), "/close"), method="POST", auth=AUTH); a.append(u)
boxed("CloseBox", out(u, "Contents of URL"))
g5 = b.If(var("CloseBox"), CONTAINS, "||")                           # success = empty reply
add_done()
b.Else(g5); b.EndIf(g5)                                              # failed: retried next run
b.EndIf(g4)
b.Else(g1)                                                           # already finished/deleted
add_done()
b.EndIf(g1)
b.Else(gi); b.EndIf(gi)
b.Else(gL); b.EndIf(gL)
b.EndRepeat(g)

# --- E: new in Apple -> Todoist Inbox, due today ---
f = find_reminders(("Is Completed", IS, {"Bool": False})); a.append(f)
g = b.Repeat(out(f, "Reminders"))
gL = in_todoist_list()
boxed("NotesBox", var("Repeat Item", prop="Notes"))
g1 = b.If(var("NotesBox"), NOT_CONTAINS, "[td:")
u = url(API + "tasks", method="POST", auth=AUTH,
        json=[("content", tok(var("Repeat Item", prop="Title"))), ("due_string", "today")]); a.append(u)
k = getkey(out(u, "Contents of URL"), "id"); a.append(k)
boxed("NewIDBox", out(k, "Dictionary Value"))
g2 = b.If(var("NewIDBox"), NOT_CONTAINS, "||")
a.append(set_notes(var("Repeat Item"), tok(var("Repeat Item", prop="Notes"), " [td:", out(k, "Dictionary Value"), "]")))
b.Else(g2); b.EndIf(g2)
b.Else(g1); b.EndIf(g1)
b.Else(gL); b.EndIf(gL)
b.EndRepeat(g)

questions = [{"ActionIndex": TOKEN_ACTION_INDEX, "Category": "Parameter", "DefaultValue": "",
              "ParameterKey": "WFTextActionText",
              "Text": "Paste your Todoist API token (Todoist → Settings → Integrations → Developer)"}]
sys.stdout.buffer.write(workflow(a, questions))
