"""Probe 2: verifies the remaining Shortcuts behaviours the sync depends on."""
import sys
from wf import *

a = []
b = Block(a)
R = []  # result fragments


def sv(name, action, output_name):
    a.append(action)
    a.append(setvar(name, out(action, output_name)))


def check(label, v, cond, value=None):
    """Sets variable label to Y if the If branch runs, N if Otherwise runs."""
    g = b.If(v, cond, value)
    sv(label, text("Y"), "Text")
    b.Else(g)
    sv(label, text("N"), "Text")
    b.EndIf(g)
    R.extend([" " + label + "=", var(label)])


sv("Tok", text(""), "Text")  # import question target (index 0)
sv("Hay", text("a\n6Jf8VQX\n[td:6Jf8VQX]"), "Text")
sv("Needle", text("6Jf8VQX"), "Text")
sv("Miss", text("ZZZ999"), "Text")
e = text('{"a":1}'); a.append(e)
sv("Empty", getkey(out(e, "Text"), "zzz"), "Dictionary Value")

check("varContains", var("Hay"), CONTAINS, tok("[td:", var("Needle"), "]"))   # expect Y
check("varContainsMiss", var("Hay"), CONTAINS, tok(var("Miss")))             # expect N
check("notContains", var("Hay"), NOT_CONTAINS, tok(var("Miss")))             # expect Y
check("emptyContains", var("Empty"), CONTAINS, "error")                      # expect N
check("isText", var("Needle"), IS, "6Jf8VQX")                               # expect Y

m = match(tok(r"\[td:", var("Needle"), r"\]"), var("Hay")); a.append(m)
check("varPattern", out(m, "Matches"), HAS_VALUE)                           # expect Y

sv("CSV", combine(var("Hay"), "Custom", ","), "Combined Text")
R.extend([" csv=", var("CSV")])

d = text('{"next_cursor":null,"results":[]}')
a.append(d)
k = getkey(out(d, "Text"), "next_cursor"); a.append(k)
check("nullHasValue", out(k, "Dictionary Value"), HAS_VALUE)                # expect N

# Find Reminders with "does not contain" + a List filter check via property
f = find_reminders(("Notes", CONTAINS, {"String": "[td:PROBE"}), ("Notes", NOT_CONTAINS, {"String": "[done]"}))
a.append(f)
c = act("count", Input=att(out(f, "Reminders"))); a.append(c)
R.extend([" notDoneCount=", out(c, "Count")])                                # expect 0
f2 = find_reminders(("Notes", CONTAINS, {"String": "[td:PROBE"}), ("Is Completed", IS, {"Bool": True}))
a.append(f2)
check("listContains", out(f2, "Reminders"), HAS_VALUE)
sv("L", text(out(f2, "Reminders")), "Text")
g = b.Repeat(out(f2, "Reminders"))
gi = b.If(var("Repeat Item", prop="List"), CONTAINS, "Todoist")
sv("ListOK", text("Y"), "Text")
b.Else(gi); b.EndIf(gi)
b.EndRepeat(g)
R.extend([" listCheck=", var("ListOK"), " token=", var("Tok")])

a.append(output("probe2", *R))
a.append(stop())
a.append(output("AFTER-STOP-SHOULD-NOT-SHOW"))

q = [{"ActionIndex": 0, "Category": "Parameter", "DefaultValue": "", "ParameterKey": "WFTextActionText",
      "Text": "Probe 4: type the word hello"}]
sys.stdout.buffer.write(workflow(a, q))
