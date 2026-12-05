/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: {
        heading: ['"Nunito"', '"Be Vietnam Pro"', 'system-ui', 'sans-serif'],
        sans: ['"Be Vietnam Pro"', 'system-ui', 'sans-serif'],
        mono: ['ui-monospace', 'SFMono-Regular', 'Consolas', 'monospace'],
      },
      colors: {
        canvas: 'var(--bg-canvas)',
        surface: 'var(--bg-surface)',
        subtle: 'var(--bg-subtle)',
        elevated: 'var(--bg-elevated)',
        sidebar: 'var(--bg-sidebar)',
        borderline: 'var(--border-default)',
        borderstrong: 'var(--border-strong)',
        bordersubtle: 'var(--border-subtle)',
        ink: {
          DEFAULT: 'var(--text-primary)',
          secondary: 'var(--text-secondary)',
          muted: 'var(--text-muted)',
        },
        primary: {
          DEFAULT: 'var(--color-primary)',
          hover: 'var(--color-primary-hover)',
          lip: 'var(--color-primary-lip)',
          soft: 'var(--color-primary-soft)',
          solid: 'var(--btn-primary-bg)',
          solidhover: 'var(--btn-primary-hover)',
        },
        accent: {
          DEFAULT: 'var(--color-accent)',
          hover: 'var(--color-accent-hover)',
          lip: 'var(--color-accent-lip)',
          soft: 'var(--color-accent-soft)',
          solid: 'var(--btn-accent-bg)',
          solidhover: 'var(--btn-accent-hover)',
        },
        amberbrand: {
          DEFAULT: 'var(--color-amber)',
          lip: 'var(--color-amber-lip)',
          soft: 'var(--color-amber-soft)',
        },
        ai: {
          DEFAULT: 'var(--color-ai)',
          soft: 'var(--bg-ai-soft)',
        },
        success: {
          DEFAULT: 'var(--color-success)',
          lip: 'var(--color-success-lip)',
          soft: 'var(--bg-success-soft)',
        },
        danger: {
          DEFAULT: 'var(--color-danger)',
          lip: 'var(--color-danger-lip)',
          soft: 'var(--bg-danger-soft)',
        },
      },
      borderRadius: {
        lg: '12px',
        card: '14px',
      },
    },
  },
  plugins: [],
};
