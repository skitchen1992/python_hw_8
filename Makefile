.PHONY: run start dev install stop format check-format

# Установка зависимостей
install:
	poetry install

# Остановка сервера
stop:
	@echo "Остановка сервера на порту 8000..."
	@lsof -ti:8000 | xargs kill -9 2>/dev/null || echo "Сервер не запущен"

# Запуск сервера (автоматически останавливает старый процесс)
run: stop
	@echo "Запуск сервера..."
	poetry run uvicorn src.main:app --reload

# Алиас для run
start: run
dev: run

# Форматирование кода с помощью Black
format:
	@echo "Форматирование кода..."
	poetry run black src/ tests/

# Проверка форматирования без изменений
check-format:
	@echo "Проверка форматирования..."
	poetry run black --check src/ tests/

