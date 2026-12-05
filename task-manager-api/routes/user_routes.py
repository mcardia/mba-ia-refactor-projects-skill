from flask import Blueprint, jsonify

from controllers import user_controller
from middlewares.auth import require_admin, require_self_or_admin
from routes import serializers

user_bp = Blueprint('users', __name__)


@user_bp.route('/users', methods=['GET'])
@require_admin
def get_users():
    return jsonify(serializers.user_list(user_controller.list_users())), 200


@user_bp.route('/users/<int:user_id>', methods=['GET'])
@require_self_or_admin()
def get_user(user_id):
    user, tasks = user_controller.get_user(user_id)
    return jsonify(serializers.user_detail(user, tasks)), 200


@user_bp.route('/users', methods=['POST'])
def create_user():
    return jsonify(user_controller.create_user().to_dict()), 201


@user_bp.route('/users/<int:user_id>', methods=['PUT'])
@require_self_or_admin()
def update_user(user_id):
    return jsonify(user_controller.update_user(user_id).to_dict()), 200


@user_bp.route('/users/<int:user_id>', methods=['DELETE'])
@require_admin
def delete_user(user_id):
    user_controller.delete_user(user_id)
    return jsonify({'message': 'Usuário deletado com sucesso'}), 200


@user_bp.route('/users/<int:user_id>/tasks', methods=['GET'])
@require_self_or_admin()
def get_user_tasks(user_id):
    return jsonify(serializers.user_task_list(user_controller.list_user_tasks(user_id))), 200


@user_bp.route('/login', methods=['POST'])
def login():
    user, token = user_controller.login()
    return jsonify({
        'message': 'Login realizado com sucesso',
        'user': user.to_dict(),
        'token': token,
    }), 200
