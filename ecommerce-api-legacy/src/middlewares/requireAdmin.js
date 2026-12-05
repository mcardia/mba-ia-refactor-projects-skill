const crypto = require('crypto');
const { ForbiddenError, UnauthorizedError } = require('../utils/errors');

// The project has no login: privileged routes require the X-Admin-Token header from configuration.
function createRequireAdmin({ adminToken }) {
    const expected = Buffer.from(adminToken || '');

    return (req, res, next) => {
        if (expected.length === 0) return next(new ForbiddenError('Endpoint desabilitado'));
        const supplied = Buffer.from(req.get('X-Admin-Token') || '');
        if (supplied.length !== expected.length || !crypto.timingSafeEqual(supplied, expected)) {
            return next(new UnauthorizedError('Token de administrador obrigatório'));
        }
        return next();
    };
}

module.exports = { createRequireAdmin };
