function createEnrollmentModel(database) {
    return {
        async create(userId, courseId) {
            const result = await database.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)',
                [userId, courseId]);
            return result.lastID;
        },
    };
}

module.exports = { createEnrollmentModel };
