# Custom Unix-like Shell — Deliverable 1

This project implements a basic shell with built-in commands, foreground/background execution, and simple job control.

## Features
- Built-in commands: `cd`, `pwd`, `exit`, `echo`, `clear`, `ls`, `cat`, `mkdir`, `rmdir`, `rm`, `touch`, `kill`
- External command execution
- Foreground (`cmd`) and background (`cmd &`) execution
- Job control: `jobs`, `fg %JOBID`, `bg %JOBID`
- Signal handling for `Ctrl-C` (SIGINT) and `Ctrl-Z` (SIGTSTP)

> **Note:** Full terminal job control (tcsetpgrp, Ctrl-Z) requires a real TTY (macOS/Linux). On some IDEs/terminals these APIs may be limited.

## Requirements
- Python 3.9+
- POSIX system (macOS or Linux)

## Run
```bash
cd custom_shell_d1
python3 myshell.py
```

## Examples
```
mysh:/tmp$ pwd
/tmp
mysh:/tmp$ echo hello world
hello world
mysh:/tmp$ sleep 5 &
[1] 12345 started in background
mysh:/tmp$ jobs
[1] 12345 Running  sleep 5
mysh:/tmp$ fg %1
# waits until job finishes
mysh:/tmp$ touch demo.txt
mysh:/tmp$ ls
demo.txt
mysh:/tmp$ cat demo.txt
# (empty)
mysh:/tmp$ kill 12345
mysh:/tmp$ exit
```

## Known Limitations
- No piping (`|`) or redirection (`>`, `<`) in D1 (not required).
- `Ctrl-Z` stop/resume behavior depends on the terminal; on some terminals, only `bg`/`fg` will work.
- The `ls` implementation is a minimal Python directory listing (no flags). Use external `/bin/ls` by typing `\ls` to bypass the builtin if desired.
