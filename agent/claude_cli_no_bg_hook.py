"""PreToolUse hook: deny backgrounded Bash calls in Hermes claude-cli turns.

The Hermes bridge runs Claude Code as one subprocess per conversation turn —
any background task is killed the moment the turn's reply ends, and its
completion notification never arrives. Models repeatedly rationalize their
way past prompt-level warnings (a fast task that finishes within the turn
DOES notify, which looks like proof that backgrounding works). This hook
makes the rule physical: exit code 2 blocks the call and the stderr text is
fed back to the model.

Wired by ClaudeCliRunner via --settings (inline JSON); reads the standard
hook payload from stdin.
"""
import json
import sys


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0  # malformed payload — never block on our own bug

    tool_input = payload.get("tool_input") or {}
    if tool_input.get("run_in_background"):
        sys.stderr.write(
            "DENIED: background tasks are forbidden in this runtime. You run "
            "as one subprocess per conversation turn - every background task "
            "is killed when your reply ends and its notification never "
            "arrives. Re-run this exact command in the FOREGROUND and wait "
            "for it; turns may run up to 60 minutes. If it cannot finish "
            "within the turn, report that and stop instead."
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
