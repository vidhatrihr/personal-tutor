/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{vue,ts}'],
  theme: {
    extend: {
      colors: {
        ink: '#20231f',
        paper: '#f7f7f4',
        sage: '#e8eee6',
        moss: '#477252',
        muted: '#777c75',
      },
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        card: '0 12px 32px rgb(25 36 27 / 5%)',
      },
    },
  },
  plugins: [],
}
