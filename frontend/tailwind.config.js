/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: {
        heading: ['"Be Vietnam Pro"', 'system-ui', 'sans-serif'],
        sans: ['"IBM Plex Sans"', 'system-ui', 'sans-serif'],
        mono: ['ui-monospace', 'SFMono-Regular', 'Consolas', 'monospace'],
      },
      colors: {
        canvas: 'var(--bg-canvas)',
        surface: 'var(--bg-surface)',
        subtle: 'var(--bg-subtle)',
        sidebar: 'var(--bg-sidebar)',
        borderline: 'var(--border-default)',
        bordersubtle: 'var(--border-subtle)',
        ink: {
          DEFAULT: 'var(--text-primary)',
          secondary: 'var(--text-secondary)',
          muted: 'var(--text-muted)',
        },
        primary: {
          DEFAULT: 'var(--color-primary)',
          hover: 'var(--color-primary-hover)',
          soft: 'var(--color-primary-soft)',
          solid: 'var(--btn-primary-bg)',
          solidhover: 'var(--btn-primary-hover)',
        },
        accent: {
          DEFAULT: 'var(--color-accent)',
          hover: 'var(--color-accent-hover)',
          soft: 'var(--color-accent-soft)',
          solid: 'var(--btn-accent-bg)',
          solidhover: 'var(--btn-accent-hover)',
        },
        ai: {
          DEFAULT: 'var(--color-ai)',
          soft: 'var(--bg-ai-soft)',
        },
        success: {
          DEFAULT: 'var(--color-success)',
          soft: 'var(--bg-success-soft)',
        },
        danger: {
          DEFAULT: 'var(--color-danger)',
          soft: 'var(--bg-danger-soft)',
        },
      },
      borderRadius: {
        lg: '10px',
      },
    },
  },
  plugins: [],
};
