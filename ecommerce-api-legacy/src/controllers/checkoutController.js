const { FIELD_LIMITS } = require('../config/constants');
const { requireObjectBody, textField, emailField, idField } = require('./validators');

// Public field names (usr, eml, pwd, c_id, card) are kept at the HTTP boundary only.
function createCheckoutController({ checkoutService }) {
    return {
        async checkout(req, res) {
            const body = requireObjectBody(req.body);
            const input = {
                name: textField(body, 'usr', FIELD_LIMITS.NAME),
                email: emailField(body, 'eml', FIELD_LIMITS.EMAIL),
                courseId: idField(body, 'c_id'),
                cardNumber: textField(body, 'card', FIELD_LIMITS.CARD),
                password: textField(body, 'pwd', FIELD_LIMITS.PASSWORD, { required: false }),
            };
            const { enrollmentId } = await checkoutService.checkout(input);
            res.status(200).json({ msg: 'Sucesso', enrollment_id: enrollmentId });
        },
    };
}

module.exports = { createCheckoutController };
