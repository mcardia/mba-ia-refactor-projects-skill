function createAuditLogModel(database) {
    return {
        async record(action) {
            await database.run("INSERT INTO audit_logs (action, created_at) VALUES (?, datetime('now'))", [action]);
        },
    };
}

module.exports = { createAuditLogModel };
