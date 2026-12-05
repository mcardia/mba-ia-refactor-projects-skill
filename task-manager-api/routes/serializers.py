"""Response shapes (view layer). Entity fields come from the models' to_dict()."""
from utils.time import utc_now


def task_detail(task, now=None):
    data = task.to_dict()
    data['overdue'] = task.is_overdue(now or utc_now())
    return data


def task_list_item(task, now):
    data = task_detail(task, now)
    data['user_name'] = task.user.name if task.user else None
    data['category_name'] = task.category.name if task.category else None
    return data


def task_list(tasks):
    now = utc_now()
    return [task_list_item(task, now) for task in tasks]


def user_task_list(tasks):
    now = utc_now()
    return [{
        'id': task.id,
        'title': task.title,
        'description': task.description,
        'status': task.status,
        'priority': task.priority,
        'created_at': str(task.created_at),
        'due_date': str(task.due_date) if task.due_date else None,
        'overdue': task.is_overdue(now),
    } for task in tasks]


def user_list(users_with_counts):
    return [{
        'id': user.id,
        'name': user.name,
        'email': user.email,
        'role': user.role,
        'active': user.active,
        'created_at': str(user.created_at),
        'task_count': task_count,
    } for user, task_count in users_with_counts]


def user_detail(user, tasks):
    data = user.to_dict()
    data['tasks'] = [task.to_dict() for task in tasks]
    return data


def category_list(categories_with_counts):
    return [dict(category.to_dict(), task_count=task_count)
            for category, task_count in categories_with_counts]
