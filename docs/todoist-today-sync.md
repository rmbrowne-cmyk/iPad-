# Todoist Today ↔ Apple Reminders

**Dr Roy Browne** MD, FRCPsych, MCPsychI

One Apple Shortcut, **Sync Todoist**, keeps your Todoist day and Apple Reminders in step. It was built, signed and tested on your MacBook Air on 18-12-2026 and reaches the iPad through iCloud.

**When it runs:** whenever you open Todoist or Reminders on the iPad, and at 06:30, 12:00 and 18:00. To run it at any other time, tap **Sync Todoist** in the Shortcuts app.

| You do this | It happens automatically |
|---|---|
| A Todoist task is due **today** or **overdue** (any project) | It appears in the Apple Reminders list **Todoist** |
| You complete it in **Todoist** | It's ticked off in Apple |
| You tick it off in **Apple** | It's completed in Todoist |
| You move it to another day in Todoist | It **stays** in Apple until it's completed |
| You add a reminder to the Apple **Todoist** list | It's added to the Todoist **Inbox**, due today |
| You delete it in Todoist | It's ticked off in Apple |

---

## 1. Install (already done on your Mac)

The signed Shortcut is in Finder → **Documents → Claude Files → Apps → Todoist Sync → Sync Todoist.shortcut**. To install it again, for example after a new Todoist token:

1. In Todoist, open **Settings → Integrations → Developer** and click **Copy API token**. The direct link is https://app.todoist.com/app/settings/integrations/developer
2. On the Mac, double-click **Sync Todoist.shortcut**.
3. In the **Add Shortcut** window, **paste** the token with **⌘ V**. Don't type it: the Mac may capitalise the first letter.
4. Click **Add Shortcut**. If it asks, choose **Replace**. If you get a second copy (**Sync Todoist 1**), delete the old **Sync Todoist** and rename the new one to exactly **Sync Todoist**.
5. On the iPad, tap **Sync Todoist** once and allow any access it asks for. Then open each automation from section 2 and check it still runs **Sync Todoist**. If it shows a missing shortcut, tap it and choose **Sync Todoist** again.

Treat the token like a password. It's stored inside the Shortcut, so don't share the Shortcut with anyone.

## 2. Set up the iPad (one time, about 5 minutes)

1. Open **Shortcuts** on the iPad and check that **Sync Todoist** is there. iCloud brings it across from the Mac.
2. Tap **Sync Todoist** once. Whenever it asks for access to **Reminders**, **api.todoist.com** or reminder details, allow it (**Always Allow**, **Allow Full Access** or **OK**, depending on the prompt). If you skip this, the automations stop silently at those prompts.
3. **App automation (one, for both apps):**
   1. Tap **Automation** at the bottom → **+** (top right) → **New Automation**.
   2. Tap **App**, then **Choose**, tick **Todoist** and **Reminders**, and tap **Done**.
   3. Make sure **Is Opened** is ticked and **Is Closed** is not.
   4. Choose **Run Immediately** and turn **Notify When Run** off.
   5. Tap **Next**, tap **Sync Todoist** in the list, and tap **Done**.
4. **Time automations (three: 06:30, 12:00 and 18:00):**
   1. Tap **+** → **New Automation** → **Time of Day**.
   2. Set the time, and check that **Repeat** is **Daily**.
   3. Choose **Run Immediately** and turn **Notify When Run** off.
   4. Tap **Next**, tap **Sync Todoist**, and tap **Done**.
   5. Repeat for the other two times.
5. You should now see four automations listed: one for the apps and three for the times.

Set up the automations on the **iPad only**. If two devices run the sync at the same moment, they can create duplicates.

When you add a task in Todoist and then switch to Reminders, it's there within seconds.

---

## 3. Good to know

- **To remove an item,** complete or delete it in **Todoist**. If you delete it in Apple, it comes back while the task is still due.
- **Only the title** carries across. Due times and notes stay in Todoist, and later title changes aren't copied in either direction.
- **Keep the Apple list named exactly Todoist.** Don't rename or delete it.
- **Repeating tasks:** each tick completes one occurrence. Ticking one in Apple moves the task on by exactly one occurrence, however many times the sync runs. The next occurrence appears when it's due.
- **A repeating task moved to another day** without being completed is ticked off in Apple. It returns when it's next due.
- **A repeating task due several times in one day** stays in Apple until its last time that day is done.
- **Each reminder carries a tag** in its Notes, such as `[td:abc123…]`, and `[done]` once it's finished. Don't edit the tags.
- **If Todoist can't be reached or the token is wrong,** the run stops with the notification "Todoist sync stopped: Todoist could not be reached or the token is wrong." Nothing is changed, and the next run tries again.
- **If one item fails to sync,** for example completing a task or sending a new reminder, there's no notification. That item is simply retried on the next run.
- **Limits:** up to 200 each of tasks due today or overdue, repeating tasks, and synced reminders still open in Apple. Beyond that, the run stops with the notification "Todoist sync stopped: more than 200 tasks to check."
- **If you see a duplicate,** delete the extra one in Apple.

## 4. Test results (18-12-2026, MacBook Air)

| Test | Result |
|---|---|
| Today and overdue tasks appear in Apple | Pass |
| Titles with apostrophes land in the Todoist list | Pass (after fix) |
| A second run makes no duplicates | Pass |
| Completed in Todoist → ticked off in Apple | Pass |
| Ticked off in Apple → completed in Todoist | Pass |
| New reminder in Apple → Todoist Inbox, due today | Pass |
| Deleted in Todoist → ticked off in Apple | Pass |
| Repeating task ticked off in Apple, then two runs | Pass: moved on exactly one day |

## 5. For maintenance

- **Source:** the Shortcut is generated by `shortcut/build.py` (with `shortcut/wf.py`) in this repository. A copy is in `Apps/Todoist Sync/src/` on the Mac.
- **Rebuild** (in Terminal on the Mac, inside `Apps/Todoist Sync/src/`):
  1. `python3 build.py > sync-unsigned.shortcut`
  2. `shortcuts sign --mode anyone --input sync-unsigned.shortcut --output "Sync Todoist.shortcut"`
  3. Install as in section 1.
- **Shortcuts behaviours found on the device:**
  - An **If** whose input is empty stops the whole run, so every checked value is wrapped in `|` markers.
  - **Add New Reminder** sometimes files titles with apostrophes in the default list, so a step moves synced reminders back into **Todoist**.
- **Todoist API v1 endpoints used:**
  - `GET /tasks/filter` (`today | overdue`, `recurring`)
  - `GET /tasks?ids=` (deleted and completed tasks are left out of the reply)
  - `POST /tasks/{id}/close`
  - `POST /tasks`

<sub>Confidential</sub>
