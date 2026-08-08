import type { Config } from 'tailwindcss';

const config: Config = {
  content: ['./src/**/*.{js,ts,jsx,tsx,mdx}'],
  theme: {
    extend: {
      colors: {
        aurora: {
          50: '#f0f4ff',
          100: '#dbe4ff',
          200: '#bac8ff',
          300: '#91a7ff',
          400: '#748ffc',
          500: '#5c7cfa',
          600: '#4c6ef5',
          700: '#4263eb',
          800: '#3b5bdb',
          900: '#364fc7',
        },
        canvas: {
          DEFAULT: '#0a0a1a',
          light: '#12122a',
          card: 'rgba(255, 255, 255, 0.06)',
        },
      },
      backdropBlur: {
        glass: '16px',
      },
      animation: {
        'aurora-pulse': 'aurora-pulse 8s ease-in-out infinite alternate',
        'node-glow': 'node-glow 2s ease-in-out infinite',
      },
      keyframes: {
        'aurora-pulse': {
          '0%': { opacity: '0.3', transform: 'scale(1)' },
          '100%': { opacity: '0.6', transform: 'scale(1.05)' },
        },
        'node-glow': {
          '0%, 100%': { boxShadow: '0 0 8px rgba(92, 124, 250, 0.3)' },
          '50%': { boxShadow: '0 0 20px rgba(92, 124, 250, 0.6)' },
        },
      },
    },
  },
  plugins: [],
};

export default config;
