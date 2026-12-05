const { PAYMENT_STATUS, COURSE_ACTIVE } = require('../config/constants');

const SCHEMA = [
    'PRAGMA foreign_keys = ON',
    `CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        pass TEXT NOT NULL)`,
    `CREATE TABLE IF NOT EXISTS courses (
        id INTEGER PRIMARY KEY,
        title TEXT NOT NULL,
        price REAL NOT NULL,
        active INTEGER NOT NULL DEFAULT 1)`,
    `CREATE TABLE IF NOT EXISTS enrollments (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        course_id INTEGER NOT NULL REFERENCES courses(id))`,
    `CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY,
        enrollment_id INTEGER NOT NULL UNIQUE REFERENCES enrollments(id) ON DELETE CASCADE,
        amount REAL NOT NULL,
        status TEXT NOT NULL)`,
    'CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY, action TEXT, created_at DATETIME)',
];

// Seed credentials stay usable: user leonan@fullcycle.com.br / password 123 (stored hashed).
async function seed(database, hashPassword) {
    const existing = await database.get('SELECT COUNT(*) AS total FROM courses');
    if (existing.total > 0) return;

    await database.inTransaction(async () => {
        const passwordHash = await hashPassword('123');
        await database.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
            ['Leonan', 'leonan@fullcycle.com.br', passwordHash]);
        await database.run('INSERT INTO courses (title, price, active) VALUES (?, ?, ?), (?, ?, ?)',
            ['Clean Architecture', 997.00, COURSE_ACTIVE, 'Docker', 497.00, COURSE_ACTIVE]);
        await database.run('INSERT INTO enrollments (user_id, course_id) VALUES (1, 1)');
        await database.run('INSERT INTO payments (enrollment_id, amount, status) VALUES (1, ?, ?)',
            [997.00, PAYMENT_STATUS.PAID]);
    });
}

async function initSchema(database, { hashPassword }) {
    for (const statement of SCHEMA) {
        await database.run(statement);
    }
    await seed(database, hashPassword);
}

module.exports = { initSchema };
