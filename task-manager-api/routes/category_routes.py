from flask import Blueprint, jsonify

from controllers import category_controller
from middlewares.auth import require_admin, require_session
from routes import serializers

category_bp = Blueprint('categories', __name__)


@category_bp.route('/categories', methods=['GET'])
def get_categories():
    return jsonify(serializers.category_list(category_controller.list_categories())), 200


@category_bp.route('/categories', methods=['POST'])
def create_category():
    return jsonify(category_controller.create_category().to_dict()), 201


@category_bp.route('/categories/<int:category_id>', methods=['PUT'])
@require_session
def update_category(category_id):
    return jsonify(category_controller.update_category(category_id).to_dict()), 200


@category_bp.route('/categories/<int:category_id>', methods=['DELETE'])
@require_admin
def delete_category(category_id):
    category_controller.delete_category(category_id)
    return jsonify({'message': 'Categoria deletada'}), 200
