const express = require('express');

const strictUtf8 = new TextDecoder('utf-8', { fatal: true });

// JSON body parser that rejects bytes that are not valid UTF-8 (instead of storing U+FFFD).
function rejectInvalidUtf8(req, res, buffer) {
    try {
        strictUtf8.decode(buffer);
    } catch {
        const error = new Error('JSON inválido');
        error.status = 400;
        error.expose = true;
        throw error;
    }
}

module.exports = () => express.json({ verify: rejectInvalidUtf8 });
