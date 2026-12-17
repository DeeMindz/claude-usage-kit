## Keep a rolling STATUS.md so no session ever has to re-explain the project

Every project has a short `STATUS.md` in its root (a hook creates a blank one in any new git project). It is the shared memory between sessions, compacts and restarts.

- **At the start of a session** read `STATUS.md` (a hook also shows it to you). Treat it as the current truth. Then read `CLAUDE.md` / `HANDOFF.md` if they exist.
- **After every finished task, decision or bug found**, update `STATUS.md` straight away with a small edit. Do not wait to be asked. Do not wait until the end: a session can end suddenly.
- **When a hook says USAGE WARNING or the context is large**, update `STATUS.md` fully FIRST, before doing anything else, then tell the user to run /compact or start a fresh session.
- Keep it under about 60 lines, plain words, newest facts at the top. Sections: `Now` (what is being worked on), `Done recently`, `Next`, `Decisions` (with why), `Open problems`, `Don't forget` (traps, rules the user gave, commands to run/test).
- Do not copy code into it. Point to files and commit hashes instead.
- Never put secrets, keys or passwords in it, and no emails, phone numbers or other personal details.
- `STATUS.md` is the rolling log. A `HANDOFF.md` is a one-off write-up and is not updated each task.
