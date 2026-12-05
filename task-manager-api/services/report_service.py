"""Aggregated views over tasks, users and categories (stats and reports)."""
from datetime import timedelta

from config.constants import (HIGH_PRIORITY_MAX, PRIORITY_LABELS, RECENT_ACTIVITY_DAYS,
                              STATUS_CANCELLED, STATUS_DONE, STATUS_IN_PROGRESS, STATUS_PENDING)
from models.category import Category
from models.task import Task
from models.user import User
from utils.time import utc_now


def completion_rate(done, total):
    return round((done / total) * 100, 2) if total > 0 else 0


def task_stats():
    now = utc_now()
    total = Task.count_all()
    by_status = Task.count_by_status()
    return {
        'total': total,
        'pending': by_status[STATUS_PENDING],
        'in_progress': by_status[STATUS_IN_PROGRESS],
        'done': by_status[STATUS_DONE],
        'cancelled': by_status[STATUS_CANCELLED],
        'overdue': len(Task.list_overdue(now)),
        'completion_rate': completion_rate(by_status[STATUS_DONE], total),
    }


def summary():
    now = utc_now()
    by_priority = Task.count_by_priority()
    overdue_tasks = Task.list_overdue(now)
    recent_since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
    totals_by_user = Task.totals_by_user()

    user_productivity = []
    for user in User.list_all():
        total, done = totals_by_user.get(user.id, (0, 0))
        user_productivity.append({
            'user_id': user.id,
            'user_name': user.name,
            'total_tasks': total,
            'completed_tasks': done,
            'completion_rate': completion_rate(done, total),
        })

    return {
        'generated_at': str(now),
        'overview': {
            'total_tasks': Task.count_all(),
            'total_users': User.count_all(),
            'total_categories': Category.count_all(),
        },
        'tasks_by_status': Task.count_by_status(),
        'tasks_by_priority': {label: by_priority.get(priority, 0)
                              for priority, label in PRIORITY_LABELS.items()},
        'overdue': {
            'count': len(overdue_tasks),
            'tasks': [{
                'id': task.id,
                'title': task.title,
                'due_date': str(task.due_date),
                'days_overdue': (now - task.due_date).days,
            } for task in overdue_tasks],
        },
        'recent_activity': {
            'tasks_created_last_7_days': Task.count_created_since(recent_since),
            'tasks_completed_last_7_days': Task.count_done_since(recent_since),
        },
        'user_productivity': user_productivity,
    }


def user_report(user):
    now = utc_now()
    tasks = Task.list_by_user(user.id)
    by_status = {STATUS_DONE: 0, STATUS_PENDING: 0, STATUS_IN_PROGRESS: 0, STATUS_CANCELLED: 0}
    for task in tasks:
        if task.status in by_status:
            by_status[task.status] += 1
    total = len(tasks)
    return {
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': {
            'total_tasks': total,
            'done': by_status[STATUS_DONE],
            'pending': by_status[STATUS_PENDING],
            'in_progress': by_status[STATUS_IN_PROGRESS],
            'cancelled': by_status[STATUS_CANCELLED],
            'overdue': sum(1 for task in tasks if task.is_overdue(now)),
            'high_priority': sum(1 for task in tasks
                                 if task.priority is not None and task.priority <= HIGH_PRIORITY_MAX),
            'completion_rate': completion_rate(by_status[STATUS_DONE], total),
        },
    }
