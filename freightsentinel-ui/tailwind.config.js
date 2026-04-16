/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        background: '#000E24',
        white: '#E5F0FF',
        black: '#000E24',
        gray: {
          300: '#99C2FF',
          400: '#99C2FF', 
          500: '#002966', 
          600: '#002966',
          700: '#001433'
        },
        card: '#001433',
        accent: '#0066FF',
        risk: {
          low: '#22c55e',    // Green
          medium: '#eab308', // Yellow
          elevated: '#f97316', // Orange
          high: '#ef4444'    // Red
        }
      },
      fontFamily: {
        sans: ['Inter', 'sans-serif']
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'glow': 'glow 2s ease-in-out infinite alternate',
      },
      keyframes: {
        glow: {
          '0%': { boxShadow: '0 0 5px rgba(0, 102, 255, 0.2)' },
          '100%': { boxShadow: '0 0 20px rgba(0, 102, 255, 0.8)' },
        }
      }
    },
  },
  plugins: [],
};
