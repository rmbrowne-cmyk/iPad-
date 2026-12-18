"""Probe: verifies the Shortcuts behaviours the sync depends on.

Finding from earlier probes: an If whose input is empty fails the whole run
("Please choose a value for each parameter"), so every checked value is wrapped
in marker characters and is never empty.
"""
import sys
from wf import *

a = []
b = Block(a)
R = []


def sv(name, action, output_name):
    a.append(action)
    a.append(setvar(name, out(action, output_name)))


def check(label, v, cond, value=None):
    g = b.If(v, cond, value)
    sv(label, text("Y"), "Text")
    b.Else(g)
    sv(label, text("N"), "Text")
    b.EndIf(g)
    R.extend([" " + label + "=", var(label)])


sv("Tok", text(""), "Text")  # import question target (index 0)

# 1. Unset variable inside text, wrapped in markers -> "||"
sv("Box", text("|", var("NeverSet"), "|"), "Text")
check("unsetBoxEmpty", var("Box"), CONTAINS, "||")                       # expect Y

# 2. JSON null inside text -> "||"
d = text('{"next_cursor":null,"results":[]}'); a.append(d)
k = getkey(out(d, "Text"), "next_cursor"); a.append(k)
sv("Cur", text("|", out(k, "Dictionary Value"), "|"), "Text")
check("nullBoxEmpty", var("Cur"), CONTAINS, "||")                        # expect Y

# 3. Repeat over an empty JSON list
r = getkey(out(d, "Text"), "results"); a.append(r)
g = b.Repeat(out(r, "Dictionary Value"))
sv("Inside1", text("ran"), "Text")
b.EndRepeat(g)
R.extend([" emptyJsonRepeat=done"])

# 4. Repeat over an empty Find Reminders result
f0 = find_reminders(("Notes", CONTAINS, {"String": "[no-such-tag-xyz]"})); a.append(f0)
g = b.Repeat(out(f0, "Reminders"))
sv("Inside2", text("ran"), "Text")
b.EndRepeat(g)
R.extend([" emptyFindRepeat=done"])

# 5. Find Reminders with "does not contain"
f = find_reminders(("Notes", CONTAINS, {"String": "[td:PROBE"}), ("Notes", NOT_CONTAINS, {"String": "[done]"}))
a.append(f)
c = act("count", Input=att(out(f, "Reminders"))); a.append(c)
R.extend([" notDoneCount=", out(c, "Count")])                            # expect 0

# 6. Variable inside the If comparison + NOT_CONTAINS
sv("Hay", text("|a\n6Jf8VQX\n[td:6Jf8VQX]|"), "Text")
sv("Needle", text("6Jf8VQX"), "Text")
check("varContains", var("Hay"), CONTAINS, tok("[td:", var("Needle"), "]"))   # expect Y
check("notContains", var("Hay"), NOT_CONTAINS, "ZZZ")                    # expect Y

# 7. Accumulating IDs in text, and Combine with a custom separator
sv("Acc", text("|"), "Text")
sv("Acc", text(var("Acc"), "\n", "id1"), "Text")
sv("Acc", text(var("Acc"), "\n", "id2"), "Text")
sv("Two", text("p\nq"), "Text")
sp = act("text.split", text=att(var("Two")), WFTextSeparator="New Lines"); a.append(sp)
cb = combine(out(sp, "Split Text"), "Custom", ","); a.append(cb)
R.extend([" acc=", var("Acc"), " csv=", out(cb, "Combined Text")])

# 8. List property check, wrapped
f2 = find_reminders(("Notes", CONTAINS, {"String": "[td:PROBE"})); a.append(f2)
g = b.Repeat(out(f2, "Reminders"))
sv("LB", text("|", var("Repeat Item", prop="List"), "|"), "Text")
check("listIsTodoist", var("LB"), CONTAINS, "|Todoist|")                  # expect Y
b.EndRepeat(g)

R.extend([" token=", var("Tok")])
a.append(output("probe5", *R))
a.append(stop())
a.append(output("AFTER-STOP-SHOULD-NOT-SHOW"))

q = [{"ActionIndex": 0, "Category": "Parameter", "DefaultValue": "", "ParameterKey": "WFTextActionText",
      "Text": "Probe 5: type the word hello"}]
sys.stdout.buffer.write(workflow(a, q))
