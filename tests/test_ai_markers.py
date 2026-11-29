from ghx.ai_markers import detect


def test_claude_code_footer():
    m = detect("alice", "User", "fix/thing", "Summary\n\n🤖 Generated with [Claude Code](https://claude.com/claude-code)")
    assert m.is_ai and m.agent == "claude" and m.kind == "text"


def test_claude_coauthor_trailer():
    m = detect(None, None, None, "fix bug\n\nCo-Authored-By: Claude Opus 4 <noreply@anthropic.com>")
    assert m.is_ai and m.agent == "claude"


def test_copilot_agent_author():
    m = detect("Copilot", "Bot", "copilot/fix-123", "")
    assert m.is_ai and m.agent == "copilot" and m.kind == "author"


def test_codex_branch():
    m = detect("bob", "User", "codex/add-tests", "")
    assert m.is_ai and m.agent == "codex" and m.kind == "branch"


def test_aider_author_name():
    assert detect(None, None, None, "msg", "Jane Doe (aider)").agent == "aider"


def test_dependabot_is_automation_not_ai():
    m = detect("dependabot", "Bot", "dependabot/npm_and_yarn/x-1.2", "Bumps x")
    assert not m.is_ai and m.is_automation


def test_human_pr():
    m = detect("carol", "User", "feature/login", "Adds login page. Claude mentioned in docs.")
    assert not m.is_ai and not m.is_automation


def test_mirror_bot_counts_as_human_work():
    m = detect("copybara-service", "Bot", "exported_pr_123", "Imported from internal")
    assert not m.is_ai and not m.is_automation


def test_autoroller_is_automation():
    m = detect("engine-flutter-autoroll", "User", "roll", "")
    assert m.is_automation and not m.is_ai
    assert detect("miss-islington", "User", "backport", "").is_automation
