"""Probe 6: which titles land in the wrong list, and can Edit Reminder move a reminder."""
import sys
from wf import *

a = []
titles = ["P6 plain", "P6 straight ' apostrophe", "P6 curly \u2019 apostrophe", "P6 ampersand & sign"]
for t in titles:
    a.append(text(t))
    a.append(add_reminder(tok(out(a[-1], "Text")), "[probe6]", "Todoist"))
# literal-title variant
a.append(add_reminder("P6 literal \u2019 curly", "[probe6]", "Todoist"))
# move attempt: Edit Reminder -> List
f = find_reminders(("Notes", CONTAINS, {"String": "[probe6]"})); a.append(f)
g = U()
a.append(act("repeat.each", GroupingIdentifier=g, WFControlFlowMode=0, WFInput=att(out(f, "Reminders"))))
a.append(act("setters.reminders", WFInput=att(var("Repeat Item")), WFContentItemPropertyName="List",
             WFReminderContentItemList="Todoist"))
a.append(act("repeat.each", GroupingIdentifier=g, WFControlFlowMode=2))
a.append(output("probe6 done"))
sys.stdout.buffer.write(workflow(a))
