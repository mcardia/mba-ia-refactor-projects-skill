const { AppError, NotFoundError } = require('../utils/errors');

const CLIENT_ERROR_MIN = 400;
const SERVER_ERROR_MIN = 500;

// Unknown paths and unsupported methods use the same JSON envelope as every other error.
function notFound(req, res, next) {
    next(new NotFoundError('Rota não encontrada'));
}

// One envelope for every error: { error: <message> }. Internal details are logged, never returned.
function createErrorHandler({ logger }) {
    // eslint-disable-next-line no-unused-vars
    return (err, req, res, next) => {
        if (res.headersSent) return next(err);

        if (err instanceof AppError) return res.status(err.status).json({ error: err.message });

        if (err.type === 'entity.parse.failed') return res.status(400).json({ error: 'JSON inválido' });

        const status = Number(err.status || err.statusCode);
        if (status >= CLIENT_ERROR_MIN && status < SERVER_ERROR_MIN) {
            return res.status(status).json({ error: err.expose ? err.message : 'Bad Request' });
        }

        logger.error('Unhandled error', { error: err.message, stack: err.stack });
        return res.status(500).json({ error: 'Erro interno' });
    };
}

module.exports = { createErrorHandler, notFound };
