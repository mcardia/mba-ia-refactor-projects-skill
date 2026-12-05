function createPaymentModel(database) {
    return {
        async create(enrollmentId, amount, status) {
            const result = await database.run(
                'INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
                [enrollmentId, amount, status]);
            return result.lastID;
        },
    };
}

module.exports = { createPaymentModel };
