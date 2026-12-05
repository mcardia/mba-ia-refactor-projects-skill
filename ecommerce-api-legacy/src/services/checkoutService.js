const { PAYMENT_STATUS } = require('../config/constants');
const { ValidationError, UnauthorizedError, NotFoundError, ConflictError } = require('../utils/errors');

function createCheckoutService({ database, models, paymentGateway, passwords }) {
    const { userModel, courseModel, enrollmentModel, paymentModel, auditLogModel } = models;

    // Existing accounts must prove ownership; new accounts must choose a password (no default).
    async function resolveBuyer({ email, password }) {
        const existing = await userModel.findByEmail(email);
        if (existing) {
            const valid = password !== undefined && await passwords.verify(password, existing.pass);
            if (!valid) throw new UnauthorizedError('Credenciais inválidas');
            return { existingUserId: existing.id, passwordHash: null };
        }
        if (password === undefined) throw new ValidationError('Bad Request');
        return { existingUserId: null, passwordHash: await passwords.hash(password) };
    }

    async function checkout({ name, email, password, courseId, cardNumber }) {
        const course = await courseModel.findActiveById(courseId);
        if (!course) throw new NotFoundError('Curso não encontrado');

        const buyer = await resolveBuyer({ email, password });

        // Payment is decided before any write, so a denied card leaves no trace in the database.
        const status = await paymentGateway.charge({ cardNumber, amount: course.price });
        if (status !== PAYMENT_STATUS.PAID) throw new ValidationError('Pagamento recusado');

        return database.inTransaction(async () => {
            const current = await userModel.findByEmail(email);
            if (buyer.existingUserId === null && current) throw new ConflictError('E-mail já cadastrado');
            if (buyer.existingUserId !== null && (!current || current.id !== buyer.existingUserId)) {
                throw new ConflictError('Usuário alterado durante o checkout');
            }

            const userId = buyer.existingUserId
                ?? await userModel.create({ name, email, passwordHash: buyer.passwordHash });
            const enrollmentId = await enrollmentModel.create(userId, course.id);
            await paymentModel.create(enrollmentId, course.price, status);
            await auditLogModel.record(`Checkout curso ${course.id} por ${userId}`);
            return { enrollmentId };
        });
    }

    return { checkout };
}

module.exports = { createCheckoutService };
