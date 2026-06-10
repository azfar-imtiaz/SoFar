#!/bin/bash

BASE_URL="http://localhost:8000/api/v1"
QUERY="A Game of Thrones"
POLL_INTERVAL=5

echo "=== Step 1: Searching for '$QUERY' ==="
SEARCH_RESPONSE=$(curl -s "$BASE_URL/books/search?q=${QUERY// /+}")
echo $SEARCH_RESPONSE | python3 -m json.tool

BOOK_ID=$(echo $SEARCH_RESPONSE | python3 -c "import sys, json; print(json.load(sys.stdin)['results'][0]['id'])")
echo ""
echo "=== Using book ID: $BOOK_ID ==="

echo ""
echo "=== Step 2: Selecting book ==="
curl -s "$BASE_URL/books/$BOOK_ID" | python3 -m json.tool

echo ""
echo "=== Step 3: Triggering vectorization ==="
curl -s -X POST "$BASE_URL/books/$BOOK_ID/vectorize" | python3 -m json.tool

echo ""
echo "=== Step 4: Polling status ==="
while true; do
    STATUS_RESPONSE=$(curl -s "$BASE_URL/books/$BOOK_ID/status")
    STATUS=$(echo $STATUS_RESPONSE | python3 -c "import sys, json; print(json.load(sys.stdin)['status'])")
    echo "[$(date +%H:%M:%S)] Status: $STATUS"

    if [ "$STATUS" = "complete" ]; then
        echo ""
        echo "=== Vectorization complete ==="
        echo $STATUS_RESPONSE | python3 -m json.tool
        break
    elif [ "$STATUS" = "failed" ]; then
        echo ""
        echo "=== Vectorization failed ==="
        echo $STATUS_RESPONSE | python3 -m json.tool
        break
    fi

    sleep $POLL_INTERVAL
done