module.exports = Object.freeze({
    PAYMENT_STATUS: Object.freeze({ PAID: 'PAID', DENIED: 'DENIED' }),
    // Simulated gateway rule: cards starting with this prefix are approved.
    APPROVED_CARD_PREFIX: '4',
    COURSE_ACTIVE: 1,
    UNKNOWN_STUDENT: 'Unknown',
    FIELD_LIMITS: Object.freeze({ NAME: 120, EMAIL: 254, PASSWORD: 128, CARD: 64 }),
    MAX_ID_DIGITS: 15, // keeps ids inside Number.MAX_SAFE_INTEGER
    PASSWORD_HASH: Object.freeze({ SALT_BYTES: 16, KEY_LENGTH: 64 }),
    CARD_VISIBLE_DIGITS: 4,
});
