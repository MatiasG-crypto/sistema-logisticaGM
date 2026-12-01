// Regenerar tras cambiar clases:
// npx tailwindcss@3.4.17 -i frontend/css/tailwind.src.css -o frontend/vendor/tailwind.css --minify
// Los valores apuntan a las variables de frontend/css/custom.css.
module.exports = {
    content: ['./frontend/index.html', './frontend/js/*.js'],
    darkMode: 'class',
    theme: {
        extend: {
            colors: {
                deep: 'var(--bg-deep)', page: 'var(--bg-page)', card: 'var(--bg-card)', raised: 'var(--bg-raised)',
                line: 'var(--line)', 'line-strong': 'var(--line-strong)',
                tx: 'var(--tx)', tx2: 'var(--tx2)', tx3: 'var(--tx3)',
                acc: 'var(--acc)', 'acc-ink': 'var(--acc-ink)',
                pos: 'var(--pos)', warn: 'var(--warn)', neg: 'var(--neg)'
            },
            fontFamily: {
                sans: ['IBM Plex Sans', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
                mono: ['IBM Plex Mono', 'ui-monospace', 'Cascadia Mono', 'Consolas', 'monospace']
            },
            borderRadius: { ctl: '8px', card: '12px', dlg: '14px' },
            transitionDuration: { DEFAULT: '150ms' },
            transitionTimingFunction: { DEFAULT: 'cubic-bezier(.22, 1, .36, 1)' }
        }
    }
};
