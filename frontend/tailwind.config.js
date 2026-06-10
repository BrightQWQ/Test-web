/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{vue,js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        primary: 'rgb(var(--color-primary-rgb) / <alpha-value>)',
        accent: '#34D399',
        warm: '#FB923C',
        surface: '#FFFFFF',
        background: '#F8FAFC',
        'text-primary': '#1E293B',
        'text-secondary': '#64748B',
      },
    },
  },
  plugins: [require('@tailwindcss/forms'), require('daisyui')],
  daisyui: {
    prefix: 'dy-',
    themes: [
      {
        shawfee: {
          primary: '#0ea5e9',
          accent: '#34D399',
          neutral: '#1E293B',
          'base-100': '#FFFFFF',
          'base-200': '#F8FAFC',
        },
      },
    ],
  },
}
