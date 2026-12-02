/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        husky: {
          navy: '#092b4c',
          blue: '#185b8f',
          paper: '#f4f6f7',
        },
      },
    },
  },
  plugins: [],
}

