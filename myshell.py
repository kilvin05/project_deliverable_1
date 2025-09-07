#!/usr/bin/env python3
"""
Custom Unix-like Shell (Deliverable 1)
Author: Your Name
OS Course Project — Basic Shell + Process Management & Job Control

Tested on: macOS/Linux (POSIX). Requires Python 3.9+.
"""
import os
import sys
import shlex
import signal
import termios
import tty
import fcntl
from dataclasses import dataclass, field
from typing import Dict, Optional, List

# --------------------------- Job Data Model ---------------------------

@dataclass
class Job:
    job_id: int
    pid: int
    pgid: int
    command: str
    status: str = field(default="Running")  # Running | Stopped | Done

# --------------------------- Shell State -----------------------------

class ShellState:
    def __init__(self):
        self.jobs: Dict[int, Job] = {}
        self.job_seq: int = 1
        self.fg_pgid: Optional[int] = None
        self.shell_pgid = os.getpgrp()
        self.stdin_fd = sys.stdin.fileno()
        self.stdout_fd = sys.stdout.fileno()
        # Save original terminal attrs
        self.orig_term_attrs = termios.tcgetattr(self.stdin_fd)

    def next_job_id(self) -> int:
        jid = self.job_seq
        self.job_seq += 1
        return jid

STATE = ShellState()

# --------------------------- Utilities -------------------------------

def give_terminal_to(pgid: int):
    """Give the controlling terminal to the specified process group."""
    try:
        fcntl.ioctl(STATE.stdin_fd, termios.TIOCSPGRP, pgid)
    except Exception:
        # Some environments (e.g., non-tty) won't support this
        pass

def restore_terminal_to_shell():
    """Return terminal control back to the shell."""
    try:
        fcntl.ioctl(STATE.stdin_fd, termios.TIOCSPGRP, STATE.shell_pgid)
        termios.tcsetattr(STATE.stdin_fd, termios.TCSADRAIN, STATE.orig_term_attrs)
    except Exception:
        pass

def mark_job_done(pid: int):
    for jid, job in list(STATE.jobs.items()):
        if job.pid == pid:
            job.status = "Done"
            return

def reap_children(nonblock=True):
    """Reap finished background children to avoid zombies."""
    flags = os.WNOHANG if nonblock else 0
    try:
        while True:
            pid, status = os.waitpid(-1, flags)
            if pid == 0:
                break
            mark_job_done(pid)
    except ChildProcessError:
        pass

# --------------------------- Signal Handling -------------------------

def sigint_handler(signum, frame):
    """Ctrl-C: forward to foreground process group if any."""
    if STATE.fg_pgid:
        try:
            os.killpg(STATE.fg_pgid, signal.SIGINT)
        except ProcessLookupError:
            pass

def sigtstp_handler(signum, frame):
    """Ctrl-Z: stop the foreground process group."""
    if STATE.fg_pgid:
        try:
            os.killpg(STATE.fg_pgid, signal.SIGTSTP)
        except ProcessLookupError:
            pass

signal.signal(signal.SIGINT, sigint_handler)
signal.signal(signal.SIGTSTP, sigtstp_handler)

# --------------------------- Builtins --------------------------------

def builtin_cd(args: List[str]):
    target = args[1] if len(args) > 1 else os.path.expanduser("~")
    try:
        os.chdir(target)
    except Exception as e:
        print(f"cd: {e}")

def builtin_pwd(args: List[str]):
    print(os.getcwd())

def builtin_exit(args: List[str]):
    # Clean up any running jobs
    for jid, job in list(STATE.jobs.items()):
        try:
            os.killpg(job.pgid, signal.SIGTERM)
        except Exception:
            pass
    restore_terminal_to_shell()
    sys.exit(0)

def builtin_echo(args: List[str]):
    print(" ".join(args[1:]))

def builtin_clear(args: List[str]):
    # ANSI clear
    print("\033[2J\033[H", end="")

def builtin_ls(args: List[str]):
    # Minimal Python-based ls (no options). Falls back to os.listdir.
    path = args[1] if len(args) > 1 else "."
    try:
        entries = sorted(os.listdir(path))
        print("  ".join(entries))
    except Exception as e:
        print(f"ls: {e}")

def builtin_cat(args: List[str]):
    if len(args) < 2:
        print("cat: missing filename")
        return
    for fname in args[1:]:
        try:
            with open(fname, "r", encoding="utf-8", errors="replace") as f:
                sys.stdout.write(f.read())
        except Exception as e:
            print(f"cat: {fname}: {e}")

def builtin_mkdir(args: List[str]):
    if len(args) < 2:
        print("mkdir: missing directory")
        return
    try:
        os.mkdir(args[1])
    except Exception as e:
        print(f"mkdir: {e}")

def builtin_rmdir(args: List[str]):
    if len(args) < 2:
        print("rmdir: missing directory")
        return
    try:
        os.rmdir(args[1])
    except Exception as e:
        print(f"rmdir: {e}")

def builtin_rm(args: List[str]):
    if len(args) < 2:
        print("rm: missing filename")
        return
    try:
        os.remove(args[1])
    except Exception as e:
        print(f"rm: {e}")

def builtin_touch(args: List[str]):
    if len(args) < 2:
        print("touch: missing filename")
        return
    fname = args[1]
    try:
        with open(fname, "a"):
            os.utime(fname, None)
    except Exception as e:
        print(f"touch: {e}")

