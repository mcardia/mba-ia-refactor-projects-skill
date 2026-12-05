const sqlite3 = require('sqlite3');

// Wraps one sqlite3 connection with promise helpers and a serialized transaction helper.
function wrapConnection(db) {
    const run = (sql, params = []) => new Promise((resolve, reject) => {
        db.run(sql, params, function onRun(err) {
            if (err) reject(err);
            else resolve({ lastID: this.lastID, changes: this.changes });
        });
    });
    const get = (sql, params = []) => new Promise((resolve, reject) => {
        db.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    });
    const all = (sql, params = []) => new Promise((resolve, reject) => {
        db.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    });

    // A single connection can hold one transaction at a time, so transactions are queued.
    let queue = Promise.resolve();
    const inTransaction = (work) => {
        const result = queue.then(async () => {
            await run('BEGIN IMMEDIATE');
            try {
                const output = await work();
                await run('COMMIT');
                return output;
            } catch (err) {
                await run('ROLLBACK').catch(() => {});
                throw err;
            }
        });
        queue = result.catch(() => {});
        return result;
    };

    return { run, get, all, inTransaction };
}

function createDatabase({ path }) {
    return new Promise((resolve, reject) => {
        const db = new sqlite3.Database(path, (err) => (err ? reject(err) : resolve(wrapConnection(db))));
    });
}

module.exports = { createDatabase };
