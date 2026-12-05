const { MAX_ID_DIGITS } = require('../config/constants');
const { ValidationError } = require('../utils/errors');

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+$/;
const ID_PATTERN = new RegExp(`^[1-9][0-9]{0,${MAX_ID_DIGITS - 1}}$`);

const isAbsent = (value) => value === undefined || value === null || value === '';

function requireObjectBody(body) {
    if (body === null || typeof body !== 'object' || Array.isArray(body)) throw new ValidationError('Bad Request');
    return body;
}

// Missing values keep the original "Bad Request" message; present but malformed values name the field.
function textField(body, key, maxLength, { required = true } = {}) {
    const value = body[key];
    if (isAbsent(value)) {
        if (required) throw new ValidationError('Bad Request');
        return undefined;
    }
    if (typeof value !== 'string' || value.trim() === '' || value.length > maxLength || !value.isWellFormed()) {
        throw new ValidationError(`Campo ${key} inválido`);
    }
    return value;
}

function emailField(body, key, maxLength) {
    const value = textField(body, key, maxLength);
    if (!EMAIL_PATTERN.test(value)) throw new ValidationError(`Campo ${key} inválido`);
    return value;
}

// Positive integer, as a JSON number or a string of digits (the original accepted both).
function idValue(value) {
    if (typeof value === 'number' && Number.isSafeInteger(value) && value > 0) return value;
    if (typeof value === 'string' && ID_PATTERN.test(value)) return Number(value);
    return null;
}

function idField(body, key) {
    const value = body[key];
    if (isAbsent(value) || value === 0) throw new ValidationError('Bad Request');
    const id = idValue(value);
    if (id === null) throw new ValidationError(`Campo ${key} inválido`);
    return id;
}

module.exports = { requireObjectBody, textField, emailField, idField, idValue };