def builtin_kill(args: List[str]):
    if len(args) < 2:
        print("kill: missing pid")
        return
    try:
        pid = int(args[1])
        os.kill(pid, signal.SIGTERM)
    except Exception as e:
        print(f"kill: {e}")

def builtin_jobs(args: List[str]):
    reap_children(nonblock=True)
    for jid, job in sorted(STATE.jobs.items()):
        print(f"[{jid}] {job.pid} {job.status}\t{job.command}")

def find_job(job_id_str: str) -> Optional[Job]:
    try:
        if job_id_str.startswith("%"):
            job_id = int(job_id_str[1:])
        else:
            job_id = int(job_id_str)
    except ValueError:
        return None
    return STATE.jobs.get(job_id)

def builtin_fg(args: List[str]):
    if len(args) < 2:
        print("fg: usage: fg %job_id")
        return
    job = find_job(args[1])
    if not job:
        print("fg: job not found")
        return
    # Bring to foreground
    try:
        give_terminal_to(job.pgid)
        STATE.fg_pgid = job.pgid
        job.status = "Running"
        _, _ = os.waitpid(job.pid, 0)
    except ChildProcessError:
        pass
    finally:
        STATE.fg_pgid = None
        restore_terminal_to_shell()
        # If finished, mark done
        mark_job_done(job.pid)

def builtin_bg(args: List[str]):
    if len(args) < 2:
        print("bg: usage: bg %job_id")
        return
    job = find_job(args[1])
    if not job:
        print("bg: job not found")
        return
    try:
        os.killpg(job.pgid, signal.SIGCONT)
        job.status = "Running"
        print(f"[{job.job_id}] {job.pid} continued in background")
    except Exception as e:
        print(f"bg: {e}")

BUILTINS = {
    "cd": builtin_cd,
    "pwd": builtin_pwd,
    "exit": builtin_exit,
    "echo": builtin_echo,
    "clear": builtin_clear,
    "ls": builtin_ls,
    "cat": builtin_cat,
    "mkdir": builtin_mkdir,
    "rmdir": builtin_rmdir,
    "rm": builtin_rm,
    "touch": builtin_touch,
    "kill": builtin_kill,
    "jobs": builtin_jobs,
    "fg": builtin_fg,
    "bg": builtin_bg,
}

# --------------------------- Execution -------------------------------

def launch_external(cmd_args: List[str], background: bool, raw_cmd: str):
    """Launch an external program using fork+exec with job control."""
    # Create pipes to report exec failures to parent
    r_fd, w_fd = os.pipe()
    pid = os.fork()
    if pid == 0:
        # Child
        try:
            os.setpgrp()  # new process group
            # If foreground, give control to this pgid
            if not background:
                try:
                    give_terminal_to(os.getpgrp())
                except Exception:
                    pass
            # Close read end, set FD_CLOEXEC for write end to detect exec success
            os.close(r_fd)
            fcntl.fcntl(w_fd, fcntl.F_SETFD, fcntl.FD_CLOEXEC)
            # Exec
            os.execvp(cmd_args[0], cmd_args)
        except Exception as e:
            # Write error to parent and exit
            os.write(w_fd, str(e).encode())
            os._exit(1)
    else:
        # Parent
        os.close(w_fd)
        pgid = pid
        # Create job
        jid = STATE.next_job_id()
        job = Job(job_id=jid, pid=pid, pgid=pgid, command=raw_cmd, status="Running")
        STATE.jobs[jid] = job

        # Check if exec succeeded
        try:
            err = os.read(r_fd, 4096)
        finally:
            os.close(r_fd)
        if err:
            # exec failed
            print(f"{cmd_args[0]}: {err.decode().strip()}")
            # Reap child
            _, _ = os.waitpid(pid, 0)
            job.status = "Done"
            return

        if background:
            print(f"[{jid}] {pid} started in background")
        else:
            # Foreground: wait
            try:
                STATE.fg_pgid = pgid
                give_terminal_to(pgid)
                _, _ = os.waitpid(pid, 0)
            except KeyboardInterrupt:
                pass
            finally:
                STATE.fg_pgid = None
                restore_terminal_to_shell()
                mark_job_done(pid)

def execute_command(line: str):
    line = line.strip()
    if not line:
        return
    background = False
    if line.endswith("&"):
        background = True
        line = line[:-1].rstrip()

    try:
        args = shlex.split(line)
    except ValueError as e:
        print(f"Parse error: {e}")
        return

    if not args:
        return

    # Built-in?
    if args[0] in BUILTINS:
        BUILTINS[args[0]](args)
        return

    # External
    launch_external(args, background=background, raw_cmd=line)

def main():
    # Ensure shell has control of terminal
    try:
        STATE.shell_pgid = os.getpgrp()
        give_terminal_to(STATE.shell_pgid)
    except Exception:
        pass

    while True:
        try:
            reap_children(nonblock=True)
            cwd = os.getcwd()
            inp = input(f"mysh:{cwd}$ ")
            execute_command(inp)
        except EOFError:
            print()
            builtin_exit(["exit"])
        except KeyboardInterrupt:
            # New prompt on Ctrl-C
            print()
            continue
        except Exception as e:
            print(f"Shell error: {e}")

if __name__ == "__main__":
    main()
