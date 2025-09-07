# Deliverable 1 — Report Template

## 1. Overview
Briefly describe the shell’s scope for D1 (builtins, external exec, foreground/background, job control).

## 2. OS Concepts Mapped
- **Process creation**: `fork()` + `exec()` (Python `os.fork`, `os.execvp`).
- **Process groups & terminal control**: `setpgrp`, `tcsetpgrp` for foreground jobs.
- **Waiting & reaping**: `waitpid` with `WNOHANG` for background jobs.
- **Signals**: SIGINT (Ctrl-C) and SIGTSTP (Ctrl-Z) forwarded to foreground process group.

## 3. Design & Implementation
- Command parsing via `shlex`.
- Builtins implemented in-process (no `exec`), external commands via fork+exec.
- Background detection with trailing `&`.
- Job table tracks `{job_id, pid, pgid, command, status}`.
- `jobs`, `fg`, `bg` manipulate/inspect jobs.

## 4. Error Handling
- Parsing errors handled (unterminated quotes).
- Builtins validate arguments and print friendly messages.
- External `exec` errors captured via a pipe from child to parent and printed like a real shell (`cmd: not found`, etc.).
- Unknown commands remain in the foreground/background path with error reporting.

## 5. Screenshots List (to include)
1. Running builtins (`pwd`, `cd`, `echo`, `clear`, `ls`, `cat`, `mkdir`, `rmdir`, `rm`, `touch`, `kill`).
2. Foreground execution of an external command (`sleep 1`).
3. Background execution (`sleep 5 &`), then `jobs`.
4. `fg %JOBID` and `bg %JOBID` in action (resume from stopped state if applicable).
5. Invalid command error (e.g., `foobarbaz`).
6. Attempt to `cat` a missing file and the corresponding error.
7. `kill` a PID (maybe your own background sleep).

## 6. Challenges & Improvements
- Terminal job control in Python across various terminals.
- Enhanced `ls` flags, piping, redirection (deferred to later deliverables).
- Robust parsing (quotes, escapes, variables) would be future work.
- Cross-platform behaviors (Windows) intentionally out of scope for D1.

## 7. How to Reproduce
- OS and Python version.
- Exact commands entered for the screenshots.
- Any environment notes (e.g., iTerm2 vs. Terminal, VSCode integrated terminal).

