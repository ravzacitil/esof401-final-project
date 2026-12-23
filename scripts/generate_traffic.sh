#!/usr/bin/env bash
# Sends normal requests, some errors and a few slow requests to the API,
# so that metrics, logs and alerts have data to show.
URL=${1:-http://localhost:8000}
ROUNDS=${2:-50}

# Stop early with a clear message if the API is not running
if ! curl -fs -o /dev/null "$URL/health"; then
  echo "The API is not reachable at $URL. Start it first with: docker compose up -d --build"
  exit 1
fi

for i in $(seq 1 "$ROUNDS"); do
  curl -s -o /dev/null "$URL/health"
  curl -s -o /dev/null -X POST "$URL/todos" -H 'Content-Type: application/json' \
       -d "{\"title\": \"Task $i\"}"
  curl -s -o /dev/null "$URL/todos"
  curl -s -o /dev/null -X DELETE "$URL/todos/$i"            # success
  # Errors: delete a to-do that does not exist (404) and send an empty title (422)
  if (( i % 5 == 0 )); then
    curl -s -o /dev/null -X DELETE "$URL/todos/999999"
    curl -s -o /dev/null -X POST "$URL/todos" -H 'Content-Type: application/json' -d '{"title": ""}'
  fi
  # Slow request every 10 rounds
  if (( i % 10 == 0 )); then
    curl -s -o /dev/null "$URL/todos?slow=true"
  fi
  sleep 0.2
done
echo "Traffic generated: $ROUNDS rounds sent to $URL"
