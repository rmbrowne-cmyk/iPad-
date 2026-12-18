# Todoist Today ↔ Apple Reminders

One Apple Shortcut, **Sync Todoist**, keeps your Todoist day and Apple Reminders in step.

| You do this | It happens automatically |
|---|---|
| Add a Todoist task due **today**, or one is **overdue** (any project) | It appears in the Apple Reminders list **Todoist** |
| Complete it in **Todoist** | It's ticked off in Apple |
| Complete it in **Apple** | It's completed in Todoist |
| Move it to another day in Todoist without completing it | It **stays** in Apple until it's completed |
| Add a reminder to the Apple **Todoist** list | It's added to the Todoist **Inbox**, due today |

**Build time:** about 25 minutes.

---

## 1. Before you start

1. **Todoist token:** Todoist → Settings → Integrations → Developer → copy the **API token**. Treat it like a password.
2. **Apple list:** in Reminders, create a list called **Todoist**.
3. **One device runs the sync.** Build the Shortcut on your iPad (it appears on the iPhone too, through iCloud). Set up the automations (section 5) on **that device only**. If two devices run it at the same time, you can get duplicates.

## 2. How it works

- Every synced reminder carries a tag in its Notes, such as `[td:6Jf8VQXxpwv56VQ7]`, linking it to its Todoist task. Don't delete the tag.
- Once both sides are done, `[done]` is added after the tag, and the item is finished with.
- If Todoist can't be reached, the run stops and you get a notification. Nothing is ticked off by mistake.

---

## 3. Build the Shortcut

Open **Shortcuts** → **+** → name it **Sync Todoist**. Add the actions below in order.

- Indented lines go *inside* the Repeat / If above them.
- Shortcuts adds **Otherwise** and **End If** itself whenever you add an **If**. Put actions into the slots it gives you.
- `Name` means a variable: tap the field and pick it from the variables bar.
- *Repeat Item* → **Notes** means: tap *Repeat Item* and choose its **Notes** property.
- Wherever a step says list **Todoist**, choose it from the picker.

### Setup

1. **Text** → paste your Todoist token → **Set Variable** `Token`.

### A — Read today's Todoist tasks

2. **Get Contents of URL**
   - URL: `https://api.todoist.com/api/v1/tasks/filter?query=today%20%7C%20overdue&limit=200`
   - Method **GET** · Header `Authorization` = `Bearer ` `Token` (with a space after *Bearer*)
   - → **Set Variable** `Today`.
3. **Text** → insert `Today` → **If** *Text* **does not contain** `results`
   - **Show Notification** "Todoist sync failed (token or connection)".
   - **Stop This Shortcut**.
4. **Get Dictionary Value** → `results` in `Today` → **Set Variable** `TDTasks`.
5. **Repeat with Each** item in `TDTasks`
   - **Get Dictionary Value** → `id` in *Repeat Item* → **Add to Variable** `TodayIDs`.
6. **Combine Text** `TodayIDs` with **New Lines** → **Set Variable** `TodayIDText`.

### Gather the synced reminders

7. **Find Reminders** → List is **Todoist**, **Is Not Completed**, Notes contains `[td:` → **Set Variable** `Open`.
8. **Find Reminders** → List is **Todoist**, **Is Completed**, Notes contains `[td:`, Notes does not contain `[done]` → **Set Variable** `Ticked`.
9. **Get Details of Reminders** → **Notes** of `Open` → **Combine Text** (New Lines) → **Set Variable** `OpenNotes`.
10. **Get Details of Reminders** → **Notes** of `Ticked` → **Combine Text** (New Lines) → **Set Variable** `TickedNotes`.
11. **Text** → `OpenNotes` *(new line)* `TickedNotes` → **Set Variable** `LinkedText`.
12. **Match Text** `\[td:([A-Za-z0-9_-]+)\]` in `LinkedText` → **Repeat with Each** match
    - **Get Group from Matched Text** (Group At Index **1**) in *Repeat Item* → **Add to Variable** `LinkedIDs`.

### Check those tasks in Todoist

13. **If** `LinkedIDs` **has any value**
    - **Combine Text** `LinkedIDs` with **Custom** `,` → **Set Variable** `IDsCSV`.
    - **Get Contents of URL** → `https://api.todoist.com/api/v1/tasks?ids=` `IDsCSV` `&limit=200` · **GET** · same `Authorization` header → **Set Variable** `Status`.
    - **Text** → insert `Status` → **If** *Text* **does not contain** `results`
      - **Show Notification** "Todoist sync failed (token or connection)" → **Stop This Shortcut**.
    - **Get Dictionary Value** → `results` in `Status` → **Repeat with Each**
      - **Get Dictionary Value** → `id` in *Repeat Item* → **Add to Variable** `ActiveIDs`.
14. **Combine Text** `ActiveIDs` (New Lines) → **Set Variable** `ActiveText`.
15. **Get Contents of URL** → `https://api.todoist.com/api/v1/tasks/filter?query=recurring&limit=200` · **GET** · same `Authorization` header → **Get Dictionary Value** → `results` → **Repeat with Each**
    - **Get Dictionary Value** → `id` in *Repeat Item* → **Add to Variable** `RecurringIDs`.
16. **Combine Text** `RecurringIDs` (New Lines) → **Set Variable** `RecurringText`.

### B — New in Todoist → Apple

