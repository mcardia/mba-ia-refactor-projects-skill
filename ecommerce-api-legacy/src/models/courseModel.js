const { COURSE_ACTIVE } = require('../config/constants');

function createCourseModel(database) {
    return {
        findActiveById(id) {
            return database.get('SELECT id, title, price FROM courses WHERE id = ? AND active = ?',
                [id, COURSE_ACTIVE]);
        },

        // One joined query for the financial report (one row per course x enrollment).
        listEnrollmentsWithPayments() {
            return database.all(`
                SELECT c.id AS course_id, c.title, e.id AS enrollment_id,
                       u.name AS student_name, p.amount, p.status
                FROM courses c
                LEFT JOIN enrollments e ON e.course_id = c.id
                LEFT JOIN users u ON u.id = e.user_id
                LEFT JOIN payments p ON p.enrollment_id = e.id
                ORDER BY c.id, e.id`);
        },
    };
}

module.exports = { createCourseModel };
