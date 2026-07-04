"""Launcher for the cc40528-rebased worktree (Claude Code CLI provider test).

Runs the Hermes CLI from THIS directory's code instead of the installed
checkout, so the claude-cli provider is available. Usage:

    python hermes_cc.py -p acp-test chat          # interactive chat
    python hermes_cc.py -p acp-test -z "prompt"   # one-shot
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from hermes_cli.main import main

main()
