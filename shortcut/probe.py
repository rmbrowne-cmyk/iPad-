"""Probe shortcut: checks each risky action format on a real device."""
import sys
from wf import *

a = []
b = Block(a)

# 1. Add reminder to the Todoist list
a.append(add_reminder("Sync probe (safe to delete)", "[td:PROBE123]", "Todoist"))

# 2. Find it by Notes + Is Completed filters
f = find_reminders(("Notes", CONTAINS, {"String": "[td:PROBE"}), ("Is Completed", IS, {"Bool": False}))
a.append(f)
a.append(setvar("Open", out(f, "Reminders")))
c = act("count", Input=att(var("Open")))
a.append(c)
a.append(setvar("OpenCount", out(c, "Count")))

# 3. Read tag, edit notes, tick off
g = b.Repeat(var("Open"))
m = match(r"\[td:([A-Za-z0-9_-]+)\]", var("Repeat Item", prop="Notes"))
a.append(m)
gr = group(out(m, "Matches"))
a.append(gr)
a.append(setvar("RID", out(gr, "Text")))
a.append(set_notes(var("Repeat Item"), tok(var("Repeat Item", prop="Notes"), " [done]")))
a.append(set_completed(var("Repeat Item")))
b.EndRepeat(g)

# 4. Find again: completed + [done]
f2 = find_reminders(("Notes", CONTAINS, {"String": "[td:PROBE"}), ("Notes", CONTAINS, {"String": "[done]"}),
                    ("Is Completed", IS, {"Bool": True}))
a.append(f2)
c2 = act("count", Input=att(out(f2, "Reminders")))
a.append(c2)
a.append(setvar("DoneCount", out(c2, "Count")))

# 5. List name of a reminder (used for the Apple -> Todoist step)
f3 = find_reminders(("Notes", CONTAINS, {"String": "[td:PROBE"}))
a.append(f3)
a.append(setvar("Any", out(f3, "Reminders")))
a.append(text(var("Any", prop="List")))
a.append(setvar("ListName", out(a[-1], "Text")))

# 6. If conditions + Todoist call without a token (expect an auth error, not "results")
a.append(text("Bearer x"))
a.append(setvar("Auth", out(a[-1], "Text")))
u = url("https://api.todoist.com/api/v1/tasks?limit=1", auth=tok(var("Auth")))
a.append(u)
t = text(out(u, "Contents of URL"))
a.append(t)
a.append(setvar("Resp", out(t, "Text")))
a.append(text("no"))
a.append(setvar("HasResults", out(a[-1], "Text")))
gi = b.If(var("Resp"), CONTAINS, "results")
a.append(text("yes"))
a.append(setvar("HasResults", out(a[-1], "Text")))
b.Else(gi)
b.EndIf(gi)
a.append(text("no"))
a.append(setvar("RIDOK", out(a[-1], "Text")))
gj = b.If(var("RID"), HAS_VALUE)
a.append(text("yes"))
a.append(setvar("RIDOK", out(a[-1], "Text")))
b.Else(gj)
b.EndIf(gj)

a.append(output("open=", var("OpenCount"), " done=", var("DoneCount"), " rid=", var("RID"),
                " ridok=", var("RIDOK"), " list=", var("ListName"), " results=", var("HasResults"),
                " resp=", var("Resp")))

sys.stdout.buffer.write(workflow(a))
