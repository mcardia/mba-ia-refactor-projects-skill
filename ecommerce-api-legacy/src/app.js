// Composition root: load config, open the database, wire layers, start the server.
const express = require('express');
const config = require('./config');
const { createLogger } = require('./utils/logger');
const passwords = require('./utils/password');
const { createDatabase } = require('./database/connection');
const { initSchema } = require('./database/schema');
const { createUserModel } = require('./models/userModel');
const { createCourseModel } = require('./models/courseModel');
const { createEnrollmentModel } = require('./models/enrollmentModel');
const { createPaymentModel } = require('./models/paymentModel');
const { createAuditLogModel } = require('./models/auditLogModel');
const { createPaymentGateway } = require('./services/paymentGateway');
const { createCheckoutService } = require('./services/checkoutService');
const { createFinancialReportService } = require('./services/financialReportService');
const { createCheckoutController } = require('./controllers/checkoutController');
const { createAdminController } = require('./controllers/adminController');
const { createUserController } = require('./controllers/userController');
const { createCheckoutRoutes } = require('./routes/checkoutRoutes');
const { createAdminRoutes } = require('./routes/adminRoutes');
const { createUserRoutes } = require('./routes/userRoutes');
const { createRequireAdmin } = require('./middlewares/requireAdmin');
const { createErrorHandler, notFound } = require('./middlewares/errorHandler');
const jsonBody = require('./middlewares/jsonBody');

async function main() {
    const logger = createLogger(config.logLevel);

    const database = await createDatabase({ path: config.databasePath });
    await initSchema(database, { hashPassword: passwords.hashPassword });

    const models = {
        userModel: createUserModel(database),
        courseModel: createCourseModel(database),
        enrollmentModel: createEnrollmentModel(database),
        paymentModel: createPaymentModel(database),
        auditLogModel: createAuditLogModel(database),
    };
    const paymentGateway = createPaymentGateway({ apiKey: config.paymentGatewayKey, logger });
    const checkoutService = createCheckoutService({
        database,
        models,
        paymentGateway,
        passwords: { hash: passwords.hashPassword, verify: passwords.verifyPassword },
    });
    const financialReportService = createFinancialReportService({ courseModel: models.courseModel });

    const requireAdmin = createRequireAdmin({ adminToken: config.adminToken });
    if (!config.adminToken) logger.warn('ADMIN_TOKEN not set: admin endpoints are disabled');

    const app = express();
    app.use(jsonBody());
    app.use('/api', createCheckoutRoutes({ checkoutController: createCheckoutController({ checkoutService }) }));
    app.use('/api', createAdminRoutes({
        adminController: createAdminController({ financialReportService }),
        requireAdmin,
    }));
    app.use('/api', createUserRoutes({
        userController: createUserController({ database, userModel: models.userModel }),
        requireAdmin,
    }));
    app.use(notFound);
    app.use(createErrorHandler({ logger }));

    app.listen(config.port, config.host, () => {
        logger.info(`Frankenstein LMS rodando na porta ${config.port}...`, { host: config.host });
    });
}

main().catch((err) => {
    process.stderr.write(`Falha ao iniciar a aplicação: ${err.stack || err}\n`);
    process.exit(1);
});
