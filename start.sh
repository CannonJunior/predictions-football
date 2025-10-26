#!/bin/bash
# Football Predictions Application Startup Script
# Checks for processes on port 7474, kills them, and starts the server

PORT=7474
SERVER_SCRIPT="server.py"

echo "========================================"
echo "Football Predictions Application"
echo "Starting server on port ${PORT}"
echo "========================================"
echo ""

# Check if port 7474 is in use
echo "Checking if port ${PORT} is already in use..."
PID=$(lsof -ti:${PORT})

if [ -n "$PID" ]; then
    echo "Found process(es) using port ${PORT}: PID ${PID}"
    echo "Killing process(es)..."
    kill -9 $PID
    sleep 1

    # Verify the process was killed
    if lsof -ti:${PORT} > /dev/null 2>&1; then
        echo "ERROR: Failed to kill process on port ${PORT}"
        echo "Please manually stop the process and try again."
        exit 1
    else
        echo "✓ Successfully killed process on port ${PORT}"
    fi
else
    echo "✓ Port ${PORT} is available"
fi

echo ""
echo "Starting Football Predictions server..."
echo "----------------------------------------"
echo ""

# Start the server using uv
uv run ${SERVER_SCRIPT}
