"""
RESTful API endpoints for managing tasks.
"""

from flask import Blueprint, jsonify, request, abort
from database import init_db
from services import TaskService, TaskNotFoundError
from datetime import datetime


init_db()

bp = Blueprint("routes", __name__)
service = TaskService()


def format_date(input_string):
    if input_string is None or input_string == "":
        return None

    try:
        return datetime.strptime(input_string, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        abort(400, "Invalid date format for deadline; expected YYYY-MM-DD")


@bp.route("/tasks", methods=["GET"])
def list_tasks():
    tasks = service.get_all_tasks()
    return jsonify([t.to_dict() for t in tasks])


@bp.route("/tasks/<int:task_id>", methods=["GET"])
def get_task(task_id):
    try:
        task = service.get_task(task_id)
    except TaskNotFoundError:
        abort(404)

    return jsonify(task.to_dict())


@bp.route("/tasks", methods=["POST"])
def create_task():
    data = request.get_json()

    if not data or "title" not in data:
        abort(400, "Missing field: title")

    deadline = format_date(data.get("deadline"))

    task = service.create_task(
        title=data["title"],
        deadline=deadline,
        completed=data.get("completed", False),
    )

    return jsonify(task.to_dict()), 201


@bp.route("/tasks/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    data = request.get_json()

    if not isinstance(data, dict):
        abort(400, "Invalid request body")

    deadline = format_date(data.get("deadline"))

    try:
        task = service.update_task(
            task_id,
            title=data.get("title"),
            deadline=deadline,
            completed=data.get("completed"),
            update_deadline="deadline" in data,
        )
    except TaskNotFoundError:
        abort(404)

    return jsonify(task.to_dict())


@bp.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    try:
        service.delete_task(task_id)
    except TaskNotFoundError:
        abort(404)

    return "", 204