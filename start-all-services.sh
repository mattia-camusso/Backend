#!/bin/bash

# Launch all microservices
# This script opens a new terminal tab for each service

BACKEND_DIR="/Users/matti/Documents/Progetti vari/Backend"

echo "🚀 Launching all microservices..."

# Function to run command in new terminal tab
run_in_new_tab() {
    local service_name=$1
    local port=$2
    local dir=$3
    
    osascript -e "tell application \"Terminal\"
        tell application \"System Events\" to keystroke \"t\" using {command down}
        delay 0.5
        do script \"cd '$dir' && echo '🟢 Starting $service_name on port $port...' && /opt/anaconda3/bin/uvicorn main:app --reload --port $port\" in front window
    end tell"
}

# Start micro-access first (API Gateway + Auth on port 8000)
run_in_new_tab "micro-access (Gateway+Auth)" 8000 "$BACKEND_DIR/micro-access"
sleep 1

# Start other microservices
run_in_new_tab "micro-users" 8001 "$BACKEND_DIR/micro-users"
sleep 1

run_in_new_tab "micro-products" 8002 "$BACKEND_DIR/micro-products"
sleep 1

run_in_new_tab "micro-machines" 8003 "$BACKEND_DIR/micro-machines"
sleep 1

run_in_new_tab "micro-demand" 8004 "$BACKEND_DIR/micro-demand"

echo ""
echo "✅ All services starting in separate Terminal tabs!"
echo ""
echo "Services:"
echo "  - micro-access:   http://localhost:8000 ⭐ (API Gateway + Auth - Use this for all API calls)"
echo "  - micro-users:    http://localhost:8001"
echo "  - micro-products: http://localhost:8002"
echo "  - micro-machines: http://localhost:8003"
echo "  - micro-demand:   http://localhost:8004"
echo ""
echo "To stop all services: Close all Terminal tabs or press Ctrl+C in each"
echo "Redis is already running as a background service"
