/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        cream: '#F8F6EF',
        sidebar: '#171717',
        ink: {
          primary: '#202124',
          secondary: '#737373',
        },
        pastel: {
          yellow: '#F5E17D',
          pink: '#EDB6D9',
          sage: '#B0C48D',
          blue: '#B9CBE8',
        },
        accent: {
          primary: '#6245D9',
          success: '#299B68',
          warning: '#D69B35',
          error: '#D75C5C',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'monospace'],
      },
      boxShadow: {
        soft: '0 4px 18px rgba(32, 33, 36, 0.04)',
        card: '0 8px 28px rgba(32, 33, 36, 0.06)',
      },
    },
  },
  plugins: [],
};
