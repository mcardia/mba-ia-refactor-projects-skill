// Minimal leveled logger (JSON lines). Never pass secrets, passwords or card numbers to it.
const LEVELS = { error: 0, warn: 1, info: 2 };

function createLogger(level = 'info') {
    const threshold = LEVELS[level] ?? LEVELS.info;

    const write = (lvl, message, meta = {}) => {
        if (LEVELS[lvl] > threshold) return;
        const line = JSON.stringify({ time: new Date().toISOString(), level: lvl, message, ...meta });
        if (lvl === 'error' || lvl === 'warn') process.stderr.write(line + '\n');
        else process.stdout.write(line + '\n');
    };

    return {
        error: (message, meta) => write('error', message, meta),
        warn: (message, meta) => write('warn', message, meta),
        info: (message, meta) => write('info', message, meta),
    };
}

module.exports = { createLogger };
