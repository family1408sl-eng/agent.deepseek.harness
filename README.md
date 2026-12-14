# agent.deepseek.harness

Архитектор и администратор DeepSeek Harness

Назначение: независимая резервная среда для агентов Codex на базе DeepSeek Harness, с переносимыми рабочими процессами, общей памятью и независимым запуском.

Среда выполнения: `local`. Глобальная роль Codex: `gpt-6.2-sol / high`. Открой корень проекта в Codex или вызови `agent.deepseek.harness` как субагента. Harness, навигатор и интеграции пока не настроены.

Проверка checkout: `python scripts/check_agent_startup.py --agent-id agent.deepseek.harness`. С установленным CLI добавь `--native`. Настройку доверенного шлюза смотри в `ARCHITECTURE.md`.

Стартовые правила смотри в:

- `SKILL.md`
- `AGENTS.md`
- `PROJECT_BRIEF.md`
- `ARCHITECTURE.md`
- `docs/CHAT_GUIDE.md`
- `docs/AGENT_MEMORY_WORKFLOW.md`
- `docs/WIKI_LOCAL_SOURCE_WORKFLOW.md`
- `docs/STRUCTURED_MEMORY_WORKFLOW.md`
- `docs/AGENT_LIBRARY_WORKFLOW.md`
- `docs/ARCHITECT_RULES.md`
- `configs/memory_consistency_rules.json`
- `configs/memory_libraries.json`
- `configs/structured_memory.json`
- `configs/wiki_source_pointers.json`
- `scripts/audit_memory_consistency.py`
- `scripts/publish_memory_rule.py`
- `scripts/publish_structured_memory_page.py`
