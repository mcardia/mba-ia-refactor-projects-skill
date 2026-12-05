const { NotFoundError } = require('../utils/errors');
const { idValue } = require('./validators');

function createUserController({ database, userModel }) {
    return {
        async remove(req, res) {
            const id = idValue(req.params.id);
            if (id === null) throw new NotFoundError('Usuário não encontrado');

            const deleted = await database.inTransaction(() => userModel.deleteById(id));
            if (deleted === 0) throw new NotFoundError('Usuário não encontrado');

            res.send('Usuário deletado, junto com suas matrículas e pagamentos.');
        },
    };
}

module.exports = { createUserController };
