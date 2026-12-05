const crypto = require('crypto');
const { promisify } = require('util');
const { PASSWORD_HASH } = require('../config/constants');

const scrypt = promisify(crypto.scrypt);

async function hashPassword(password) {
    const salt = crypto.randomBytes(PASSWORD_HASH.SALT_BYTES);
    const key = await scrypt(password, salt, PASSWORD_HASH.KEY_LENGTH);
    return `${salt.toString('hex')}:${key.toString('hex')}`;
}

async function verifyPassword(password, stored) {
    const [saltHex, keyHex] = String(stored || '').split(':');
    if (!saltHex || !keyHex) return false;
    const expected = Buffer.from(keyHex, 'hex');
    if (expected.length !== PASSWORD_HASH.KEY_LENGTH) return false;
    const candidate = await scrypt(password, Buffer.from(saltHex, 'hex'), PASSWORD_HASH.KEY_LENGTH);
    return crypto.timingSafeEqual(candidate, expected);
}

module.exports = { hashPassword, verifyPassword };
