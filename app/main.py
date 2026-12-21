"""Small to-do list API used to demonstrate deployment and observability.

Endpoints:
  GET    /health          -> application status
  GET    /todos           -> list all to-dos
  POST   /todos           -> create a to-do
  DELETE /todos/{todo_id} -> delete a to-do
  GET    /metrics         -> Prometheus metrics
"""
import random
import time

from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field

from app.logging_config import STUDENT_ID, STUDENT_NAME, setup_logging

logger = setup_logging()
app = FastAPI(title=f"To-Do API - {STUDENT_NAME} ({STUDENT_ID})", version="1.0.0")
START_TIME = time.time()

# ---------------------------------------------------------------- metrics
REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total number of HTTP requests",
    ["method", "path", "status"],
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "path"],
)
TODOS_CREATED = Counter("todos_created_total", "Number of to-dos created")


@app.middleware("http")
async def observe_requests(request: Request, call_next):
    """Measure every request: count, duration and one log line."""
    start = time.perf_counter()
    # Use the route template (/todos/{todo_id}) instead of the real URL,
    # otherwise every id would create a new metric series.
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("unhandled error", extra={"fields": {"path": request.url.path}})
        raise
    route = request.scope.get("route")
    path = route.path if route else "unmatched"
    duration = time.perf_counter() - start

    if path != "/metrics":
        REQUEST_COUNT.labels(request.method, path, response.status_code).inc()
        REQUEST_LATENCY.labels(request.method, path).observe(duration)
        # 5xx -> error, 4xx -> warning, everything else -> info
        level = "error" if response.status_code >= 500 else (
            "warning" if response.status_code >= 400 else "info")
        getattr(logger, level)(
            "request handled",
            extra={"fields": {
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": round(duration * 1000, 2),
            }},
        )
    return response


# ---------------------------------------------------------------- data
class TodoIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)


class Todo(TodoIn):
    id: int
    done: bool = False


todos: dict[int, Todo] = {}
next_id = 1


# ---------------------------------------------------------------- endpoints
@app.get("/health")
def health():
    return {
        "status": "ok",
        "uptime_seconds": round(time.time() - START_TIME, 1),
        "todo_count": len(todos),
    }


@app.get("/todos")
def list_todos(slow: bool = False):
    # ?slow=true simulates a slow database call, to see it on the latency panel.
    if slow:
        delay = random.uniform(1.0, 2.5)
        logger.warning("slow request simulated", extra={"fields": {"delay_s": round(delay, 2)}})
        time.sleep(delay)
    return list(todos.values())


@app.post("/todos", status_code=201)
def create_todo(item: TodoIn):
    global next_id
    todo = Todo(id=next_id, title=item.title)
    todos[todo.id] = todo
    next_id += 1
    TODOS_CREATED.inc()
    logger.info("todo created", extra={"fields": {"todo_id": todo.id}})
    return todo


@app.delete("/todos/{todo_id}", status_code=204)
def delete_todo(todo_id: int):
    if todo_id not in todos:
        logger.error("todo not found", extra={"fields": {"todo_id": todo_id}})
        raise HTTPException(status_code=404, detail="To-do not found")
    del todos[todo_id]
    logger.info("todo deleted", extra={"fields": {"todo_id": todo_id}})
    return Response(status_code=204)


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
