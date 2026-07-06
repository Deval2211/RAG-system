#!/bin/bash

# RAG Assistant Startup Script
# This script starts both backend and frontend

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

PROJECT_DIR="/home/deval/Projects/RAG"
VENV_PATH="/home/deval/Projects/venv"
BACKEND_PORT=8000
FRONTEND_PORT=8501

echo -e "${YELLOW}Starting RAG Assistant...${NC}"

# Kill any existing processes on the ports
echo -e "${YELLOW}Cleaning up existing processes...${NC}"
fuser -k $BACKEND_PORT/tcp 2>/dev/null || true
fuser -k $FRONTEND_PORT/tcp 2>/dev/null || true
sleep 2

# Navigate to project directory
cd $PROJECT_DIR

# Check if .env exists
if [ ! -f ".env" ]; then
    echo -e "${RED}Error: .env file not found. Please create it from .env.example${NC}"
    exit 1
fi

# Start backend
echo -e "${GREEN}Starting backend on port $BACKEND_PORT...${NC}"
$VENV_PATH/bin/uvicorn backend.main:app --host 0.0.0.0 --port $BACKEND_PORT --reload > /tmp/rag_backend.log 2>&1 &
BACKEND_PID=$!
echo $BACKEND_PID > /tmp/rag_backend.pid
echo -e "${GREEN}Backend started (PID: $BACKEND_PID)${NC}"

# Wait for backend to be ready
echo -e "${YELLOW}Waiting for backend to be ready...${NC}"
for i in {1..30}; do
    if curl -s http://localhost:$BACKEND_PORT/docs > /dev/null 2>&1; then
        echo -e "${GREEN}Backend is ready!${NC}"
        break
    fi
    if [ $i -eq 30 ]; then
        echo -e "${RED}Backend failed to start. Check /tmp/rag_backend.log${NC}"
        exit 1
    fi
    sleep 1
done

# Start frontend
echo -e "${GREEN}Starting frontend on port $FRONTEND_PORT...${NC}"
$VENV_PATH/bin/streamlit run frontend/app.py --server.port $FRONTEND_PORT --server.headless true > /tmp/rag_frontend.log 2>&1 &
FRONTEND_PID=$!
echo $FRONTEND_PID > /tmp/rag_frontend.pid
echo -e "${GREEN}Frontend started (PID: $FRONTEND_PID)${NC}"

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}RAG Assistant is running!${NC}"
echo -e "${GREEN}========================================${NC}"
echo -e "Frontend: ${YELLOW}http://localhost:$FRONTEND_PORT${NC}"
echo -e "Backend:  ${YELLOW}http://localhost:$BACKEND_PORT/docs${NC}"
echo ""
echo -e "Logs:"
echo -e "  Backend:  /tmp/rag_backend.log"
echo -e "  Frontend: /tmp/rag_frontend.log"
echo ""
echo -e "To stop, press ${YELLOW}Ctrl+C${NC}"

# Trap Ctrl+C and clean up
cleanup() {
    echo -e "\n${YELLOW}Stopping RAG Assistant...${NC}"
    kill $BACKEND_PID $FRONTEND_PID 2>/dev/null
    fuser -k $BACKEND_PORT/tcp 2>/dev/null || true
    fuser -k $FRONTEND_PORT/tcp 2>/dev/null || true
    rm -f /tmp/rag_backend.pid /tmp/rag_frontend.pid
    echo -e "${GREEN}Stopped.${NC}"
    exit 0
}

trap cleanup SIGINT SIGTERM

# Keep script alive
wait $BACKEND_PID $FRONTEND_PID
