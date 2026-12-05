// Every runtime setting comes from the environment. No secret has a literal default.
const DEFAULT_PORT = 3000;
const MAX_PORT = 65535;

function readPort(value, fallback) {
    const port = Number(value);
    return Number.isInteger(port) && port > 0 && port <= MAX_PORT ? port : fallback;
}

module.exports = Object.freeze({
    host: process.env.HOST || '127.0.0.1',
    port: readPort(process.env.PORT, DEFAULT_PORT),
    databasePath: process.env.DATABASE_PATH || ':memory:',
    paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || '',
    adminToken: process.env.ADMIN_TOKEN || '', // empty => admin endpoints disabled (403)
    logLevel: process.env.LOG_LEVEL || 'info',
});
