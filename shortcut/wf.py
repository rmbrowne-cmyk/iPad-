"""Minimal builder for Apple Shortcuts (WFWorkflow) plists."""
import plistlib
import uuid

OBJ = "\ufffc"

# If-condition codes
IS, IS_NOT, CONTAINS, NOT_CONTAINS, HAS_VALUE, NO_VALUE = 4, 5, 99, 999, 100, 101


def U():
    return str(uuid.uuid4()).upper()


def var(name, prop=None, key=None):
    v = {"Type": "Variable", "VariableName": name}
    ag = []
    if prop:
        ag.append({"Type": "WFPropertyVariableAggrandizement", "PropertyName": prop})
    if key:
        ag.append({"Type": "WFDictionaryValueVariableAggrandizement", "DictionaryKey": key})
    if ag:
        v["Aggrandizements"] = ag
    return v


def out(action, name):
    return {"Type": "ActionOutput", "OutputUUID": action["WFWorkflowActionParameters"]["UUID"], "OutputName": name}


def att(v):
    return {"Value": v, "WFSerializationType": "WFTextTokenAttachment"}


def tok(*parts):
    """Text with embedded variables: parts are str or variable dicts."""
    s, attach = "", {}
    for p in parts:
        if isinstance(p, str):
            s += p
        else:
            attach["{%d, 1}" % _ulen(s)] = p
            s += OBJ
    if not attach:
        return s
    return {"Value": {"string": s, "attachmentsByRange": attach}, "WFSerializationType": "WFTextTokenString"}


def _ulen(s):
    return len(s.encode("utf-16-le")) // 2


def act(ident, **params):
    params.setdefault("UUID", U())
    return {"WFWorkflowActionIdentifier": "is.workflow.actions." + ident, "WFWorkflowActionParameters": params}


def text(*parts):
    return act("gettext", WFTextActionText=tok(*parts))


def setvar(name, v):
    return act("setvariable", WFVariableName=name, WFInput=att(v))


def addvar(name, v):
    return act("appendvariable", WFVariableName=name, WFInput=att(v))


def getkey(v, key):
    return act("getvalueforkey", WFInput=att(v), WFGetDictionaryValueType="Value", WFDictionaryKey=key)


def headers(auth):
    return {"Value": {"WFDictionaryFieldValueItems": [
        {"WFItemType": 0, "WFKey": tok("Authorization"), "WFValue": auth}]},
        "WFSerializationType": "WFDictionaryFieldValue"}


def url(u, method="GET", auth=None, json=None):
    p = dict(WFURL=u, WFHTTPMethod=method)
    if auth is not None:
        p["ShowHeaders"] = True
        p["WFHTTPHeaders"] = headers(auth)
    if json:
        p["WFHTTPBodyType"] = "JSON"
        p["WFJSONValues"] = {"Value": {"WFDictionaryFieldValueItems": [
            {"WFItemType": 0, "WFKey": tok(k), "WFValue": v} for k, v in json]},
            "WFSerializationType": "WFDictionaryFieldValue"}
    return act("downloadurl", **p)


def combine(v, sep="New Lines", custom=None):
    p = dict(text=att(v), WFTextSeparator=sep)
    if custom is not None:
        p["WFTextCustomSeparator"] = custom
    return act("text.combine", **p)


def match(pattern, v):
    return act("text.match", WFMatchTextPattern=pattern, text=tok(v))


def group(v, index=1):
    return act("text.match.getgroup", matches=att(v), WFGetGroupType="Group At Index", WFGroupIndex=index)


def notify(*parts):
    return act("notification", WFNotificationActionBody=tok(*parts))


def stop():
    return act("exit")


def output(*parts):
    return act("output", WFOutput=tok(*parts), WFNoOutputSurfaceBehavior="Do Nothing")


def find_reminders(*filters):
    """filters: (property, operator, valuesdict)."""
    return act("filter.reminders", WFContentItemFilter={
        "Value": {"WFActionParameterFilterPrefix": 1, "WFContentPredicateBoundedDate": False,
                  "WFActionParameterFilterTemplates": [
                      {"Operator": op, "Property": prop, "Removable": True, "Values": dict(vals, Unit=4)}
                      for prop, op, vals in filters]},
        "WFSerializationType": "WFContentPredicateTableTemplate"})


def add_reminder(title, notes, list_name):
    return act("addnewreminder", WFCalendarItemTitle=title, WFCalendarItemNotes=notes,
               WFCalendarItemCalendar=list_name)


def set_notes(reminder_var, notes):
    return act("setters.reminders", WFInput=att(reminder_var), WFContentItemPropertyName="Notes",
               WFReminderContentItemNotes=notes)


def set_completed(reminder_var):
    return act("setters.reminders", WFInput=att(reminder_var), WFContentItemPropertyName="Is Completed",
               WFReminderContentItemIsCompleted=True)


class Block:
    """Control-flow helper: emits start/middle/end actions sharing a GroupingIdentifier."""

    def __init__(self, actions):
        self.a = actions

    def If(self, v, cond, value=None):
        g = U()
        p = dict(GroupingIdentifier=g, WFControlFlowMode=0, WFCondition=cond,
                 WFInput={"Type": "Variable", "Variable": att(v)})
        if value is not None:
            p["WFConditionalActionString"] = value
        self.a.append(act("conditional", **p))
        return g

    def Else(self, g):
        self.a.append(act("conditional", GroupingIdentifier=g, WFControlFlowMode=1))

    def EndIf(self, g):
        self.a.append(act("conditional", GroupingIdentifier=g, WFControlFlowMode=2))

    def Repeat(self, v):
        g = U()
        self.a.append(act("repeat.each", GroupingIdentifier=g, WFControlFlowMode=0, WFInput=att(v)))
        return g

    def EndRepeat(self, g):
        self.a.append(act("repeat.each", GroupingIdentifier=g, WFControlFlowMode=2))


def workflow(actions, questions=None):
    return plistlib.dumps({
        "WFWorkflowActions": actions,
        "WFWorkflowClientVersion": "2607.0.2",
        "WFWorkflowMinimumClientVersion": 900,
        "WFWorkflowMinimumClientVersionString": "900",
        "WFWorkflowIcon": {"WFWorkflowIconStartColor": 463140863, "WFWorkflowIconGlyphNumber": 59511},
        "WFWorkflowImportQuestions": questions or [],
        "WFWorkflowInputContentItemClasses": [],
        "WFWorkflowOutputContentItemClasses": [],
        "WFWorkflowTypes": [],
        "WFQuickActionSurfaces": [],
        "WFWorkflowHasShortcutInputVariables": False,
    }, fmt=plistlib.FMT_XML)


def set_list(reminder_var, list_name):
    return act("setters.reminders", WFInput=att(reminder_var), WFContentItemPropertyName="List",
               WFReminderContentItemList=list_name)
