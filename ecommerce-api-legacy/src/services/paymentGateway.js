const { PAYMENT_STATUS, APPROVED_CARD_PREFIX, CARD_VISIBLE_DIGITS } = require('../config/constants');

// Shows the last digits only when the rest of the number stays hidden.
function maskCard(cardNumber) {
    const visible = cardNumber.length > CARD_VISIBLE_DIGITS * 2 ? cardNumber.slice(-CARD_VISIBLE_DIGITS) : '';
    return `****${visible}`;
}

// Simulated payment gateway. The API key is injected and never logged; only the last card digits are.
function createPaymentGateway({ apiKey, logger }) {
    return {
        async charge({ cardNumber, amount }) {
            const status = cardNumber.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
            logger.info('Payment processed', {
                card: maskCard(cardNumber),
                amount,
                status,
                gatewayConfigured: Boolean(apiKey),
            });
            return status;
        },
    };
}

module.exports = { createPaymentGateway };
