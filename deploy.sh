#!/usr/bin/env bash
set -euo pipefail

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

PROJECT_NAME="Real Estate Agency (Containerized)"
ENV_FILE=".env"

echo -e "${GREEN}=== Запуск розгортання: ${PROJECT_NAME} ===${NC}"

if ! command -v docker &> /dev/null; then
    echo -e "${RED}[ПОМИЛКА] Docker не встановлено або не запущено.${NC}"
    exit 1
fi

if ! docker compose version &> /dev/null; then
    echo -e "${RED}[ПОМИЛКА] Плагін 'docker compose' недоступний.${NC}"
    exit 1
fi

if ! docker info &> /dev/null; then
    echo -e "${RED}[ПОМИЛКА] Демон Docker не відповідає.${NC}"
    exit 1
fi

if [ ! -f "$ENV_FILE" ]; then
    echo -e "${YELLOW}[ІНФО] Файл .env не знайдено. Створюємо з .env.example...${NC}"
    cp .env.example "$ENV_FILE"
fi

set -a
source "$ENV_FILE"
set +a

echo -e "${YELLOW}[КРОК 1/4] Зупинка попередніх екземплярів контейнерів...${NC}"
docker compose down --remove-orphans

echo -e "${YELLOW}[КРОК 2/4] Збірка Docker-образу додатку...${NC}"
docker compose build --pull

echo -e "${YELLOW}[КРОК 3/4] Запуск мультиконтейнерного середовища...${NC}"
docker compose up -d

echo -e "${YELLOW}[КРОК 4/4] Перевірка доступності API...${NC}"
MAX_RETRIES=15
COUNT=0
API_URL="http://localhost:${API_PORT:-8000}/health"

until curl -sf "$API_URL" > /dev/null; do
    COUNT=$((COUNT + 1))
    if [ "$COUNT" -ge "$MAX_RETRIES" ]; then
        echo -e "${RED}[ПОМИЛКА] Додаток не відповів за відведений час. Останні логи:${NC}"
        docker compose logs --tail=25 api
        exit 1
    fi
    sleep 2
done

echo -e "${GREEN}=== Розгортання успішно завершено! ===${NC}"
docker compose ps
echo ""
echo -e "Swagger UI (API документація): ${GREEN}http://localhost:${API_PORT:-8000}/docs${NC}"
echo -e "pgAdmin 4 (Управління БД):     ${GREEN}http://localhost:${PGADMIN_PORT:-5050}${NC}"
echo -e "Облікові дані pgAdmin:         ${YELLOW}${PGADMIN_EMAIL} / ${PGADMIN_PASSWORD}${NC}"