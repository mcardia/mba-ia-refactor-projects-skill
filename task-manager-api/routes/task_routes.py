from flask import Blueprint, jsonify

from controllers import report_controller, task_controller
from middlewares.auth import require_admin, require_session
from routes import serializers

task_bp = Blueprint('tasks', __name__)


@task_bp.route('/tasks', methods=['GET'])
@require_session
def get_tasks():
    return jsonify(serializers.task_list(task_controller.list_tasks())), 200


@task_bp.route('/tasks/<int:task_id>', methods=['GET'])
@require_session
def get_task(task_id):
    return jsonify(serializers.task_detail(task_controller.get_task(task_id))), 200


@task_bp.route('/tasks', methods=['POST'])
def create_task():
    return jsonify(task_controller.create_task().to_dict()), 201


@task_bp.route('/tasks/<int:task_id>', methods=['PUT'])
@require_session
def update_task(task_id):
    return jsonify(task_controller.update_task(task_id).to_dict()), 200


@task_bp.route('/tasks/<int:task_id>', methods=['DELETE'])
@require_admin
def delete_task(task_id):
    task_controller.delete_task(task_id)
    return jsonify({'message': 'Task deletada com sucesso'}), 200


@task_bp.route('/tasks/search', methods=['GET'])
@require_session
def search_tasks():
    return jsonify([task.to_dict() for task in task_controller.search_tasks()]), 200


@task_bp.route('/tasks/stats', methods=['GET'])
def task_stats():
    return jsonify(report_controller.task_stats()), 200
