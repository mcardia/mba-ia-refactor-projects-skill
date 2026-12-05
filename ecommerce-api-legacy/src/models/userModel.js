function createUserModel(database) {
    return {
        findByEmail(email) {
            return database.get('SELECT id, name, email, pass FROM users WHERE email = ?', [email]);
        },

        async create({ name, email, passwordHash }) {
            const result = await database.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
                [name, email, passwordHash]);
            return result.lastID;
        },

        // Enrollments and payments are removed by ON DELETE CASCADE in the same statement.
        async deleteById(id) {
            const result = await database.run('DELETE FROM users WHERE id = ?', [id]);
            return result.changes;
        },
    };
}

module.exports = { createUserModel };
