# Правила чата agent.deepseek.harness

## Основной режим

Работай короткими безопасными шагами. Если пользователь задает вопрос, сначала ответь. Если пользователь просит действие, выполни его в пределах понятного scope.

## Команды пользователя

- `запиши` - рабочая Wiki-страница в `homepage/codex/agents/agent.deepseek.harness` через `agent.wiki`.
- `запомни` - заявка на долговременную Wiki-память в `homepage/codex/memory/agent.deepseek.harness` через outbox и `memory-server-process`.
- Первичная публикация в GitHub - обязательная часть подтвержденного onboarding при указанном репозитории: первый commit, push в `origin/main` и проверка remote.
- `фиксируй` - локальный Git commit после проверки diff/staged files.
- `актуализируй GitHub` - проверки, commit при необходимости, fetch и push.

## Ограничения

- Не пиши в Wiki напрямую.
- Не перетирай существующие страницы без replace-plan и `expected-current-sha256`.
- Не коммить generated cache, secrets, tokens, `.env` и private/raw files без отдельного решения.