17. **Repeat with Each** item in `TDTasks`
    - **Get Dictionary Value** → `id` in *Repeat Item* → **Set Variable** `TID`.
    - **If** `LinkedText` **does not contain** `[td:` `TID` `]`
      - **Get Dictionary Value** → `content` in *Repeat Item*.
      - **Add New Reminder** → title *Dictionary Value*, list **Todoist**, notes `[td:` `TID` `]`.

### C — Done in Todoist → tick off in Apple

18. **Repeat with Each** reminder in `Open`
    - **Match Text** `\[td:([A-Za-z0-9_-]+)\]` in *Repeat Item* → **Notes** → **Get Group from Matched Text** (Group At Index **1**) → **Set Variable** `RID`.
    - **If** `RID` **has any value** *(everything below sits inside this If)*
      - **Text** `no` → **Set Variable** `Tick`.
      - **If** `ActiveText` **does not contain** `RID` → **Text** `yes` → **Set Variable** `Tick`. *(Completed or deleted in Todoist.)*
      - **If** `RecurringText` **contains** `RID`
        - **If** `TodayIDText` **does not contain** `RID` → **Text** `yes` → **Set Variable** `Tick`. *(A repeating task you completed: it has moved on to its next date.)*
      - **If** `Tick` **is** `yes`
        - **Edit Reminder** → *Repeat Item* → **Is Completed** → **On**.
        - **Edit Reminder** → *Repeat Item* → **Notes** → its **Notes** + ` [done]`.

### D — Done in Apple → complete in Todoist

19. **Repeat with Each** reminder in `Ticked`
    - **Match Text** `\[td:([A-Za-z0-9_-]+)\]` in *Repeat Item* → **Notes** → **Get Group from Matched Text** (Group At Index **1**) → **Set Variable** `RID`.
    - **If** `RID` **has any value** *(everything below sits inside this If)*
      - **If** `ActiveText` **contains** `RID` ← *the "outer" If*
        - **Get Contents of URL** → `https://api.todoist.com/api/v1/tasks/` `RID` `/close` · **POST** · same `Authorization` header.
        - **Text** → insert *Contents of URL* → **If** *Text* **does not contain** `error`
          - **Edit Reminder** → *Repeat Item* → **Notes** → its **Notes** + ` [done]`.
          - *(Leave this inner Otherwise **empty**: a failed close is retried on the next run.)*
      - **Otherwise** of the **outer** If *(already finished or deleted in Todoist)*
        - **Edit Reminder** → *Repeat Item* → **Notes** → its **Notes** + ` [done]`.

### E — New in Apple → Todoist Inbox

20. **Find Reminders** → List is **Todoist**, **Is Not Completed**. Add no Notes filter.
21. **Repeat with Each** reminder
    - **If** *Repeat Item* → **Notes** **does not contain** `[td:`
      - **Get Contents of URL** → `https://api.todoist.com/api/v1/tasks` · **POST** · same `Authorization` header · Request Body **JSON**:
        - `content` (Text) = *Repeat Item* → **Title**
        - `due_string` (Text) = `today`
      - **Get Dictionary Value** → `id` → **Set Variable** `NewID`.
      - **If** `NewID` **has any value**
        - **Edit Reminder** → *Repeat Item* → **Notes** → its **Notes** + ` [td:` `NewID` `]`.

---

## 4. First run and test (5 minutes)

1. On the device that will run the automations, tap **▶︎**. Whenever you're asked, tap **Always Allow**: for Reminders, for *api.todoist.com*, and for sharing reminder details with Todoist (tests 4 and 5 ask for this). If you skip this, the automations stop silently at the prompt.
2. **Todoist → Apple:** your today and overdue tasks appear in the **Todoist** list.
3. **Complete in Todoist:** tick one off in Todoist, run again, and it's ticked off in Apple.
4. **Complete in Apple:** tick one off in Apple and run again. It should be completed in Todoist, and its Notes should end with `[done]`.
5. **Apple → Todoist:** add a reminder to the **Todoist** list and run again. It appears in the Todoist Inbox, due today.
6. **Repeating task (Todoist):** complete one in Todoist and run again. It's ticked off in Apple, and it comes back on its next due date.
7. **Repeating task (Apple):** tick one off in Apple, then run **twice**. In Todoist it should have moved on by **one** occurrence only.

If any check fails, note the step number and send it to me.

## 5. Make it automatic

Shortcuts → **Automation** → **+** → **New Automation**. On each one, choose **Run Immediately** and turn **Notify When Run** off.

| Trigger | Setting |
|---|---|
| App | **Todoist** → *Is Opened* |
| App | **Reminders** → *Is Opened* |
| Time of Day | 06:30 (your day is ready when you wake) |
| Time of Day | 12:00 |
| Time of Day | 18:00 |

Action for each: **Run Shortcut** → *Sync Todoist*.

Add a task in Todoist, switch to Reminders, and it's there within seconds.

---

## 6. Good to know

- **To remove an item,** complete or delete it in **Todoist**. If you delete it in Apple, it comes back while the task is still due.
- **Only the title** carries across. Due times, notes and later edits stay in Todoist.
- **A repeating task moved to another day** without being completed is treated as done in Apple. It returns when it's next due.
- **A repeating task due several times in one day** (for example every 3 hours) stays in Apple after you complete it in Todoist, because it's due again today. Leave it there. It is ticked off once its last time today is done.
- **If you ever see a duplicate,** delete the extra one in Apple.
- **Limit:** up to 200 tasks due today or overdue, and up to 200 repeating tasks.
- **Token:** it is stored inside the Shortcut. Don't share the Shortcut. If the token changes, update step 1.
